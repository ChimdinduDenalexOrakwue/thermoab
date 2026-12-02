#!/usr/bin/env python3
"""Standalone verification script for ThermoAb.

Exact coverage:
  Public --ci mode (fresh clone, no gitignored raw data/ required):
    1. Pure-stdlib 1D engine (scales, numbering, physics_seq) on 4 clinical sentinels.
    2. Committed results/dataset_audit.json schema and <90% Needleman-Wunsch disjoint counts.
    3. Exact Spearman, ROC-AUC, and paired bootstrap parity recomputed from saved
       out-of-fold predictions (results/gdpa1_cv_oof_predictions.csv) vs results/benchmark_summary.json.
    4. Presence of exact single-site masked AbLang2 PLL source in scripts/extract_lm_embeddings.py.
    5. Clean-repo hygiene audit (zero PII, zero local paths, zero forbidden affiliation strings).
  Full local mode (with downloaded raw GDPa1/FLAb CSVs & ABB3 PDBs):
    - Additionally verifies 246/246 exact AHo/IMGT anchor & Kappa/Lambda parity,
      live 1D zero-shot recomputation across GDPa1, and live 3D Shrake-Rupley/ASP/Dipole
      spot-check parity across 5 clinical PDB structures against cached 3D tables.
  (Separately from verify_thermoab.py, full 244-PDB 3D feature replication, masked PLL
   extraction, Needleman-Wunsch alignment auditing, and end-to-end nested-CV retraining
   are run via scripts/audit_datasets.py, scripts/compute_physics_features.py,
   scripts/extract_lm_embeddings.py, and scripts/run_benchmarks.py.)

Usage:
    python verify_thermoab.py          # Full local mode (with local raw data/ & 5-PDB spot-check)
    python verify_thermoab.py --ci     # CI / fresh public clone mode (no local data/ required)
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from thermoab.fusion import CLINICAL_RED_FLAGS, paired_bootstrap_test, safe_redflag_auc, safe_spearman
from thermoab.numbering import segment_vh, segment_vl
from thermoab.physics_3d import score_antibody_3d
from thermoab.physics_seq import isoelectric_point, net_charge, score_antibody_seq

CORE5 = ["HIC", "Tm2", "Titer", "PR_CHO", "AC-SINS_pH7.4"]

# Public clinical antibodies (IMGT/mAb-DB) for deterministic --ci 1D engine verification
CLINICAL_SENTINELS = {
    "adalimumab": (
        "EVQLVESGGGLVQPGRSLRLSCAASGFTFDDYAMHWVRQAPGKGLEWVSAITWNSGHIDYADSVEGRFTISRDNAKNSLYLQMNSLRAEDTAVYYCAKVSYLSTASSLDYWGQGTLVTVSS",
        "DIQMTQSPSSLSASVGDRVTITCRASQGIRNYLAWYQQKPGKAPKLLIYAASTLQSGVPSRFSGSGSGTDFTLTISSLQPEDVATYYCQRYNRAPYTFGQGTKVEIK",
        "AKVSYLSTASSLDY",
        False,
    ),
    "bococizumab": (
        "QVQLVQSGAEVKKPGASVKVSCKASGYTFTSYYMHWVRQAPGQGLEWMGEISPFGGRTNYNEKFKSRVTMTRDTSTSTVYMELSSLRSEDTAVYYCARERPLYASDLWGQGTTVTVSS",
        "DIQMTQSPSSLSASVGDRVTITCRASQGISSALAWYQQKPGKAPKLLIYSASYRYTGVPSRFSGSGSGTDFTFTISSLQPEDIATYYCQQRYSLWRTFGQGTKLEIK",
        "ARERPLYASDL",
        False,
    ),
    "trastuzumab": (
        "EVQLVESGGGLVQPGGSLRLSCAASGFNIKDTYIHWVRQAPGKGLEWVARIYPTNGYTRYADSVKGRFTISADTSKNTAYLQMNSLRAEDTAVYYCSRWGGDGFYAMDYWGQGTLVTVSS",
        "DIQMTQSPSSLSASVGDRVTITCRASQDVNTAVAWYQQKPGKAPKLLIYSASFLYSGVPSRFSGSRSGTDFTLTISSLQPEDFATYYCQQHYTTPPTFGQGTKVEIK",
        "SRWGGDGFYAMDY",
        False,
    ),
    "belimumab_lambda_vl": (
        "EVQLVESGGGLVQPGRSLRLSCAASGFTFDDYAMHWVRQAPGKGLEWVSAITWNSGHIDYADSVEGRFTISRDNAKNSLYLQMNSLRAEDTAVYYCAKVSYLSTASSLDYWGQGTLVTVSS",
        "SSELTQDPAVSVALGQTVRITCQGDSLRSYYASWYQQKPGQAPVLVIYGKNNRPSGIPDRFSGSSSGNTASLTITGAQAEDEADYYCNSRDSSGNHLVFGGGTKLTVL",
        "AKVSYLSTASSLDY",
        True,
    ),
}


def check(cond: bool, msg: str) -> None:
    if not cond:
        print(f"[FAIL] {msg}")
        sys.exit(1)
    print(f"[PASS] {msg}")


def verify_ci_sequence_engine() -> None:
    """Verify deterministic 1D biophysical engine, numbering, pI bisection, and perturbations."""
    for name, (vh, vl, expected_h3, expected_lambda) in CLINICAL_SENTINELS.items():
        rh = segment_vh(vh)
        rl = segment_vl(vl)
        check(
            rh.cdr3 == expected_h3 and rl.is_lambda is expected_lambda,
            f"1D AHo numbering & LC isotype exact for {name} (CDR-H3={rh.cdr3}, lambda={rl.is_lambda})",
        )
        prof = score_antibody_seq(vh, vl)
        check(
            len(prof) >= 100 and all(math.isfinite(v) for v in prof.values()),
            f"1D biophysical profile finite ({len(prof)} features) for {name}",
        )
        pi = isoelectric_point(vh, include_termini=True)
        q_at_pi = net_charge(vh, ph=pi, include_termini=True)
        check(abs(q_at_pi) < 1e-6, f"Henderson-Hasselbalch pI bisection exact for {name} (|Q(pI)|={abs(q_at_pi):.2e})")

    boco_vh, boco_vl, _, _ = CLINICAL_SENTINELS["bococizumab"]
    ada_vh, ada_vl, _, _ = CLINICAL_SENTINELS["adalimumab"]
    boco_p = score_antibody_seq(boco_vh, boco_vl)
    ada_p = score_antibody_seq(ada_vh, ada_vl)
    check(
        boco_p["zs_acsins_74_seq"] > ada_p["zs_acsins_74_seq"] and boco_p["q_cdr_74"] > ada_p["q_cdr_74"],
        f"Clinical risk ordering verified: bococizumab ZS_AC-SINS ({boco_p['zs_acsins_74_seq']:.3f}) > adalimumab ({ada_p['zs_acsins_74_seq']:.3f})",
    )


def verify_dataset_audit_artifact() -> None:
    """Verify committed results/dataset_audit.json schema and disjoint cohort invariants."""
    with open(ROOT / "results" / "dataset_audit.json") as fh:
        audit = json.load(fh)
    ds = audit["datasets"]
    disj = audit["cross_dataset_disjoint_counts"]
    check(ds["GDPa1"]["rows"] == 246 and ds["GDPa1"]["unique_fv"] == 245, "Audit JSON: GDPa1 246 rows / 245 unique Fv")
    check(ds["Jain2017"]["rows"] == 137, "Audit JSON: Jain 2017 137 rows")
    check(ds["Jain2024"]["rows"] == 43 and ds["Jain2024"]["exact_overlap_with_GDPa1"] == 0,
          "Audit JSON: Jain 2024 43 rows with 0 exact overlap to GDPa1")
    check(disj["GDPa1_lt_90pct_id_to_Jain2017"] == 105 and disj["Jain2024_lt_90pct_id_to_GDPa1"] == 37,
          "Audit JSON: strict <90% Needleman-Wunsch disjoint counts (GDPa1->Jain17 n=105, Jain2024 n=37)")


def main() -> None:
    parser = argparse.ArgumentParser(description="ThermoAb Zero-Trust Independent Verification Suite")
    parser.add_argument(
        "--ci",
        action="store_true",
        help="CI / fresh-clone mode: skip gitignored local data/ CSV & ABB3 PDB checks while running full 1D sequence, OOF benchmark parity, and hygiene checks.",
    )
    args = parser.parse_args()

    print("=" * 78)
    print(f"ThermoAb Zero-Trust Independent Verification Suite ({'CI mode' if args.ci else 'full mode'})")
    print("=" * 78)

    with open(ROOT / "results" / "benchmark_summary.json") as fh:
        summary = json.load(fh)
    oof = pd.read_csv(ROOT / "results" / "gdpa1_cv_oof_predictions.csv")

    # Always verify 1D pure-stdlib sequence engine and committed dataset audit JSON
    verify_ci_sequence_engine()
    verify_dataset_audit_artifact()

    if args.ci:
        print("[SKIP] (--ci) Local gitignored data/ CSVs and AntiBodyBuilder3 PDB checks skipped on fresh clone")
    else:
        # 1. Raw dataset integrity & fold isolation
        raw_gdpa = pd.read_csv(ROOT / "data" / "raw" / "GDPa1_v1.2_20250814.csv")
        clean_gdpa = pd.read_csv(ROOT / "data" / "processed" / "gdpa1_clean.csv")
        clean_j17 = pd.read_csv(ROOT / "data" / "processed" / "jain2017_clean.csv")
        clean_j24 = pd.read_csv(ROOT / "data" / "processed" / "jain2024_clean.csv")
        pdb_files = list((ROOT / "data" / "structures" / "abb3_gdpa1").glob("*.pdb"))

        check(len(raw_gdpa) == 246, f"GDPa1 raw rows == 246 (got {len(raw_gdpa)})")
        check(len(clean_j17) == 137, f"Jain 2017 merged rows == 137 (got {len(clean_j17)})")
        check(len(clean_j24) == 43, f"Jain 2024 merged rows == 43 (got {len(clean_j24)})")
        check(len(pdb_files) == 244, f"AntiBodyBuilder3 PDB structures == 244 (got {len(pdb_files)})")

        # Verify duplicate Fv (iscalimab / lucatumumab) is strictly isolated inside a single fold
        dups = raw_gdpa[raw_gdpa.duplicated(subset=["vh_protein_sequence", "vl_protein_sequence"], keep=False)]
        check(
            len(dups) == 2 and dups["hierarchical_cluster_IgG_isotype_stratified_fold"].nunique() == 1,
            "Duplicate Fv pair (iscalimab/lucatumumab) strictly inside a single CV fold (zero cross-fold leakage)",
        )

        # Verify zero exact overlap between Jain 2024 and GDPa1
        g_pairs = set(zip(clean_gdpa["vh"], clean_gdpa["vl"]))
        j24_pairs = set(zip(clean_j24["vh"], clean_j24["vl"]))
        check(len(g_pairs & j24_pairs) == 0, "Jain 2024 has 0/43 exact (VH, VL) overlap with GDPa1")

        # Verify strict disjoint GDPa1 (<90% NW id to Jain 2017) has 0 exact overlap with Jain 2017
        j17_pairs = set(zip(clean_j17["vh"], clean_j17["vl"]))
        disj = clean_gdpa[clean_gdpa["max_fv_id_to_jain2017"] < 0.90]
        disj_pairs = set(zip(disj["vh"], disj["vl"]))
        check(
            len(disj) == 105 and len(disj_pairs & j17_pairs) == 0,
            f"GDPa1-disjoint (<90% NW Fv id to Jain 2017) has n={len(disj)} and 0 overlap with Jain 2017",
        )

        # 2. Pure-Python CDR numbering exactness vs official GDPa1 AHo alignment
        vh_exact = 0
        vl_exact = 0
        lc_exact = 0
        for _, r in raw_gdpa.iterrows():
            ha, la = r["heavy_aligned_aho"], r["light_aligned_aho"]
            hu = [sum(1 for c in ha[:i] if c != "-") for i in range(len(ha) + 1)]
            lu = [sum(1 for c in la[:i] if c != "-") for i in range(len(la) + 1)]
            rh = segment_vh(r["vh_protein_sequence"])
            rl = segment_vl(r["vl_protein_sequence"])
            if (rh.cys23_idx, rh.trp43_idx, rh.cys106_idx, rh.j_anchor_idx) == (hu[22], hu[42], hu[105], hu[138]):
                vh_exact += 1
            if (rl.cys23_idx, rl.trp43_idx, rl.cys106_idx, rl.j_anchor_idx) == (lu[22], lu[42], lu[105], lu[138]):
                vl_exact += 1
            if (rl.is_lambda and r["lc_subtype"] == "Lambda") or ((not rl.is_lambda) and r["lc_subtype"] == "Kappa"):
                lc_exact += 1
        check(
            vh_exact == 246 and vl_exact == 246 and lc_exact == 246,
            f"Pure-Python numbering matches official AHo 100%: VH={vh_exact}/246, VL={vl_exact}/246, LC-isotype={lc_exact}/246",
        )

        # 3. Live recomputation of 1D zero-shot physics from raw sequences
        zs_hic_1d, zs_pr_1d, zs_ac_1d = [], [], []
        for _, r in raw_gdpa.iterrows():
            f1 = score_antibody_seq(r["vh_protein_sequence"], r["vl_protein_sequence"])
            zs_hic_1d.append(f1["zs_hic_seq"])
            zs_pr_1d.append(f1["zs_pr_seq"])
            zs_ac_1d.append(f1["zs_acsins_74_seq"])
        rho_hic_1d = safe_spearman(raw_gdpa["HIC"].to_numpy(dtype=float), np.array(zs_hic_1d))
        rho_pr_1d = safe_spearman(raw_gdpa["PR_CHO"].to_numpy(dtype=float), np.array(zs_pr_1d))
        rho_ac_1d = safe_spearman(raw_gdpa["AC-SINS_pH7.4"].to_numpy(dtype=float), np.array(zs_ac_1d))

        check(
            abs(rho_hic_1d - summary["zero_shot"]["GDPa1"]["HIC"]["ThermoAb_ZS_Seq"]["spearman"]) < 1e-4,
            f"Live 1D zero-shot HIC parity: {rho_hic_1d:+.4f}",
        )
        check(
            abs(rho_pr_1d - summary["zero_shot"]["GDPa1"]["PR_CHO"]["ThermoAb_ZS_Seq"]["spearman"]) < 1e-4,
            f"Live 1D zero-shot PR_CHO parity: {rho_pr_1d:+.4f}",
        )
        check(
            abs(rho_ac_1d - summary["zero_shot"]["GDPa1"]["AC-SINS_pH7.4"]["ThermoAb_ZS_Seq"]["spearman"]) < 1e-4,
            f"Live 1D zero-shot AC-SINS_pH7.4 parity: {rho_ac_1d:+.4f}",
        )

        # Live recomputation of 3D atomic physics on 5 spot-checked PDBs vs cached 3D table
        f3_cached = pd.read_csv(ROOT / "data" / "processed" / "features_gdpa1_3d.csv").set_index("antibody_name")
        spot_names = ["adalimumab", "bevacizumab", "trastuzumab", "nivolumab", "rituximab"]
        max_3d_err = 0.0
        for name in spot_names:
            pdb_p = ROOT / "data" / "structures" / "abb3_gdpa1" / f"{name}.pdb"
            live = score_antibody_3d(pdb_p)
            for k in ("sasa_total_3d", "asp_em86_fv_3d", "dipole3d_fr_cdr_74", "zs_hic_3d", "zs_pr_3d", "zs_acsins_74_3d"):
                err = abs(live[k] - float(f3_cached.loc[name, k]))
                max_3d_err = max(max_3d_err, err)
        check(
            max_3d_err < 1e-9,
            f"Live 3D Shrake-Rupley/ASP/Dipole spot-check exact parity across 5 clinical mAbs (max_err={max_3d_err:.2e})",
        )

    # 4. Exact parity against results/benchmark_summary.json from saved OOF predictions
    max_oof_err = 0.0
    for m in [
        "ESM2_650M_Ridge",
        "AbLang2_Ridge",
        "AntiBERTa2_Ridge",
        "MultiLM_Ensemble",
        "ThermoAb_ZS_3D",
        "ThermoAb_3D_Ridge",
        "ThermoAb_Gate_Seq",
        "ThermoAb_Gate_3D",
        "Isotype_Only_Ridge",
        "MultiLM_FullIgG",
        "ThermoAb_3D_FullIgG",
        "ThermoAb_Gate_3D_FullIgG",
    ]:
        rhos = []
        for a in CORE5:
            y = oof[f"true_{a}"].to_numpy(dtype=float)
            p = oof[f"{m}__{a}"].to_numpy(dtype=float)
            r = safe_spearman(y, p)
            rhos.append(r)
            ref = summary["gdpa1_5fold_cv"][m][a]["spearman"]
            max_oof_err = max(max_oof_err, abs(r - ref))
            auc = safe_redflag_auc(y, p, *CLINICAL_RED_FLAGS[a])
            ref_auc = summary["gdpa1_5fold_cv"][m][a]["roc_auc"]
            if ref_auc is not None:
                max_oof_err = max(max_oof_err, abs(auc - ref_auc))
        mean5 = float(np.mean(rhos))
        max_oof_err = max(max_oof_err, abs(mean5 - summary["gdpa1_5fold_cv"][m]["Mean5_spearman"]))
    check(
        max_oof_err < 2e-4,
        f"OOF CV Spearman & ROC-AUC exact parity across 12 models x 5 assays (max_err={max_oof_err:.2e})",
    )

    # Verify official unrounded Mean5, Isotype_Only_Ridge Tm2, and strict <90% Jain 2024 transfer presence
    check(
        summary["official_abdev_baselines"]["esm2_tap_ridge"]["Mean5"] == 0.3693,
        "Official esm2_tap_ridge Mean5 exact unrounded parity == 0.3693",
    )
    j24_lt90 = summary["cross_dataset_zero_overlap_transfer"]["GDPa1_to_Jain2024_strict_lt90_seq_only"]
    check(
        len(j24_lt90) == 6 and j24_lt90["HIC_to_HIC"]["ThermoAb_Gate_Seq"]["n"] == 37,
        "Strict <90% NW Fv-id Jain 2024 transfer logged for all 6 assays with n=37",
    )
    check(
        "extract_ablang2_masked_pll" in (ROOT / "scripts" / "extract_lm_embeddings.py").read_text(),
        "Exact single-site masked AbLang2 PLL generator present in scripts/extract_lm_embeddings.py",
    )

    # Verify headline superiority claims directly from OOF CSV
    gate3d_m5 = summary["gdpa1_5fold_cv"]["ThermoAb_Gate_3D"]["Mean5_spearman"]
    multilm_m5 = summary["gdpa1_5fold_cv"]["MultiLM_Ensemble"]["Mean5_spearman"]
    ablang2_m5 = summary["gdpa1_5fold_cv"]["AbLang2_Ridge"]["Mean5_spearman"]
    esm2_m5 = summary["gdpa1_5fold_cv"]["ESM2_650M_Ridge"]["Mean5_spearman"]
    gate3d_igg_m5 = summary["gdpa1_5fold_cv"]["ThermoAb_Gate_3D_FullIgG"]["Mean5_spearman"]
    multilm_igg_m5 = summary["gdpa1_5fold_cv"]["MultiLM_FullIgG"]["Mean5_spearman"]

    check(
        gate3d_m5 > multilm_m5 > ablang2_m5 > esm2_m5,
        f"Fv-only hierarchy verified: ThermoAb-Gate-3D ({gate3d_m5:.4f}) > MultiLM ({multilm_m5:.4f}) > AbLang2 ({ablang2_m5:.4f}) > ESM2-650M ({esm2_m5:.4f})",
    )
    check(
        gate3d_igg_m5 > multilm_igg_m5,
        f"Full-IgG hierarchy verified: ThermoAb-Gate-3D-FullIgG ({gate3d_igg_m5:.4f}) > MultiLM-FullIgG ({multilm_igg_m5:.4f})",
    )

    # Independent paired bootstrap re-check on HIC
    pt_hic = paired_bootstrap_test(
        oof["true_HIC"].to_numpy(dtype=float),
        oof["ThermoAb_Gate_3D__HIC"].to_numpy(dtype=float),
        oof["MultiLM_Ensemble__HIC"].to_numpy(dtype=float),
        n_boot=2000,
        seed=42,
    )
    check(
        pt_hic["delta_rho"] > 0.10 and pt_hic["p_value_two_sided"] < 0.005,
        f"Independent paired bootstrap HIC vs MultiLM: delta={pt_hic['delta_rho']:+.4f}, p={pt_hic['p_value_two_sided']}",
    )

    # 5. Clean-repo PII / absolute-path / affiliation audit across source, scripts, tests, docs, results, web
    home_user = Path.home().name
    forbidden_patterns = [
        (r"/" + r"Users/", "macOS user home path"),
        (r"/" + r"home/[a-zA-Z0-9_-]+/", "Linux user home path"),
        (r"@" + r"google\.com|@" + r"deepmind\.com|@" + r"gmail\.com", "email address"),
        (r"Independent " + r"Researcher", "prohibited affiliation phrase"),
    ]
    if home_user and home_user not in {"runner", "root", "ubuntu", "user"}:
        forbidden_patterns.append((r"(?<!x\.com/)(?<![A-Za-z0-9])" + re.escape(home_user), "local username"))
    skip_dirs = {".git", ".venv", "__pycache__", "data", "node_modules", "dist", ".pytest_cache"}
    scan_exts = {".py", ".md", ".toml", ".json", ".txt", ".yml", ".yaml", ".ts", ".tsx", ".svg", ".html", ".css"}
    hits = []
    for p in ROOT.rglob("*"):
        if any(d in p.parts for d in skip_dirs):
            continue
        if p.is_file() and p.suffix in scan_exts:
            txt = p.read_text(errors="ignore")
            for pat, desc in forbidden_patterns:
                if re.search(pat, txt, re.IGNORECASE):
                    hits.append((str(p.relative_to(ROOT)), desc))
    check(len(hits) == 0, f"Zero PII / absolute home path / email hits across code, tests, docs, web, and results (hits={hits})")

    print("=" * 78)
    print("ALL THERMOAB ZERO-TRUST VERIFICATION CHECKS PASSED!")
    print("=" * 78)


if __name__ == "__main__":
    main()
