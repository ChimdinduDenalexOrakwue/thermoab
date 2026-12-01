#!/usr/bin/env python3
"""Compute ThermoAb-Seq (1D) and ThermoAb-3D (atomic surface) features across all benchmarks
and evaluate pure zero-shot (zero-training-label) biophysical correlations.
"""

from __future__ import annotations

import concurrent.futures
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from thermoab.numbering import segment_vh, segment_vl
from thermoab.physics_3d import score_antibody_3d
from thermoab.physics_seq import score_antibody_seq

PROC_DIR = ROOT / "data" / "processed"
FLAB_DIR = ROOT / "data" / "raw" / "flab"
STRUCT_DIR = ROOT / "data" / "structures" / "abb3_gdpa1"


def _score_3d_one(args: Tuple[str, Path]) -> Tuple[str, Dict[str, float]]:
    name, pdb_path = args
    return name, score_antibody_3d(pdb_path)


def verify_numbering_accuracy(gdpa: pd.DataFrame) -> Dict[str, int]:
    vh_ok = [0, 0, 0, 0]
    vl_ok = [0, 0, 0, 0]
    lc_ok = 0
    for _, r in gdpa.iterrows():
        ha, la = r["heavy_aligned_aho"], r["light_aligned_aho"]
        hu = [sum(1 for c in ha[:i] if c != "-") for i in range(len(ha) + 1)]
        lu = [sum(1 for c in la[:i] if c != "-") for i in range(len(la) + 1)]
        rh = segment_vh(r["vh"])
        rl = segment_vl(r["vl"])
        for k, (p, t) in enumerate(zip((rh.cys23_idx, rh.trp43_idx, rh.cys106_idx, rh.j_anchor_idx), (hu[22], hu[42], hu[105], hu[138]))):
            if p == t:
                vh_ok[k] += 1
        for k, (p, t) in enumerate(zip((rl.cys23_idx, rl.trp43_idx, rl.cys106_idx, rl.j_anchor_idx), (lu[22], lu[42], lu[105], lu[138]))):
            if p == t:
                vl_ok[k] += 1
        if (rl.is_lambda and r["lc_subtype"] == "Lambda") or ((not rl.is_lambda) and r["lc_subtype"] == "Kappa"):
            lc_ok += 1
    return {
        "n": len(gdpa),
        "vh_cys23": vh_ok[0], "vh_trp43": vh_ok[1], "vh_cys106": vh_ok[2], "vh_j139": vh_ok[3],
        "vl_cys23": vl_ok[0], "vl_trp43": vl_ok[1], "vl_cys106": vl_ok[2], "vl_j139": vl_ok[3],
        "lc_isotype_exact": lc_ok,
    }


