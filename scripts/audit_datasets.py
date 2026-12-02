#!/usr/bin/env python3
"""Audit public antibody developability datasets and cross-dataset sequence overlap.

Produces results/dataset_audit.json with exact molecule counts, missingness,
assay ranges, inter-lab experimental ceilings, and sequence-identity overlaps
for strict zero-leakage evaluation.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Sequence

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
FLAB_DIR = RAW_DIR / "flab"
STRUCT_DIR = ROOT / "data" / "structures" / "abb3_gdpa1"
OUT_PATH = ROOT / "results" / "dataset_audit.json"


def nw_identity_batch(
    query: str,
    targets: Sequence[str],
    match: int = 1,
    mismatch: int = -1,
    gap: int = -2,
) -> np.ndarray:
    """Exact Needleman-Wunsch global alignment sequence identity (matches / alignment_columns).

    Scoring: match = +1, mismatch = -1, linear gap = -2 on concatenated VH+VL strings.
    Vectorized across all targets along anti-diagonals with exact deterministic traceback
    (tie-breaking priority: diagonal > up > left).
    """
    m = len(query)
    k_cnt = len(targets)
    if k_cnt == 0:
        return np.empty(0, dtype=np.float64)
    lens = np.array([len(t) for t in targets], dtype=np.int32)
    max_n = int(lens.max())
    q_arr = np.frombuffer(query.encode("ascii"), dtype=np.uint8)
    t_mat = np.zeros((k_cnt, max_n), dtype=np.uint8)
    for idx, t in enumerate(targets):
        if t:
            t_mat[idx, : len(t)] = np.frombuffer(t.encode("ascii"), dtype=np.uint8)

    score = np.empty((k_cnt, m + 1, max_n + 1), dtype=np.int16)
    score[:, 0, :] = np.arange(max_n + 1, dtype=np.int16) * gap
    score[:, :, 0] = np.arange(m + 1, dtype=np.int16) * gap

    for s in range(2, m + max_n + 1):
        i_lo = max(1, s - max_n)
        i_hi = min(m, s - 1)
        i_idx = np.arange(i_lo, i_hi + 1)
        j_idx = s - i_idx
        eq = q_arr[i_idx - 1][None, :] == t_mat[:, j_idx - 1]
        sub = np.where(eq, match, mismatch).astype(np.int16)
        diag = score[:, i_idx - 1, j_idx - 1] + sub
        up = score[:, i_idx - 1, j_idx] + gap
        left = score[:, i_idx, j_idx - 1] + gap
        score[:, i_idx, j_idx] = np.maximum(diag, np.maximum(up, left))

    identities = np.empty(k_cnt, dtype=np.float64)
    for k in range(k_cnt):
        t = targets[k]
        if query == t:
            identities[k] = 1.0
            continue
        i = m
        j = int(lens[k])
        sk = score[k]
        matches = 0
        cols = 0
        while i > 0 or j > 0:
            if i > 0 and j > 0:
                is_eq = query[i - 1] == t[j - 1]
                sc = match if is_eq else mismatch
                if sk[i, j] == sk[i - 1, j - 1] + sc:
                    if is_eq:
                        matches += 1
                    i -= 1
                    j -= 1
                    cols += 1
                    continue
            if i > 0 and sk[i, j] == sk[i - 1, j] + gap:
                i -= 1
                cols += 1
            else:
                j -= 1
                cols += 1
        identities[k] = matches / cols if cols > 0 else 0.0
    return identities


def global_seq_id(a: str, b: str, match: int = 1, mismatch: int = -1, gap: int = -2) -> float:
    """Exact Needleman-Wunsch global alignment identity (matches / alignment_columns)."""
    if a == b:
        return 1.0
    return float(nw_identity_batch(a, [b], match=match, mismatch=mismatch, gap=gap)[0])


def max_global_seq_ids(queries: Sequence[str], targets: Sequence[str]) -> np.ndarray:
    """Compute exact max Needleman-Wunsch global identity of each query against all targets."""
    target_set = set(targets)
    out = np.empty(len(queries), dtype=np.float64)
    for idx, q in enumerate(queries):
        if q in target_set:
            out[idx] = 1.0
        else:
            out[idx] = float(nw_identity_batch(q, targets).max())
    return out


def load_gdpa1() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "GDPa1_v1.2_20250814.csv")
    df["vh"] = df["vh_protein_sequence"].astype(str).str.strip()
    df["vl"] = df["vl_protein_sequence"].astype(str).str.strip()
    return df


def load_jain2017() -> pd.DataFrame:
    mapping = {
        "ACSINS": "jain2017biophysical_ACSINS.csv",
        "HIC": "jain2017biophyscial_HICRT.csv",
        "PSR": "jain2017biophysical_PSR.csv",
        "BVP_ELISA": "jain2017biophysical_BVPELISA.csv",
        "ELISA": "jain2017biophysical_ELISA.csv",
        "CIC": "jain2017biophysical_CICRT.csv",
        "SMAC": "jain2017biophysical_SMACRT.csv",
        "CSI_BLI": "jain2017biophysical_CSIBLI.csv",
        "SGAC_SINS": "jain2017biophysical_SGACSINS.csv",
        "SAS": "jain2017biophysical_SAS.csv",
        "HEK_Titer": "jain2017biophysical_HEK.csv",
        "Fab_Tm": "jain2017biophysical_Tm.csv",
    }
    merged = None
    for assay, fname in mapping.items():
        df = pd.read_csv(FLAB_DIR / fname)
        sub = df[["heavy", "light", "fitness"]].copy()
        sub["vh"] = sub["heavy"].astype(str).str.strip()
        sub["vl"] = sub["light"].astype(str).str.strip()
        sub = sub[["vh", "vl", "fitness"]].rename(columns={"fitness": assay})
        merged = sub if merged is None else merged.merge(sub, on=["vh", "vl"], how="outer")
    return merged


def load_jain2024() -> pd.DataFrame:
    mapping = {
        "ACSINS": ("jain2024assessment_ACSINS.csv", None),
        "HIC": ("jain2024assessment_HIC.csv", None),
        "PSR": ("jain2024assessment_PSR.csv", None),
        "CIC": ("jain2024assessment_CIC.csv", None),
        "CSSINS": ("jain2024assessment_CSSINS.csv", None),
        "SEC": ("jain2024assessment_SEC.csv", None),
        "Fab_pI": ("jain2024assessment_Fab_pI.csv", None),
        "Heparin_RT": ("jain2024assessment_Herapin_RT.csv", None),
        "Tm": ("jain2024assessment_Tm.csv", None),
        "FcRn": ("jain2024assessment_FcRn.csv", None),
        "tg32_clearance": ("jain2024assessment_tg32_clearance.csv", None),
        "tg32_halflife": ("jain2024assessment_tg32_halflife.csv", None),
    }
    merged = None
    for assay, (fname, _) in mapping.items():
        df = pd.read_csv(FLAB_DIR / fname)
        val_col = [c for c in df.columns if c not in ("heavy", "light", "fitness")][-1]
        if "fitness" in df.columns:
            val_col = "fitness"
        sub = df[["heavy", "light", val_col]].copy()
        sub["vh"] = sub["heavy"].astype(str).str.strip()
        sub["vl"] = sub["light"].astype(str).str.strip()
        sub[assay] = pd.to_numeric(sub[val_col], errors="coerce")
        sub = sub[["vh", "vl", assay]]
        merged = sub if merged is None else merged.merge(sub, on=["vh", "vl"], how="outer")
    return merged


def main() -> None:
    gdpa = load_gdpa1()
    j17 = load_jain2017()
    j24 = load_jain2024()
    kraft = pd.read_csv(FLAB_DIR / "kraft2019herapin_relrt.csv")
    jetha = pd.read_csv(FLAB_DIR / "jetha2019homology_RT.csv")
    garb_tm = pd.read_csv(FLAB_DIR / "garbinski2023_tm1.csv")
    garb_exp = pd.read_csv(FLAB_DIR / "garbinski2023_exp.csv")
    j23_hep = pd.read_csv(FLAB_DIR / "jain2023identifying_HEPRT3.csv")

    gdpa_assays = [
        "HIC", "Tm2", "Titer", "PR_CHO", "AC-SINS_pH7.4",
        "AC-SINS_pH6.0", "PR_Ova", "SMAC", "HAC", "Tonset", "Tm1", "Purity", "SEC %Monomer",
    ]
    gdpa_summary = {}
    for a in gdpa_assays:
        vals = gdpa[a].dropna()
        gdpa_summary[a] = {
            "n": int(len(vals)),
            "missing": int(gdpa[a].isna().sum()),
            "min": round(float(vals.min()), 4),
            "median": round(float(vals.median()), 4),
            "mean": round(float(vals.mean()), 4),
            "std": round(float(vals.std()), 4),
            "max": round(float(vals.max()), 4),
        }

    # Exact and sequence-identity overlaps
    gdpa_fvs = (gdpa["vh"] + gdpa["vl"]).tolist()
    j17_fvs = (j17["vh"] + j17["vl"]).tolist()
    j24_fvs = (j24["vh"] + j24["vl"]).tolist()
    jetha_fvs = (jetha["heavy"].astype(str).str.strip() + jetha["light"].astype(str).str.strip()).tolist()

    gdpa_pairs = set(zip(gdpa["vh"], gdpa["vl"]))
    j17_pairs = set(zip(j17["vh"], j17["vl"]))
    j24_pairs = set(zip(j24["vh"], j24["vl"]))

    max_id_gdpa_vs_j17 = max_global_seq_ids(gdpa_fvs, j17_fvs)
    max_id_j24_vs_gdpa = max_global_seq_ids(j24_fvs, gdpa_fvs)
    max_id_jetha_vs_gdpa = max_global_seq_ids(jetha_fvs, gdpa_fvs)

    # Inter-lab experimental correlation on shared GDPa1 <-> Jain2017 antibodies
    shared = gdpa.merge(j17, on=["vh", "vl"], how="inner")
    interlab = {}
    for g_col, j_col in [
        ("HIC", "HIC"),
        ("AC-SINS_pH7.4", "ACSINS"),
        ("AC-SINS_pH6.0", "ACSINS"),
        ("PR_CHO", "PSR"),
        ("PR_Ova", "PSR"),
        ("SMAC", "SMAC"),
        ("Titer", "HEK_Titer"),
        ("Tm2", "Fab_Tm"),
        ("Tm1", "Fab_Tm"),
    ]:
        # Handle same column name suffix
        c1 = f"{g_col}_x" if f"{g_col}_x" in shared.columns else g_col
        c2 = f"{j_col}_y" if f"{j_col}_y" in shared.columns else j_col
        sub = shared[[c1, c2]].dropna()
        rho, pval = spearmanr(sub[c1], sub[c2])
        interlab[f"{g_col}_vs_Jain2017_{j_col}"] = {
            "n": int(len(sub)),
            "spearman": round(float(rho), 4),
            "p_value": float(f"{pval:.3e}"),
        }

    # PDB coverage
    pdb_files = {p.stem for p in STRUCT_DIR.glob("*.pdb")}
    gdpa_pdb_count = int(gdpa["antibody_name"].isin(pdb_files).sum())
    j17_with_name = j17.merge(gdpa[["vh", "vl", "antibody_name"]].drop_duplicates(["vh", "vl"]), on=["vh", "vl"], how="left")
    j17_pdb_count = int(j17_with_name["antibody_name"].isin(pdb_files).sum())

    # Save cleaned merged tables for downstream reproducibility
    proc_dir = ROOT / "data" / "processed"
    proc_dir.mkdir(parents=True, exist_ok=True)
    gdpa_out = gdpa.copy()
    gdpa_out["in_jain2017_exact"] = [
        (h, l) in j17_pairs for h, l in zip(gdpa_out["vh"], gdpa_out["vl"])
    ]
    gdpa_out["max_fv_id_to_jain2017"] = np.round(max_id_gdpa_vs_j17, 4)
    gdpa_out["has_abb3_pdb"] = gdpa_out["antibody_name"].isin(pdb_files)
    gdpa_out.to_csv(proc_dir / "gdpa1_clean.csv", index=False)

    j17_out = j17_with_name.copy()
    j17_out["in_gdpa1_exact"] = [
        (h, l) in gdpa_pairs for h, l in zip(j17_out["vh"], j17_out["vl"])
    ]
    j17_out["has_abb3_pdb"] = j17_out["antibody_name"].isin(pdb_files)
    j17_out.to_csv(proc_dir / "jain2017_clean.csv", index=False)

    j24_out = j24.copy()
    j24_out["max_fv_id_to_gdpa1"] = np.round(max_id_j24_vs_gdpa, 4)
    j24_out.to_csv(proc_dir / "jain2024_clean.csv", index=False)

    audit = {
        "alignment_method": "Needleman-Wunsch global alignment (match=+1, mismatch=-1, gap=-2; identity=matches/alignment_columns on VH+VL)",
        "datasets": {
            "GDPa1": {
                "source": "ginkgobioworks/abdev-benchmark (GDPa1_v1.2_20250814.csv)",
                "rows": int(len(gdpa)),
                "unique_fv": int(len(gdpa_pairs)),
                "duplicate_fv_note": "iscalimab & lucatumumab share identical VH+VL, both in fold 1",
                "hc_subtypes": gdpa["hc_subtype"].value_counts().to_dict(),
                "lc_subtypes": gdpa["lc_subtype"].value_counts().to_dict(),
                "abb3_pdb_coverage": f"{gdpa_pdb_count}/{len(gdpa)}",
                "assays": gdpa_summary,
            },
            "Jain2017": {
                "source": "Graylab/FLAb (Jain et al. 2017 PNAS, 12 biophysical assays)",
                "rows": int(len(j17)),
                "unique_fv": int(len(j17_pairs)),
                "exact_overlap_with_GDPa1": int(len(gdpa_pairs & j17_pairs)),
                "abb3_pdb_coverage": f"{j17_pdb_count}/{len(j17)}",
                "assays": {c: int(j17[c].notna().sum()) for c in j17.columns if c not in ("vh", "vl")},
            },
            "Jain2024": {
                "source": "Graylab/FLAb (Jain et al. 2024, 12 assays incl. tg32 PK)",
                "rows": int(len(j24)),
                "unique_fv": int(len(j24_pairs)),
                "exact_overlap_with_GDPa1": int(len(gdpa_pairs & j24_pairs)),
                "max_fv_id_to_GDPa1_max": round(float(max_id_j24_vs_gdpa.max()), 4),
                "count_lt_90pct_id_to_GDPa1": int((max_id_j24_vs_gdpa < 0.90).sum()),
            },
            "Jetha2019_HIC": {
                "source": "Graylab/FLAb (jetha2019homology_RT.csv)",
                "rows": int(len(jetha)),
                "max_fv_id_to_GDPa1_max": round(float(max_id_jetha_vs_gdpa.max()), 4),
                "count_lt_90pct_id_to_GDPa1": int((max_id_jetha_vs_gdpa < 0.90).sum()),
            },
            "Kraft2019_Heparin": {"source": "Graylab/FLAb", "rows": int(len(kraft))},
            "Jain2023_Heparin": {"source": "Graylab/FLAb", "rows": int(len(j23_hep))},
            "Garbinski2023": {"rows_tm1": int(len(garb_tm)), "rows_exp": int(len(garb_exp))},
        },
        "cross_dataset_disjoint_counts": {
            "GDPa1_not_exact_in_Jain2017": int((~gdpa_out["in_jain2017_exact"]).sum()),
            "GDPa1_lt_90pct_id_to_Jain2017": int((max_id_gdpa_vs_j17 < 0.90).sum()),
            "GDPa1_lt_85pct_id_to_Jain2017": int((max_id_gdpa_vs_j17 < 0.85).sum()),
            "Jain2024_lt_95pct_id_to_GDPa1": int((max_id_j24_vs_gdpa < 0.95).sum()),
            "Jain2024_lt_90pct_id_to_GDPa1": int((max_id_j24_vs_gdpa < 0.90).sum()),
        },
        "interlab_experimental_ceilings": interlab,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w") as f:
        json.dump(audit, f, indent=2)
    print(json.dumps(audit["cross_dataset_disjoint_counts"], indent=2))
    print(json.dumps(audit["interlab_experimental_ceilings"], indent=2))
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