def main() -> None:
    gdpa = pd.read_csv(PROC_DIR / "gdpa1_clean.csv")
    j17 = pd.read_csv(PROC_DIR / "jain2017_clean.csv")
    j24 = pd.read_csv(PROC_DIR / "jain2024_clean.csv")

    num_acc = verify_numbering_accuracy(gdpa)
    print("=== PURE-PYTHON NUMBERING ACCURACY VS OFFICIAL AHo ===")
    print(json.dumps(num_acc, indent=2))

    # 1. Compute 1D sequence physics (strict Fv-only + optional full-IgG Track B)
    t0 = time.perf_counter()
    gdpa_seq_rows = [
        score_antibody_seq(r["vh"], r["vl"], hc_subtype=r["hc_subtype"], lc_subtype=r["lc_subtype"])
        for _, r in gdpa.iterrows()
    ]
    t_seq = time.perf_counter() - t0
    df_gdpa_seq = pd.DataFrame(gdpa_seq_rows)
    df_gdpa_seq.insert(0, "antibody_name", gdpa["antibody_name"].values)
    df_gdpa_seq.to_csv(PROC_DIR / "features_gdpa1_seq.csv", index=False)
    print(f"\nThermoAb-Seq on {len(gdpa)} GDPa1 antibodies: {t_seq*1000:.1f} ms ({t_seq*1000/len(gdpa):.2f} ms/Ab), {df_gdpa_seq.shape[1]-1} features")

    # Jain 2017 (all uniform IgG1 in Jain 2017 PNAS; compute strict Fv-only!)
    df_j17_seq = pd.DataFrame([score_antibody_seq(r["vh"], r["vl"]) for _, r in j17.iterrows()])
    df_j17_seq.to_csv(PROC_DIR / "features_jain2017_seq.csv", index=False)

    # Jain 2024 (strict Fv-only!)
    df_j24_seq = pd.DataFrame([score_antibody_seq(r["vh"], r["vl"]) for _, r in j24.iterrows()])
    df_j24_seq.to_csv(PROC_DIR / "features_jain2024_seq.csv", index=False)

    # Additional FLAb datasets (Kraft 2019, Jetha 2019, Jain 2023, Garbinski 2023)
    extra_datasets = {
        "kraft2019_heparin": (FLAB_DIR / "kraft2019herapin_relrt.csv", "fitness"),
        "jetha2019_hic": (FLAB_DIR / "jetha2019homology_RT.csv", "fitness"),
        "jain2023_heparin": (FLAB_DIR / "jain2023identifying_HEPRT3.csv", "fitness"),
        "garbinski2023_tm1": (FLAB_DIR / "garbinski2023_tm1.csv", "fitness"),
        "garbinski2023_exp": (FLAB_DIR / "garbinski2023_exp.csv", "fitness"),
    }
    extra_dfs = {}
    for label, (fp, col) in extra_datasets.items():
        df_e = pd.read_csv(fp)
        feats_e = pd.DataFrame([score_antibody_seq(str(r["heavy"]).strip(), str(r["light"]).strip()) for _, r in df_e.iterrows()])
        feats_e.to_csv(PROC_DIR / f"features_{label}_seq.csv", index=False)
        extra_dfs[label] = (df_e, feats_e, col)

    # 2. Compute 3D atomic surface physics across all 244 ABB3 PDBs
    pdb_tasks = []
    for name in gdpa["antibody_name"]:
        p = STRUCT_DIR / f"{name}.pdb"
        if p.exists():
            pdb_tasks.append((name, p))
    t0 = time.perf_counter()
    results_3d: Dict[str, Dict[str, float]] = {}
    with concurrent.futures.ProcessPoolExecutor(max_workers=8) as ex:
        for name, feat_dict in ex.map(_score_3d_one, pdb_tasks):
            results_3d[name] = feat_dict
    t_3d = time.perf_counter() - t0
    print(f"ThermoAb-3D on {len(results_3d)} ABB3 PDBs (8 cores): {t_3d:.2f} s ({t_3d*1000/len(results_3d):.1f} ms/Ab)")

    df_gdpa_3d = pd.DataFrame([results_3d.get(name, {}) for name in gdpa["antibody_name"]])
    df_gdpa_3d.insert(0, "antibody_name", gdpa["antibody_name"].values)
    df_gdpa_3d.to_csv(PROC_DIR / "features_gdpa1_3d.csv", index=False)

    # Map matching 3D features to Jain 2017 (133/137 have matching ABB3 PDBs)
    df_j17_3d = pd.DataFrame([results_3d.get(name, {}) if pd.notna(name) else {} for name in j17["antibody_name"]])
    df_j17_3d.to_csv(PROC_DIR / "features_jain2017_3d.csv", index=False)

    # 3. Print PURE ZERO-SHOT (0 training labels!) Spearman correlations!
    print("\n=== PURE ZERO-SHOT PHYSICS ON GDPa1 (ZERO TRAINING LABELS!) ===")
    zs_checks_gdpa = [
        ("HIC", "zs_hic_seq", "zs_hic_3d", ["sap3d_ww_r10_fv_sum", "sap3d_ww_r10_cdr_sum", "sap3d_bm_r5_fv_sum", "patch3d_hydro_ww_largest", "sasa_arom_cdr_3d", "ww_if_pos_sum_cdr"]),
        ("PR_CHO", "zs_pr_seq", "zs_pr_3d", ["esp3d_pos_fv_74", "esp3d_pos_cdr_74", "scm3d_pos_fv_74", "q_fv_74", "q_cdr_74", "pi_fv", "sasa_calv_cdr_3d"]),
        ("PR_Ova", "zs_pr_seq", "zs_pr_3d", ["esp3d_pos_fv_74", "q_fv_74", "pi_fv"]),
        ("AC-SINS_pH7.4", "zs_acsins_74_seq", "zs_acsins_74_3d", ["esp3d_pos_cdr_74", "esp3d_neg_cdr_74", "esp3d_bipolar_74", "dipole3d_mag_74", "dipole3d_fr_cdr_74", "q_fv_74", "q_cdr_74", "q_vh_x_vl_74", "sasa_calv_cdr_3d", "is_lambda_seq"]),
        ("AC-SINS_pH6.0", "zs_acsins_60_seq", "zs_acsins_60_3d", ["esp3d_pos_cdr_60", "q_fv_60", "q_cdr_60", "dipole3d_mag_60"]),
        ("SMAC", "zs_hic_seq", "zs_hic_3d", ["sap3d_ww_r10_cdr_sum", "sasa_arom_cdr_3d", "zs_pr_3d"]),
        ("HAC", "zs_pr_seq", "zs_pr_3d", ["esp3d_pos_fv_74", "q_fv_74", "pi_fv"]),
        ("Tm2", "zs_tm_seq", "zs_tm_3d", ["aliphatic_fr", "iface3d_vh_vl_bsa", "core3d_buried_ww_oct"]),
        ("Titer", "zs_tm_seq", "zs_tm_3d", ["q_fv_74", "total_liab_cdr", "is_lambda_seq"]),
    ]
    all_gdpa_feat = pd.concat([df_gdpa_seq.drop(columns=["antibody_name"]), df_gdpa_3d.drop(columns=["antibody_name"])], axis=1)
    for assay, f_seq, f_3d, probes in zs_checks_gdpa:
        y = gdpa[assay]
        m1 = y.notna() & all_gdpa_feat[f_seq].notna()
        r1, p1 = spearmanr(y[m1], all_gdpa_feat.loc[m1, f_seq])
        m3 = y.notna() & all_gdpa_feat[f_3d].notna()
        r3, p3 = spearmanr(y[m3], all_gdpa_feat.loc[m3, f_3d])
        print(f"  {assay:14s} | 1D {f_seq:18s}: rho={r1:+.4f} (n={m1.sum():3d}, p={p1:.1e}) | 3D {f_3d:16s}: rho={r3:+.4f} (n={m3.sum():3d}, p={p3:.1e})")
        probe_strs = []
        for pr in probes:
            mp = y.notna() & all_gdpa_feat[pr].notna()
            rp, _ = spearmanr(y[mp], all_gdpa_feat.loc[mp, pr])
            probe_strs.append(f"{pr}={rp:+.3f}")
        print(f"      probes: {', '.join(probe_strs)}")

    print("\n=== PURE ZERO-SHOT PHYSICS ON JAIN 2017 (n=137, 12 ASSAYS!) ===")
    all_j17_feat = pd.concat([df_j17_seq, df_j17_3d], axis=1)
    for assay, f_seq, f_3d in [
        ("HIC", "zs_hic_seq", "zs_hic_3d"),
        ("SMAC", "zs_hic_seq", "zs_hic_3d"),
        ("ACSINS", "zs_acsins_74_seq", "zs_acsins_74_3d"),
        ("SGAC_SINS", "zs_acsins_74_seq", "zs_acsins_74_3d"),
        ("CSI_BLI", "zs_acsins_74_seq", "zs_acsins_74_3d"),
        ("CIC", "zs_pr_seq", "zs_pr_3d"),
        ("PSR", "zs_pr_seq", "zs_pr_3d"),
        ("BVP_ELISA", "zs_pr_seq", "zs_pr_3d"),
        ("ELISA", "zs_pr_seq", "zs_pr_3d"),
        ("Fab_Tm", "zs_tm_seq", "zs_tm_3d"),
        ("HEK_Titer", "zs_tm_seq", "zs_tm_3d"),
    ]:
        y = j17[assay]
        m1 = y.notna() & all_j17_feat[f_seq].notna()
        r1, p1 = spearmanr(y[m1], all_j17_feat.loc[m1, f_seq])
        m3 = y.notna() & all_j17_feat[f_3d].notna()
        r3, p3 = spearmanr(y[m3], all_j17_feat.loc[m3, f_3d])
        print(f"  Jain17 {assay:10s} | 1D: rho={r1:+.4f} (p={p1:.1e}) | 3D (n={m3.sum():3d}): rho={r3:+.4f} (p={p3:.1e})")

    print("\n=== PURE ZERO-SHOT PHYSICS ON JAIN 2024 (n=43, 0% OVERLAP) & EXTRA FLAb ===")
    for assay, f_seq in [
        ("HIC", "zs_hic_seq"),
        ("ACSINS", "zs_acsins_74_seq"),
        ("PSR", "zs_pr_seq"),
        ("Heparin_RT", "zs_pr_seq"),
        ("CIC", "zs_pr_seq"),
        ("Fab_pI", "pi_fv"),
        ("FcRn", "q_fv_60"),
        ("tg32_clearance", "zs_pr_seq"),
        ("tg32_halflife", "zs_pr_seq"),
        ("Tm", "zs_tm_seq"),
    ]:
        y = j24[assay]
        m = y.notna() & df_j24_seq[f_seq].notna()
        r, p = spearmanr(y[m], df_j24_seq.loc[m, f_seq])
        print(f"  Jain24 {assay:15s} | 1D {f_seq:18s}: rho={r:+.4f} (n={m.sum():2d}, p={p:.1e})")

    for label, f_seq in [
        ("kraft2019_heparin", "zs_pr_seq"),
        ("jain2023_heparin", "zs_pr_seq"),
        ("jetha2019_hic", "zs_hic_seq"),
        ("garbinski2023_tm1", "zs_tm_seq"),
    ]:
        df_e, feats_e, col = extra_dfs[label]
        r, p = spearmanr(df_e[col], feats_e[f_seq])
        rq, _ = spearmanr(df_e[col], feats_e["q_fv_74"])
        print(f"  FLAb   {label:17s} | 1D {f_seq:18s}: rho={r:+.4f} (n={len(df_e):3d}, p={p:.1e}) | q_fv_74={rq:+.4f}")


if __name__ == "__main__":
    main()
