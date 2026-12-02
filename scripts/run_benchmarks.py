#!/usr/bin/env python3
"""Comprehensive zero-leakage benchmarking suite for ThermoAb.

Evaluates:
  1. Pure zero-shot physics & evolutionary PLL (0 developability labels) across
     GDPa1, Jain 2017 (12 assays), Jain 2024 (12 assays incl. in vivo PK),
     Kraft 2019, Jain 2023, Jetha 2019, and Garbinski 2023.
  2. Official GDPa1 5-fold hierarchical-cluster CV (strict nested inner CV for
     every hyperparameter and physics gate g_phys; zero leakage):
       - Track A: Strict Fv-only (VH+VL + ABB3 3D structures, zero isotype labels)
       - Track B: Full-IgG (adds official heldout-schema hc_subtype / lc_subtype)
     compared against OneHot, TAP-5, ESM-2 650M, AntiBERTa2, AbLang2-paired,
     MultiLM-Ensemble, and all 17 published abdev-benchmark official baselines.
  3. Strict zero-overlap cross-dataset transfer (<90% Needleman-Wunsch Fv identity):
       - Jain 2017 (137) -> GDPa1-disjoint (105)
       - GDPa1-disjoint (105) -> Jain 2017 (137, 9 assays)
       - GDPa1 (246) -> Jain 2024 (43, 0% exact; & <90% id subset n=37)
       - GDPa1 (246) -> Jetha 2019 HIC (97 variants of one parental scaffold, all <90% id)
  4. 5,000-bootstrap 95% CIs, paired bootstrap two-sided p-values, clinical
     red-flag ROC-AUC, learned physics gate diagnostics, and 3D ablations.
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler, StandardScaler

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from thermoab.fusion import (
    CLINICAL_RED_FLAGS,
    _batch_spearman,
    bootstrap_metrics,
    fit_and_predict_cross_dataset,
    nested_cv_physics_gated,
    nested_cv_single_expert,
    paired_bootstrap_test,
    safe_spearman,
)

PROC_DIR = ROOT / "data" / "processed"
EMB_DIR = PROC_DIR / "embeddings"
FLAB_DIR = ROOT / "data" / "raw" / "flab"
EVAL_DIR = ROOT / "data" / "raw" / "abdev_official_eval"
RES_DIR = ROOT / "results"
RES_DIR.mkdir(parents=True, exist_ok=True)

CORE5 = ["HIC", "Tm2", "Titer", "PR_CHO", "AC-SINS_pH7.4"]

# Compact, physically interpretable non-redundant feature sets (strictly Fv-only Track A)
SEQ_PHYS_COLS = [
    # Exact Henderson-Hasselbalch titration & pI
    "q_vh_74", "q_vl_74", "q_fv_74", "q_fv_abs_74", "q_cdr_74", "q_cdrh_74", "q_cdrl_74",
    "q_fr_74", "q_h1_74", "q_h2_74", "q_h3_74", "q_l1_74", "q_l2_74", "q_l3_74",
    "q_fv_60", "q_cdr_60", "dq_fv_60_74", "dq_cdr_60_74",
    "pi_fv", "pi_vh", "pi_vl", "pi_cdr", "pi_vh_minus_vl",
    # Colloidal dipole & charge patterning
    "q_vh_x_vl_74", "q_vh_minus_vl_74", "q_vh_vl_asym_74", "q_cdr_minus_fr_74",
    "q_cdr_x_fr_74", "dlvo_dipole_ratio_74",
    "max_pos_patch_cdr5", "min_neg_patch_cdr5", "sum_pos_patch_cdr5", "sum_neg_patch_cdr5",
    "max_pos_patch_fv7", "min_neg_patch_fv7", "sum_pos_patch_fv7", "sum_neg_patch_fv7",
    "bipolar_patch_cdr5", "scd_cdr_74", "scd_fv_74", "kappa_proxy_cdr", "kappa_proxy_fv",
    # Arg-vs-Lys asymmetry & anionic solubilization
    "arg_cdr", "lys_cdr", "asp_glu_cdr", "his_cdr", "arg_minus_lys_cdr", "arg_minus_lys_fv",
    "arg_frac_pos_fv", "arg_h3", "pos_minus_neg_rk_de_cdr", "charged_frac_cdr", "charged_frac_fv",
    # CALVADOS-2, Wimley-White, Black-Mould, aromatic/cation-pi stickiness
    "calv_mean_cdr", "calv_sum_cdr", "calv_mean_h3", "calv_sum_h3", "calv_mean_cdrh", "calv_mean_cdrl",
    "calv_mean_fv", "calv_excess_cdr", "calv_max_patch_cdr5", "calv_pos_patch_cdr5",
    "ww_if_sum_cdr", "ww_if_mean_cdr", "ww_if_pos_sum_cdr", "ww_if_pos_sum_h3", "ww_if_pos_sum_fv",
    "ww_if_max_patch_cdr5", "ww_if_pos_patch_cdr5",
    "ww_oct_mean_cdr", "ww_oct_pos_sum_cdr", "ww_oct_mean_fr", "ww_oct_mean_fv",
    "sap1d_bm_sum_cdr", "sap1d_bm_max_cdr5", "sap1d_bm_pos_cdr5", "sap1d_bm_max_fv7", "sap1d_bm_pos_fv7",
    "kd_mean_cdr", "kd_mean_fr", "kd_mean_fv",
    "trp_cdr", "tyr_cdr", "phe_cdr", "arom_cdr", "arom_frac_cdr", "arom_h3", "arom_fv", "cation_pi_cdr",
    # Loop lengths, beta-zipper, framework stability, liabilities, LC class
    "len_vh", "len_vl", "len_cdr_h1", "len_cdr_h2", "len_cdr_h3", "len_cdr_l1", "len_cdr_l2", "len_cdr_l3",
    "len_cdr_total", "beta_prop_cdr", "alpha_prop_cdr", "neg_dg_beta_cdr",
    "aliphatic_fr", "aliphatic_fv", "gly_pro_frac_h3", "is_lambda_seq",
    "unpaired_cys_fv", "n_glyco_cdr", "deamid_cdr", "isom_cdr", "ox_cdr", "total_liab_cdr",
    # Pure zero-shot potentials
    "zs_hic_seq", "zs_pr_seq", "zs_acsins_74_seq", "zs_acsins_60_seq", "zs_tm_seq",
]

ISOTYPE_COLS = [
    "is_igg1", "is_igg2", "is_igg4", "is_lambda_const",
    "q_full_igg_74", "q_full_igg_60", "q_const_hc_74", "q_fv_x_fc_74", "pi_full_igg",
]

TAP5_COLS = [
    "len_cdr_total",         # TAP CDR length
    "sap1d_bm_pos_cdr5",     # TAP PSH (hydrophobic patch proxy)
    "sum_pos_patch_cdr5",    # TAP PPC (positive charge patch proxy)
    "sum_neg_patch_cdr5",    # TAP PNC (negative charge patch proxy)
    "q_vh_x_vl_74",          # TAP SFvCSP (VH * VL charge product)
]

# Core 3D physical feature columns (from physics_3d.py)
PHYS_3D_COLS = [
    "sasa_total_3d", "sasa_cdr_3d", "sasa_h3_3d", "sasa_arom_fv_3d", "sasa_arom_cdr_3d",
    "sasa_trp_cdr_3d", "sasa_tyr_cdr_3d", "sasa_phe_cdr_3d",
    "asp_em86_fv_3d", "asp_em86_cdr_3d", "asp_em86_h3_3d", "asp_em86_sc_fv_3d", "asp_em86_sc_cdr_3d",
    "sasa_c_arom_fv_3d", "sasa_c_arom_cdr_3d", "sasa_c_aliph_fv_3d", "sasa_c_aliph_cdr_3d",
    "sasa_apolar_fv_3d", "sasa_apolar_cdr_3d", "sasa_apolar_frac_fv_3d", "sasa_apolar_frac_cdr_3d",
    "sasa_npos_fv_3d", "sasa_oneg_fv_3d", "sasa_npos_cdr_3d", "sasa_oneg_cdr_3d",
    "dg_surf_ww_if_fv_3d", "dg_surf_ww_if_cdr_3d", "dg_surf_ww_oct_fv_3d", "dg_surf_ww_oct_cdr_3d",
    "dg_surf_bm_fv_3d", "dg_surf_bm_cdr_3d", "sasa_hydro_ww_fv_3d", "sasa_hydro_ww_cdr_3d",
    "sasa_calv_fv_3d", "sasa_calv_cdr_3d", "sasa_calv_h3_3d",
    "sap3d_bm_r5_fv_sum", "sap3d_bm_r5_cdr_sum", "sap3d_bm_r5_max", "sap3d_bm_r5_top10", "sap3d_bm_r5_net_cdr",
    "sap3d_bm_r10_fv_sum", "sap3d_bm_r10_cdr_sum", "sap3d_bm_r10_max", "sap3d_bm_r10_top10", "sap3d_bm_r10_net_cdr",
    "sap3d_ww_r5_fv_sum", "sap3d_ww_r5_cdr_sum", "sap3d_ww_r5_max", "sap3d_ww_r5_top10", "sap3d_ww_r5_net_cdr",
    "sap3d_ww_r10_fv_sum", "sap3d_ww_r10_cdr_sum", "sap3d_ww_r10_max", "sap3d_ww_r10_top10", "sap3d_ww_r10_net_cdr",
    "sap3d_calv_r5_cdr_sum", "sap3d_calv_r10_cdr_sum",
    "patch3d_hydro_ww_largest", "patch3d_hydro_ww_top2", "patch3d_hydro_bm_largest", "patch3d_hydro_cdr_largest",
    "q_exp_fv_74_3d", "q_exp_cdr_74_3d", "q_exp_pos_cdr_74_3d", "q_exp_neg_cdr_74_3d",
    "q_exp_fv_60_3d", "q_exp_cdr_60_3d",
    "esp3d_pos_fv_74", "esp3d_neg_fv_74", "esp3d_pos_cdr_74", "esp3d_neg_cdr_74",
    "esp3d_net_fv_74", "esp3d_net_cdr_74", "esp3d_cdr_minus_fr_74", "esp3d_std_74", "esp3d_span_74", "esp3d_bipolar_74",
    "esp3d_pos_fv_60", "esp3d_neg_fv_60", "esp3d_pos_cdr_60", "esp3d_neg_cdr_60", "esp3d_net_fv_60", "esp3d_net_cdr_60",
    "scm3d_pos_fv_74", "scm3d_neg_fv_74", "scm3d_pos_cdr_74", "scm3d_neg_cdr_74",
    "scm3d_pos_fv_60", "scm3d_neg_fv_60",
    "patch3d_pos_largest_74", "patch3d_neg_largest_74", "patch3d_pos_largest_60", "patch3d_neg_largest_60",
    "dipole3d_mag_74", "dipole3d_vh_vl_74", "dipole3d_fr_cdr_74", "dipole3d_exp_fr_cdr_74", "dipole3d_to_q_74", "quadrupole3d_fr_cdr_74",
    "dipole3d_mag_60", "dipole3d_fr_cdr_60", "dipole3d_exp_fr_cdr_60",
    "core3d_buried_ww_oct", "core3d_buried_frac", "core3d_hydro_frustration",
    "iface3d_vh_vl_contacts", "iface3d_vh_vl_bsa", "salt_bridges_3d", "h3_protrusion_3d",
    "zs_hic_3d", "zs_pr_3d", "zs_acsins_74_3d", "zs_acsins_60_3d", "zs_tm_3d",
]


def load_embeddings_for(vhs: pd.Series, vls: pd.Series) -> Dict[str, np.ndarray]:
    df_u = pd.read_csv(EMB_DIR / "unique_antibodies.csv")
    idx_map = {(r["vh"].strip(), r["vl"].strip()): int(r["idx"]) for _, r in df_u.iterrows()}
    rows = [idx_map[(str(h).strip(), str(l).strip())] for h, l in zip(vhs, vls)]
    idx = np.array(rows, dtype=np.int64)

    out: Dict[str, np.ndarray] = {}
    ab2 = np.load(EMB_DIR / "ablang2_paired.npz")
    out["ablang2_seq"] = ab2["seq_emb"][idx]
    out["ablang2_full"] = np.hstack([ab2["seq_emb"][idx], ab2["vh_emb"][idx], ab2["vl_emb"][idx], ab2["cdr_emb"][idx]])
    out["ablang2_ll_fv"] = ab2["ll_fv"][idx]

    if (EMB_DIR / "ablang2_masked_pll.npz").exists():
        pll = np.load(EMB_DIR / "ablang2_masked_pll.npz")
        out["ablang2_pll_fv"] = pll["pll_fv"][idx]
        out["ablang2_pll_fr"] = pll["pll_fr"][idx]
        out["ablang2_pll_cdr"] = pll["pll_cdr"][idx]
        out["ablang2_pll_vh"] = pll["pll_vh"][idx]
        out["ablang2_pll_vl"] = pll["pll_vl"][idx]
        out["ablang2_pll_h3"] = pll["pll_h3"][idx]
        out["ablang2_pll_mat"] = np.column_stack([
            pll["pll_fv"][idx], pll["pll_fr"][idx], pll["pll_cdr"][idx],
            pll["pll_vh"][idx], pll["pll_vl"][idx], pll["pll_h3"][idx],
        ])

    if (EMB_DIR / "esm2_650m.npz").exists():
        esm = np.load(EMB_DIR / "esm2_650m.npz")
        out["esm2_vh_vl"] = np.hstack([esm["vh_emb"][idx], esm["vl_emb"][idx]])
        out["esm2_full"] = np.hstack([esm["vh_emb"][idx], esm["vl_emb"][idx], esm["cdr_emb"][idx]])
        out["esm2_ll_fr"] = esm["ll_fr"][idx]

    if (EMB_DIR / "antiberta2.npz").exists():
        aberta = np.load(EMB_DIR / "antiberta2.npz")
        out["antiberta2_vh_vl"] = np.hstack([aberta["vh_emb"][idx], aberta["vl_emb"][idx]])
        out["antiberta2_ll"] = 0.5 * (aberta["ll_vh"][idx] + aberta["ll_vl"][idx])

    return out


def encode_aho_onehot(gdpa: pd.DataFrame) -> np.ndarray:
    alphabet = "ACDEFGHIKLMNPQRSTVWY-"
    ch2i = {c: i for i, c in enumerate(alphabet)}
    k = len(alphabet)
    mats = []
    for col in ("heavy_aligned_aho", "light_aligned_aho"):
        seqs = gdpa[col].tolist()
        L = len(seqs[0])
        arr = np.zeros((len(seqs), L * k), dtype=np.float32)
        for r_i, s in enumerate(seqs):
            for p_i, ch in enumerate(s[:L]):
                arr[r_i, p_i * k + ch2i.get(ch, k - 1)] = 1.0
        mats.append(arr)
    return np.hstack(mats)


def cv_random_forest(X: np.ndarray, y: np.ndarray, folds: np.ndarray, use_pca: bool = False) -> np.ndarray:
    valid = np.isfinite(y)
    preds = np.full(len(y), np.nan, dtype=np.float64)
    for f in np.unique(folds[valid]):
        te_m = valid & (folds == f)
        tr_m = valid & (folds != f)
        steps = [("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]
        if use_pca:
            steps.append(("pca", PCA(n_components=min(32, tr_m.sum() - 2), random_state=42)))
        steps.append(("rf", RandomForestRegressor(n_estimators=200, max_depth=8, min_samples_leaf=3, random_state=42, n_jobs=-1)))
        pipe = Pipeline(steps)
        pipe.fit(X[tr_m], y[tr_m])
        preds[te_m] = pipe.predict(X[te_m])
    return preds


def fold_avg_spearman(y_true: np.ndarray, y_pred: np.ndarray, folds: np.ndarray) -> float:
    vals = []
    for f in np.unique(folds):
        m = (folds == f) & np.isfinite(y_true) & np.isfinite(y_pred)
        if m.sum() >= 5:
            vals.append(safe_spearman(y_true[m], y_pred[m]))
    return float(np.mean(vals)) if vals else float("nan")


def load_official_abdev_baselines() -> Dict[str, Dict[str, float]]:
    out: Dict[str, Dict[str, float]] = {}
    for fp in sorted(EVAL_DIR.glob("*_cv.csv")):
        df = pd.read_csv(fp)
        sub = df[(df["split"] == "test") & (df["fold"] == "aggregated")]
        if len(sub) == 0:
            continue
        model = sub["model"].iloc[0]
        raw = {r["assay"]: float(r["spearman"]) for _, r in sub.iterrows() if r["assay"] in CORE5}
        d = {a: round(v, 4) for a, v in raw.items()}
        if len(raw) == 5:
            # Compute Mean5 from unrounded CSV floats before rounding to 4 decimals
            d["Mean5"] = round(float(np.mean([raw[a] for a in CORE5])), 4)
        out[model] = d
    return out


def make_zs_combined(seq_df: pd.DataFrame, d3_df: Optional[pd.DataFrame], assay: str, pll_fv: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
    """Return (zs_seq, zs_3d_with_seq_fallback) for a given assay (ZERO training labels)."""
    seq_map = {
        "HIC": "zs_hic_seq",
        "SMAC": "zs_hic_seq",
        "PR_CHO": "zs_pr_seq",
        "PR_Ova": "zs_pr_seq",
        "HAC": "zs_pr_seq",
        "AC-SINS_pH7.4": "zs_acsins_74_seq",
        "AC-SINS_pH6.0": "zs_acsins_60_seq",
        "Tm2": "zs_tm_seq",
        "Titer": "zs_tm_seq",
    }
    d3_map = {
        "HIC": "zs_hic_3d",
        "SMAC": "zs_hic_3d",
        "PR_CHO": "zs_pr_3d",
        "PR_Ova": "zs_pr_3d",
        "HAC": "zs_pr_3d",
        "AC-SINS_pH7.4": "zs_acsins_74_3d",
        "AC-SINS_pH6.0": "zs_acsins_60_3d",
        "Tm2": "zs_tm_3d",
        "Titer": "zs_tm_3d",
    }
    s_arr = seq_df[seq_map[assay]].to_numpy(dtype=np.float64)
    if d3_df is None or d3_map[assay] not in d3_df.columns:
        return s_arr, s_arr.copy()
    d_arr = d3_df[d3_map[assay]].to_numpy(dtype=np.float64)
    # Standardized fallback to 1D for the 2/246 missing ABB3 structures (purely unsupervised standardization)
    miss = ~np.isfinite(d_arr)
    if miss.any():
        ok = ~miss
        s_z = (s_arr - np.mean(s_arr[ok])) / (np.std(s_arr[ok]) + 1e-8)
        d_filled = d_arr.copy()
        d_filled[miss] = np.mean(d_arr[ok]) + s_z[miss] * np.std(d_arr[ok])
        return s_arr, d_filled
    return s_arr, d_arr


def main() -> None:
    gdpa = pd.read_csv(PROC_DIR / "gdpa1_clean.csv")
    f_gdpa_seq = pd.read_csv(PROC_DIR / "features_gdpa1_seq.csv")
    f_gdpa_3d = pd.read_csv(PROC_DIR / "features_gdpa1_3d.csv")
    j17 = pd.read_csv(PROC_DIR / "jain2017_clean.csv")
    f_j17_seq = pd.read_csv(PROC_DIR / "features_jain2017_seq.csv")
    f_j17_3d = pd.read_csv(PROC_DIR / "features_jain2017_3d.csv")
    j24 = pd.read_csv(PROC_DIR / "jain2024_clean.csv")
    f_j24_seq = pd.read_csv(PROC_DIR / "features_jain2024_seq.csv")
    jetha = pd.read_csv(FLAB_DIR / "jetha2019homology_RT.csv")
    f_jetha_seq = pd.read_csv(PROC_DIR / "features_jetha2019_hic_seq.csv")

    emb_g = load_embeddings_for(gdpa["vh"], gdpa["vl"])
    emb_j17 = load_embeddings_for(j17["vh"], j17["vl"])
    emb_j24 = load_embeddings_for(j24["vh"], j24["vl"])
    emb_jetha = load_embeddings_for(jetha["heavy"], jetha["light"])

    folds = gdpa["hierarchical_cluster_IgG_isotype_stratified_fold"].to_numpy(dtype=int)

    # Feature matrices for GDPa1
    X_onehot = encode_aho_onehot(gdpa)
    X_tap5 = f_gdpa_seq[TAP5_COLS].to_numpy(dtype=np.float64)
    X_seq = f_gdpa_seq[SEQ_PHYS_COLS].to_numpy(dtype=np.float64)
    X_3d_only = f_gdpa_3d[PHYS_3D_COLS].to_numpy(dtype=np.float64)
    X_phys3d = np.hstack([X_seq, X_3d_only])
    X_iso = f_gdpa_seq[ISOTYPE_COLS].to_numpy(dtype=np.float64)
    X_phys3d_igg = np.hstack([X_phys3d, X_iso])

    # LM expert matrices (strictly Fv-only)
    X_esm2 = emb_g["esm2_vh_vl"]
    X_ablang2 = emb_g["ablang2_full"]
    X_aberta2 = emb_g["antiberta2_vh_vl"]
    lm_experts_g = [X_ablang2, X_esm2, X_aberta2]
    if "ablang2_pll_mat" in emb_g:
        # Append 6-d unsupervised evolutionary PLL directly to AbLang2 expert
        X_ablang2_pll = np.hstack([X_ablang2, emb_g["ablang2_pll_mat"]])
        lm_experts_g = [X_ablang2_pll, X_esm2, X_aberta2]
    else:
        X_ablang2_pll = X_ablang2

    # =========================================================================
    # 1. PURE ZERO-SHOT BENCHMARK (ZERO DEVELOPABILITY TRAINING LABELS!)
    # =========================================================================
    print("=" * 95)
    print("BENCHMARK 1: PURE ZERO-SHOT PHYSICS + EVOLUTIONARY PLL (ZERO DEVELOPABILITY LABELS!)")
    print("=" * 95)
    zs_results: Dict[str, Dict] = {"GDPa1": {}, "Jain2017": {}, "Jain2024": {}, "Extra_FLAb": {}}

    for assay in ["HIC", "PR_CHO", "AC-SINS_pH7.4", "Tm2", "Titer", "AC-SINS_pH6.0", "PR_Ova", "SMAC", "HAC"]:
        y = gdpa[assay].to_numpy(dtype=np.float64)
        zs_s, zs_3 = make_zs_combined(f_gdpa_seq, f_gdpa_3d, assay)
        rf_cfg = CLINICAL_RED_FLAGS.get(assay)
        m_seq = bootstrap_metrics(y, zs_s, redflag_cfg=rf_cfg)
        m_3d = bootstrap_metrics(y, zs_3, redflag_cfg=rf_cfg)
        # Strict 244-PDB-only subset check (no 1D fallback)
        d3_col = {"HIC":"zs_hic_3d","SMAC":"zs_hic_3d","PR_CHO":"zs_pr_3d","PR_Ova":"zs_pr_3d","HAC":"zs_pr_3d","AC-SINS_pH7.4":"zs_acsins_74_3d","AC-SINS_pH6.0":"zs_acsins_60_3d","Tm2":"zs_tm_3d","Titer":"zs_tm_3d"}[assay]
        m_3d_strict = bootstrap_metrics(y, f_gdpa_3d[d3_col].to_numpy(dtype=np.float64), redflag_cfg=rf_cfg)
        m_pll = bootstrap_metrics(y, emb_g["ablang2_pll_fv"], redflag_cfg=rf_cfg) if "ablang2_pll_fv" in emb_g else None
        # Zero-shot domain-routed ThermoAb-ZS-Hybrid: physics for extrinsic assays, PLL for intrinsic Titer/Tm2
        zs_hyb = emb_g["ablang2_pll_fv"] if (assay in ("Titer", "Tm2") and "ablang2_pll_fv" in emb_g) else zs_3
        m_hyb = bootstrap_metrics(y, zs_hyb, redflag_cfg=rf_cfg)
        zs_results["GDPa1"][assay] = {
            "ThermoAb_ZS_Seq": m_seq,
            "ThermoAb_ZS_3D": m_3d,
            "ThermoAb_ZS_3D_strict244": m_3d_strict,
            "AbLang2_PLL": m_pll,
            "ThermoAb_ZS_Hybrid": m_hyb,
        }
        pll_str = f"{m_pll['spearman']:+.4f}" if m_pll else "   --- "
        print(f"  GDPa1 {assay:14s} | ZS-Seq={m_seq['spearman']:+.4f} | ZS-3D={m_3d['spearman']:+.4f} [{m_3d['spearman_ci95_lo']:+.3f},{m_3d['spearman_ci95_hi']:+.3f}] AUC={str(m_3d['roc_auc']):>6s} | PLL={pll_str}")

    # Jain 2017 zero-shot across 11 assays
    j17_map = [
        ("HIC", "zs_hic_seq", "zs_hic_3d", "Jain17_HIC"),
        ("SMAC", "zs_hic_seq", "zs_hic_3d", "Jain17_SMAC"),
        ("ACSINS", "zs_acsins_74_seq", "zs_acsins_74_3d", "Jain17_ACSINS"),
        ("CSI_BLI", "zs_acsins_74_seq", "zs_acsins_74_3d", "Jain17_CSI_BLI"),
        ("SGAC_SINS", "zs_hic_seq", "zs_hic_3d", None),
        ("CIC", "zs_pr_seq", "zs_pr_3d", "Jain17_CIC"),
        ("PSR", "zs_pr_seq", "zs_pr_3d", "Jain17_PSR"),
        ("BVP_ELISA", "zs_pr_seq", "zs_pr_3d", "Jain17_BVP_ELISA"),
        ("ELISA", "zs_pr_seq", "zs_pr_3d", "Jain17_ELISA"),
        ("Fab_Tm", "zs_tm_seq", "zs_tm_3d", "Jain17_Fab_Tm"),
        ("HEK_Titer", "zs_tm_seq", "zs_tm_3d", "Jain17_HEK_Titer"),
    ]
    for assay, cs, c3, rf_key in j17_map:
        y = j17[assay].to_numpy(dtype=np.float64)
        rf_cfg = CLINICAL_RED_FLAGS.get(rf_key) if rf_key else None
        ms = bootstrap_metrics(y, f_j17_seq[cs].to_numpy(dtype=np.float64), redflag_cfg=rf_cfg)
        m3 = bootstrap_metrics(y, f_j17_3d[c3].to_numpy(dtype=np.float64), redflag_cfg=rf_cfg)
        mp = bootstrap_metrics(y, emb_j17["ablang2_pll_fv"], redflag_cfg=rf_cfg) if "ablang2_pll_fv" in emb_j17 else None
        zs_results["Jain2017"][assay] = {"ThermoAb_ZS_Seq": ms, "ThermoAb_ZS_3D": m3, "AbLang2_PLL": mp}
        print(f"  Jain17 {assay:10s}   | ZS-Seq={ms['spearman']:+.4f} | ZS-3D(n={m3['n']:3d})={m3['spearman']:+.4f} [{m3['spearman_ci95_lo']:+.3f},{m3['spearman_ci95_hi']:+.3f}] AUC={str(m3['roc_auc']):>6s} | PLL={mp['spearman']:+.4f}")

    # Jain 2024 zero-shot (0% exact overlap!)
    for assay, col in [
        ("HIC", "zs_hic_seq"), ("ACSINS", "zs_acsins_74_seq"), ("PSR", "zs_pr_seq"),
        ("Heparin_RT", "zs_pr_seq"), ("CIC", "zs_pr_seq"), ("Fab_pI", "pi_fv"),
        ("FcRn", "q_fv_60"), ("tg32_clearance", "zs_pr_seq"), ("tg32_halflife", "zs_pr_seq"), ("Tm", "zs_tm_seq"),
    ]:
        y = j24[assay].to_numpy(dtype=np.float64)
        ms = bootstrap_metrics(y, f_j24_seq[col].to_numpy(dtype=np.float64))
        zs_results["Jain2024"][assay] = {"feature": col, **ms}

    # Extra FLAb zero-shot
    for label, fp, col in [
        ("kraft2019_heparin", FLAB_DIR / "kraft2019herapin_relrt.csv", "q_fv_74"),
        ("kraft2019_heparin_zspr", FLAB_DIR / "kraft2019herapin_relrt.csv", "zs_pr_seq"),
        ("jain2023_heparin", FLAB_DIR / "jain2023identifying_HEPRT3.csv", "q_fv_74"),
        ("jetha2019_hic", FLAB_DIR / "jetha2019homology_RT.csv", "zs_hic_seq"),
    ]:
        df_e = pd.read_csv(fp)
        fe = pd.read_csv(PROC_DIR / f"features_{label.replace('_zspr','')}_seq.csv")
        zs_results["Extra_FLAb"][label] = bootstrap_metrics(df_e["fitness"].to_numpy(dtype=np.float64), fe[col].to_numpy(dtype=np.float64))

    # =========================================================================
    # 2. OFFICIAL GDPa1 5-FOLD HIERARCHICAL-CLUSTER CV (ZERO LEAKAGE!)
    # =========================================================================
    print("\n" + "=" * 95)
    print("BENCHMARK 2: OFFICIAL GDPa1 5-FOLD HIERARCHICAL-CLUSTER CV (TRACK A: STRICT Fv-ONLY)")
    print("=" * 95)

    cv_preds: Dict[str, Dict[str, np.ndarray]] = {}
    cv_metrics: Dict[str, Dict[str, Dict]] = {}
    gate_diagnostics: Dict[str, Dict] = {}

    model_names_trackA = [
        "OneHot_Ridge",
        "TAP5_Ridge",
        "TAP5_RF",
        "ESM2_650M_Ridge",
        "AntiBERTa2_Ridge",
        "AbLang2_Ridge",
        "AbLang2_RF",
        "MultiLM_Ensemble",
        "ThermoAb_ZS_3D",
        "ThermoAb_Seq_Ridge",
        "ThermoAb_3D_Ridge",
        "ThermoAb_Gate_Seq",
        "ThermoAb_Gate_3D",
    ]
    model_names_trackB = [
        "Isotype_Only_Ridge",
        "ESM2_650M_FullIgG",
        "AbLang2_FullIgG",
        "MultiLM_FullIgG",
        "ThermoAb_3D_FullIgG",
        "ThermoAb_Gate_3D_FullIgG",
    ]
    for m in model_names_trackA + model_names_trackB:
        cv_preds[m] = {}
        cv_metrics[m] = {}

    for assay in CORE5:
        y = gdpa[assay].to_numpy(dtype=np.float64)
        rf_cfg = CLINICAL_RED_FLAGS.get(assay)
        zs_s, zs_3 = make_zs_combined(f_gdpa_seq, f_gdpa_3d, assay)

        # Baselines (strict nested inner CV)
        p_oh, _ = nested_cv_single_expert(X_onehot, y, folds)
        p_tap, _ = nested_cv_single_expert(X_tap5, y, folds, scaler_cls=RobustScaler)
        p_tap_rf = cv_random_forest(X_tap5, y, folds)
        p_esm, _ = nested_cv_single_expert(X_esm2, y, folds, alphas=(10, 30, 100, 300, 1000, 3000, 10000))
        p_aberta, _ = nested_cv_single_expert(X_aberta2, y, folds, alphas=(10, 30, 100, 300, 1000, 3000, 10000))
        p_ab2, _ = nested_cv_single_expert(X_ablang2_pll, y, folds, alphas=(10, 30, 100, 300, 1000, 3000, 10000))
        p_ab2_rf = cv_random_forest(np.hstack([X_ablang2_pll, X_tap5]), y, folds, use_pca=True)

        # Pure physics experts (strict nested inner CV)
        p_seq, _ = nested_cv_single_expert(X_seq, y, folds, alphas=(1, 3, 10, 30, 100, 300, 1000), scaler_cls=RobustScaler)
        p_3d, _ = nested_cv_single_expert(X_phys3d, y, folds, alphas=(1, 3, 10, 30, 100, 300, 1000), scaler_cls=RobustScaler)

        # Physics-Gated ThermoAb-Gate-Seq (100% sequence-only, NO PDBs!)
        res_gate_seq = nested_cv_physics_gated(
            X_seq, lm_experts_g, y, folds, zs_phys=zs_s if assay in ("HIC", "PR_CHO", "AC-SINS_pH7.4") else None
        )
        # Physics-Gated ThermoAb-Gate-3D (Full 1D+3D physics + Multi-LM!)
        res_gate_3d = nested_cv_physics_gated(
            X_phys3d, lm_experts_g, y, folds, zs_phys=zs_3 if assay in ("HIC", "PR_CHO", "AC-SINS_pH7.4") else None
        )

        # Track B: Full-IgG (block-regularized Constant-Domain Isotype Physics — fair apples-to-apples with esm2_tap_ridge!)
        p_iso_only, _ = nested_cv_single_expert(X_iso, y, folds, alphas=(0.1, 0.5, 2.0, 10.0, 50.0))
        res_esm_igg = nested_cv_physics_gated(X_iso, [X_esm2], y, folds, phys_alphas=(0.1, 0.5, 2.0, 10.0, 50.0))
        res_ab2_igg = nested_cv_physics_gated(X_iso, [X_ablang2_pll], y, folds, phys_alphas=(0.1, 0.5, 2.0, 10.0, 50.0))
        res_3d_igg = nested_cv_physics_gated(X_phys3d, [X_iso], y, folds, zs_phys=zs_3 if assay in ("HIC", "PR_CHO", "AC-SINS_pH7.4") else None, lm_alphas=(0.1, 0.5, 2.0, 10.0, 50.0))
        res_gate_3d_igg = nested_cv_physics_gated(
            X_phys3d,
            lm_experts_g,
            y,
            folds,
            zs_phys=zs_3 if assay in ("HIC", "PR_CHO", "AC-SINS_pH7.4") else None,
            X_const=X_iso,
        )

        store = {
            "OneHot_Ridge": p_oh,
            "TAP5_Ridge": p_tap,
            "TAP5_RF": p_tap_rf,
            "ESM2_650M_Ridge": p_esm,
            "AntiBERTa2_Ridge": p_aberta,
            "AbLang2_Ridge": p_ab2,
            "AbLang2_RF": p_ab2_rf,
            "MultiLM_Ensemble": res_gate_3d["oof_lm"],
            "ThermoAb_ZS_3D": zs_3,
            "ThermoAb_Seq_Ridge": p_seq,
            "ThermoAb_3D_Ridge": p_3d,
            "ThermoAb_Gate_Seq": res_gate_seq["oof_gated"],
            "ThermoAb_Gate_3D": res_gate_3d["oof_gated"],
            "Isotype_Only_Ridge": p_iso_only,
            "ESM2_650M_FullIgG": res_esm_igg["oof_gated"],
            "AbLang2_FullIgG": res_ab2_igg["oof_gated"],
            "MultiLM_FullIgG": res_gate_3d_igg["oof_lm_plus_const"],
            "ThermoAb_3D_FullIgG": res_3d_igg["oof_gated"],
            "ThermoAb_Gate_3D_FullIgG": res_gate_3d_igg["oof_gated"],
        }
        for m, pred in store.items():
            cv_preds[m][assay] = pred
            bm = bootstrap_metrics(y, pred, n_boot=5000, seed=42, redflag_cfg=rf_cfg)
            bm["fold_avg_spearman"] = round(fold_avg_spearman(y, pred, folds), 4)
            cv_metrics[m][assay] = bm

        gate_diagnostics[assay] = {
            "TrackA_Seq_mean_g_phys": round(res_gate_seq["mean_gate"], 3),
            "TrackA_Seq_fold_gates": [round(g, 2) for g in res_gate_seq["fold_gates"]],
            "TrackA_3D_mean_g_phys": round(res_gate_3d["mean_gate"], 3),
            "TrackA_3D_fold_gates": [round(g, 2) for g in res_gate_3d["fold_gates"]],
            "TrackA_3D_zs_weights": [round(w, 2) for w in res_gate_3d["fold_zs_weights"]],
            "TrackB_3D_FullIgG_mean_g_fv_phys": round(res_gate_3d_igg["mean_gate"], 3),
            "TrackB_3D_FullIgG_mean_g_const": round(res_gate_3d_igg["mean_const_gate"], 3),
        }

    # Print clean summary table for Track A and Track B
    def print_cv_table(models: List[str], title: str) -> None:
        print(f"\n--- {title} ---")
        hdr = f"{'Model':26s} | " + " | ".join(f"{a:13s}" for a in CORE5) + " | Mean5  | FoldAvg"
        print(hdr)
        print("-" * len(hdr))
        for m in models:
            rhos = [safe_spearman(gdpa[a].to_numpy(dtype=np.float64), cv_preds[m][a]) for a in CORE5]
            favgs = [fold_avg_spearman(gdpa[a].to_numpy(dtype=np.float64), cv_preds[m][a], folds) for a in CORE5]
            mean5 = float(np.mean(rhos))
            fmean5 = float(np.mean(favgs))
            cv_metrics[m]["Mean5_spearman"] = round(mean5, 4)
            cv_metrics[m]["Mean5_fold_avg"] = round(fmean5, 4)
            s = " | ".join(f"{r:13.4f}" for r in rhos)
            print(f"{m:26s} | {s} | {mean5:.4f} | {fmean5:.4f}")

    print_cv_table(model_names_trackA, "TRACK A: STRICT Fv-ONLY (5-FOLD HIERARCHICAL-CLUSTER CV)")
    print_cv_table(model_names_trackB, "TRACK B: FULL-IgG WITH OFFICIAL ISOTYPE PHYSICS (5-FOLD CV)")

    print("\n--- LEARNED PHYSICS GATE g_phys (STRICT NESTED INNER CV) ---")
    for a, gd in gate_diagnostics.items():
        print(f"  {a:14s}: 3D TrackA g_phys={gd['TrackA_3D_mean_g_phys']:.3f} {gd['TrackA_3D_fold_gates']} | Seq g_phys={gd['TrackA_Seq_mean_g_phys']:.3f} | FullIgG g_fv={gd['TrackB_3D_FullIgG_mean_g_fv_phys']:.3f}, g_const={gd['TrackB_3D_FullIgG_mean_g_const']:.3f}")

    # Paired bootstrap significance tests (ThermoAb-Gate-3D vs every Track A baseline)
    paired_tests: Dict[str, Dict] = {}
    print("\n--- PAIRED 5,000-BOOTSTRAP TESTS: ThermoAb_Gate_3D vs BASELINES (TRACK A) ---")
    for base in ["OneHot_Ridge", "TAP5_Ridge", "ESM2_650M_Ridge", "AntiBERTa2_Ridge", "AbLang2_Ridge", "MultiLM_Ensemble", "ThermoAb_3D_Ridge"]:
        paired_tests[base] = {}
        deltas = []
        p_strs = []
        for a in CORE5:
            y = gdpa[a].to_numpy(dtype=np.float64)
            pt = paired_bootstrap_test(y, cv_preds["ThermoAb_Gate_3D"][a], cv_preds[base][a], n_boot=5000, seed=42)
            paired_tests[base][a] = pt
            deltas.append(pt["delta_rho"])
            p_strs.append(f"{a[:6]}:{pt['delta_rho']:+.3f}(p={pt['p_value_two_sided']:.3g})")
        # Exact antibody-level paired bootstrap across Mean5 (preserving cross-assay covariance & missingness)
        rng = np.random.default_rng(42)
        n_ab = len(gdpa)
        boot_dmean = np.zeros(5000, dtype=np.float64)
        ys_arr = [gdpa[a].to_numpy(dtype=np.float64) for a in CORE5]
        pas_arr = [cv_preds["ThermoAb_Gate_3D"][a] for a in CORE5]
        pbs_arr = [cv_preds[base][a] for a in CORE5]
        for b in range(5000):
            ii = rng.integers(0, n_ab, size=n_ab)
            d5 = 0.0
            for y_a, pa, pb in zip(ys_arr, pas_arr, pbs_arr):
                yb, pab, pbb = y_a[ii], pa[ii], pb[ii]
                vm = np.isfinite(yb) & np.isfinite(pab) & np.isfinite(pbb)
                if vm.sum() >= 6:
                    d5 += safe_spearman(yb[vm], pab[vm]) - safe_spearman(yb[vm], pbb[vm])
            boot_dmean[b] = d5 / 5.0
        obs_dmean = float(np.mean(deltas))
        ci_lo, ci_hi = np.percentile(boot_dmean, [2.5, 97.5])
        p_mean = min(1.0, 2.0 * min(float(np.mean(boot_dmean <= 0)), float(np.mean(boot_dmean >= 0))))
        paired_tests[base]["Mean5"] = {
            "delta_mean5": round(obs_dmean, 4),
            "ci95_lo": round(float(ci_lo), 4),
            "ci95_hi": round(float(ci_hi), 4),
            "p_value_two_sided": float(f"{p_mean:.4g}"),
        }
        print(f"  vs {base:18s} | Mean5 delta={obs_dmean:+.4f} [{ci_lo:+.4f},{ci_hi:+.4f}] p={p_mean:.4g} | " + ", ".join(p_strs))

    # =========================================================================
    # 3. STRICT ZERO-OVERLAP CROSS-DATASET TRANSFER (<90% Fv IDENTITY!)
    # =========================================================================
    print("\n" + "=" * 95)
    print("BENCHMARK 3: STRICT ZERO-OVERLAP CROSS-DATASET EXTERNAL TRANSFER (< 90% Fv IDENTITY!)")
    print("=" * 95)
    transfer_results: Dict[str, Dict] = {}

    # Prepare aligned feature matrices for Jain 2017, Jain 2024, Jetha 2019
    X_j17_seq = f_j17_seq[SEQ_PHYS_COLS].to_numpy(dtype=np.float64)
    X_j17_phys3d = np.hstack([X_j17_seq, f_j17_3d[PHYS_3D_COLS].to_numpy(dtype=np.float64)])
    X_j17_ab2 = np.hstack([emb_j17["ablang2_full"], emb_j17["ablang2_pll_mat"]]) if "ablang2_pll_mat" in emb_j17 else emb_j17["ablang2_full"]
    lm_experts_j17 = [X_j17_ab2, emb_j17["esm2_vh_vl"], emb_j17["antiberta2_vh_vl"]]

    X_j24_seq = f_j24_seq[SEQ_PHYS_COLS].to_numpy(dtype=np.float64)
    X_j24_ab2 = np.hstack([emb_j24["ablang2_full"], emb_j24["ablang2_pll_mat"]]) if "ablang2_pll_mat" in emb_j24 else emb_j24["ablang2_full"]
    lm_experts_j24 = [X_j24_ab2, emb_j24["esm2_vh_vl"], emb_j24["antiberta2_vh_vl"]]

    X_jetha_seq = f_jetha_seq[SEQ_PHYS_COLS].to_numpy(dtype=np.float64)
    X_jetha_ab2 = np.hstack([emb_jetha["ablang2_full"], emb_jetha["ablang2_pll_mat"]]) if "ablang2_pll_mat" in emb_jetha else emb_jetha["ablang2_full"]
    lm_experts_jetha = [X_jetha_ab2, emb_jetha["esm2_vh_vl"], emb_jetha["antiberta2_vh_vl"]]

    # Create internal group folds for Jain 2017 (using GDPa1 cluster fold where matched, else 5-group deterministic)
    fold_lookup = dict(zip(zip(gdpa["vh"], gdpa["vl"]), folds))
    j17_groups = np.array([fold_lookup.get((h, l), i % 5) for i, (h, l) in enumerate(zip(j17["vh"], j17["vl"]))], dtype=int)

    # Disjoint mask on GDPa1: strictly < 0.90 global Fv identity to ANY antibody in Jain 2017!
    disjoint_g = gdpa["max_fv_id_to_jain2017"].to_numpy(dtype=np.float64) < 0.90
    print(f"Strict disjoint GDPa1 (<90% Fv id to Jain 2017): n={disjoint_g.sum()} / {len(gdpa)}")

    # Transfer A: Jain 2017 (n=137) -> GDPa1-disjoint (<90% NW Fv id)
    transfer_results["Jain2017_to_GDPa1_disjoint_lt90"] = {}
    print(f"\n--- Transfer A: Train Jain 2017 (137) -> Test GDPa1-disjoint (<90% id, n={disjoint_g.sum()}) ---")
    for j_col, g_col, zs_col_s, zs_col_3 in [
        ("HIC", "HIC", "zs_hic_seq", "zs_hic_3d"),
        ("ACSINS", "AC-SINS_pH7.4", "zs_acsins_74_seq", "zs_acsins_74_3d"),
        ("PSR", "PR_CHO", "zs_pr_seq", "zs_pr_3d"),
        ("HEK_Titer", "Titer", "zs_tm_seq", "zs_tm_3d"),
    ]:
        y_tr = j17[j_col].to_numpy(dtype=np.float64)
        y_te = gdpa.loc[disjoint_g, g_col].to_numpy(dtype=np.float64)
        # 1D-only transfer
        res_seq = fit_and_predict_cross_dataset(
            X_j17_seq, lm_experts_j17, y_tr, j17_groups,
            X_seq[disjoint_g], [m[disjoint_g] for m in lm_experts_g],
            zs_phys_tr=f_j17_seq[zs_col_s].to_numpy(dtype=np.float64) if g_col != "Titer" else None,
            zs_phys_te=f_gdpa_seq.loc[disjoint_g, zs_col_s].to_numpy(dtype=np.float64) if g_col != "Titer" else None,
        )
        # 3D transfer (with automatic 1D fallback for missing PDBs)
        zs_j17_s, zs_j17_3 = make_zs_combined(f_j17_seq, f_j17_3d, g_col)
        zs_g_s, zs_g_3 = make_zs_combined(f_gdpa_seq, f_gdpa_3d, g_col)
        res_3d = fit_and_predict_cross_dataset(
            X_j17_phys3d, lm_experts_j17, y_tr, j17_groups,
            X_phys3d[disjoint_g], [m[disjoint_g] for m in lm_experts_g],
            zs_phys_tr=zs_j17_3 if g_col != "Titer" else None,
            zs_phys_te=zs_g_3[disjoint_g] if g_col != "Titer" else None,
        )
        # Individual ESM2 and AbLang2 transfer baselines
        res_esm = fit_and_predict_cross_dataset(X_j17_seq, [emb_j17["esm2_vh_vl"]], y_tr, j17_groups, X_seq[disjoint_g], [X_esm2[disjoint_g]])
        res_ab2 = fit_and_predict_cross_dataset(X_j17_seq, [X_j17_ab2], y_tr, j17_groups, X_seq[disjoint_g], [X_ablang2_pll[disjoint_g]])

        entry = {
            "ESM2_650M": bootstrap_metrics(y_te, res_esm["pred_lm"]),
            "AbLang2": bootstrap_metrics(y_te, res_ab2["pred_lm"]),
            "MultiLM": bootstrap_metrics(y_te, res_3d["pred_lm"]),
            "ThermoAb_ZS_3D": bootstrap_metrics(y_te, zs_g_3[disjoint_g]),
            "ThermoAb_3D": bootstrap_metrics(y_te, res_3d["pred_phys"]),
            "ThermoAb_Gate_Seq": bootstrap_metrics(y_te, res_seq["pred_gated"]),
            "ThermoAb_Gate_3D": bootstrap_metrics(y_te, res_3d["pred_gated"]),
            "gate_3d": round(res_3d["gate"], 3),
        }
        transfer_results["Jain2017_to_GDPa1_disjoint_lt90"][f"{j_col}_to_{g_col}"] = entry
        print(
            f"  {j_col:9s}->{g_col:13s} (n={entry['ThermoAb_Gate_3D']['n']:3d}) | "
            f"ESM2={entry['ESM2_650M']['spearman']:+.4f} | AbLang2={entry['AbLang2']['spearman']:+.4f} | "
            f"MultiLM={entry['MultiLM']['spearman']:+.4f} | ZS-3D={entry['ThermoAb_ZS_3D']['spearman']:+.4f} | "
            f"Gate-Seq={entry['ThermoAb_Gate_Seq']['spearman']:+.4f} | Gate-3D={entry['ThermoAb_Gate_3D']['spearman']:+.4f} (g={entry['gate_3d']:.2f})"
        )

    # Transfer B: GDPa1-disjoint (<90% NW Fv id) -> Jain 2017 (ALL n=137!)
    transfer_results["GDPa1_disjoint_lt90_to_Jain2017"] = {}
    print(f"\n--- Transfer B: Train GDPa1-disjoint (<90% id, n={disjoint_g.sum()}) -> Test ALL Jain 2017 (n=137) ---")
    for g_col, j_col in [
        ("HIC", "HIC"),
        ("HIC", "SMAC"),
        ("AC-SINS_pH7.4", "ACSINS"),
        ("AC-SINS_pH7.4", "CSI_BLI"),
        ("PR_CHO", "PSR"),
        ("PR_CHO", "CIC"),
        ("PR_CHO", "BVP_ELISA"),
        ("PR_CHO", "ELISA"),
        ("Titer", "HEK_Titer"),
    ]:
        y_tr = gdpa.loc[disjoint_g, g_col].to_numpy(dtype=np.float64)
        y_te = j17[j_col].to_numpy(dtype=np.float64)
        zs_g_s, zs_g_3 = make_zs_combined(f_gdpa_seq, f_gdpa_3d, g_col)
        zs_j_s, zs_j_3 = make_zs_combined(f_j17_seq, f_j17_3d, g_col)

        res_seq = fit_and_predict_cross_dataset(
            X_seq[disjoint_g], [m[disjoint_g] for m in lm_experts_g], y_tr, folds[disjoint_g],
            X_j17_seq, lm_experts_j17,
            zs_phys_tr=zs_g_s[disjoint_g] if g_col != "Titer" else None,
            zs_phys_te=zs_j_s if g_col != "Titer" else None,
        )
        res_3d = fit_and_predict_cross_dataset(
            X_phys3d[disjoint_g], [m[disjoint_g] for m in lm_experts_g], y_tr, folds[disjoint_g],
            X_j17_phys3d, lm_experts_j17,
            zs_phys_tr=zs_g_3[disjoint_g] if g_col != "Titer" else None,
            zs_phys_te=zs_j_3 if g_col != "Titer" else None,
        )
        res_esm = fit_and_predict_cross_dataset(X_seq[disjoint_g], [X_esm2[disjoint_g]], y_tr, folds[disjoint_g], X_j17_seq, [emb_j17["esm2_vh_vl"]])
        res_ab2 = fit_and_predict_cross_dataset(X_seq[disjoint_g], [X_ablang2_pll[disjoint_g]], y_tr, folds[disjoint_g], X_j17_seq, [X_j17_ab2])

        entry = {
            "ESM2_650M": bootstrap_metrics(y_te, res_esm["pred_lm"]),
            "AbLang2": bootstrap_metrics(y_te, res_ab2["pred_lm"]),
            "MultiLM": bootstrap_metrics(y_te, res_3d["pred_lm"]),
            "ThermoAb_ZS_3D": bootstrap_metrics(y_te, zs_j_3),
            "ThermoAb_3D": bootstrap_metrics(y_te, res_3d["pred_phys"]),
            "ThermoAb_Gate_Seq": bootstrap_metrics(y_te, res_seq["pred_gated"]),
            "ThermoAb_Gate_3D": bootstrap_metrics(y_te, res_3d["pred_gated"]),
            "gate_3d": round(res_3d["gate"], 3),
        }
        transfer_results["GDPa1_disjoint_lt90_to_Jain2017"][f"{g_col}_to_{j_col}"] = entry
        print(
            f"  {g_col:13s}->{j_col:9s} (n={entry['ThermoAb_Gate_3D']['n']:3d}) | "
            f"ESM2={entry['ESM2_650M']['spearman']:+.4f} | AbLang2={entry['AbLang2']['spearman']:+.4f} | "
            f"MultiLM={entry['MultiLM']['spearman']:+.4f} | ZS-3D={entry['ThermoAb_ZS_3D']['spearman']:+.4f} | "
            f"Gate-Seq={entry['ThermoAb_Gate_Seq']['spearman']:+.4f} | Gate-3D={entry['ThermoAb_Gate_3D']['spearman']:+.4f} (g={entry['gate_3d']:.2f})"
        )

    # Transfer C: GDPa1 (246) -> Jain 2024 (all n=43 [0% exact, <95% id] AND strict <90% NW id subset) & Jetha 2019 (n=97)
    transfer_results["GDPa1_to_Jain2024_seq_only"] = {}
    transfer_results["GDPa1_to_Jain2024_strict_lt90_seq_only"] = {}
    j24_lt90 = j24["max_fv_id_to_gdpa1"].to_numpy(dtype=np.float64) < 0.90
    print(f"\n--- Transfer C: Train GDPa1 (246) -> Test Jain 2024 (n={len(j24)} [0% exact] / n={j24_lt90.sum()} [<90% id], Seq-Only) & Jetha 2019 (n=97) ---")
    for g_col, j24_col, zs_col in [
        ("HIC", "HIC", "zs_hic_seq"),
        ("AC-SINS_pH7.4", "ACSINS", "zs_acsins_74_seq"),
        ("PR_CHO", "PSR", "zs_pr_seq"),
        ("PR_CHO", "Heparin_RT", "zs_pr_seq"),
        ("PR_CHO", "CIC", "zs_pr_seq"),
        ("PR_CHO", "tg32_clearance", "zs_pr_seq"),
    ]:
        y_tr = gdpa[g_col].to_numpy(dtype=np.float64)
        y_te = j24[j24_col].to_numpy(dtype=np.float64)
        res_seq = fit_and_predict_cross_dataset(
            X_seq, lm_experts_g, y_tr, folds, X_j24_seq, lm_experts_j24,
            zs_phys_tr=f_gdpa_seq[zs_col].to_numpy(dtype=np.float64),
            zs_phys_te=f_j24_seq[zs_col].to_numpy(dtype=np.float64),
        )
        res_esm = fit_and_predict_cross_dataset(X_seq, [X_esm2], y_tr, folds, X_j24_seq, [emb_j24["esm2_vh_vl"]])
        res_ab2 = fit_and_predict_cross_dataset(X_seq, [X_ablang2_pll], y_tr, folds, X_j24_seq, [X_j24_ab2])
        zs_arr = f_j24_seq[zs_col].to_numpy(dtype=np.float64)

        entry = {
            "ESM2_650M": bootstrap_metrics(y_te, res_esm["pred_lm"]),
            "AbLang2": bootstrap_metrics(y_te, res_ab2["pred_lm"]),
            "MultiLM": bootstrap_metrics(y_te, res_seq["pred_lm"]),
            "ThermoAb_ZS_Seq": bootstrap_metrics(y_te, zs_arr),
            "ThermoAb_Seq": bootstrap_metrics(y_te, res_seq["pred_phys"]),
            "ThermoAb_Gate_Seq": bootstrap_metrics(y_te, res_seq["pred_gated"]),
            "gate_seq": round(res_seq["gate"], 3),
        }
        transfer_results["GDPa1_to_Jain2024_seq_only"][f"{g_col}_to_{j24_col}"] = entry

        # Strict < 90% Needleman-Wunsch Fv identity subset
        entry_lt90 = {
            "ESM2_650M": bootstrap_metrics(y_te[j24_lt90], res_esm["pred_lm"][j24_lt90]),
            "AbLang2": bootstrap_metrics(y_te[j24_lt90], res_ab2["pred_lm"][j24_lt90]),
            "MultiLM": bootstrap_metrics(y_te[j24_lt90], res_seq["pred_lm"][j24_lt90]),
            "ThermoAb_ZS_Seq": bootstrap_metrics(y_te[j24_lt90], zs_arr[j24_lt90]),
            "ThermoAb_Seq": bootstrap_metrics(y_te[j24_lt90], res_seq["pred_phys"][j24_lt90]),
            "ThermoAb_Gate_Seq": bootstrap_metrics(y_te[j24_lt90], res_seq["pred_gated"][j24_lt90]),
            "gate_seq": round(res_seq["gate"], 3),
        }
        transfer_results["GDPa1_to_Jain2024_strict_lt90_seq_only"][f"{g_col}_to_{j24_col}"] = entry_lt90
        print(
            f"  Jain24(n=43) {g_col:13s}->{j24_col:14s} | ESM2={entry['ESM2_650M']['spearman']:+.4f} | AbLang2={entry['AbLang2']['spearman']:+.4f} | "
            f"MultiLM={entry['MultiLM']['spearman']:+.4f} | ZS={entry['ThermoAb_ZS_Seq']['spearman']:+.4f} | "
            f"Seq={entry['ThermoAb_Seq']['spearman']:+.4f} | GateSeq={entry['ThermoAb_Gate_Seq']['spearman']:+.4f}"
        )
        print(
            f"  Jain24(<90%) {g_col:13s}->{j24_col:14s} | ESM2={entry_lt90['ESM2_650M']['spearman']:+.4f} | AbLang2={entry_lt90['AbLang2']['spearman']:+.4f} | "
            f"MultiLM={entry_lt90['MultiLM']['spearman']:+.4f} | ZS={entry_lt90['ThermoAb_ZS_Seq']['spearman']:+.4f} | "
            f"Seq={entry_lt90['ThermoAb_Seq']['spearman']:+.4f} | GateSeq={entry_lt90['ThermoAb_Gate_Seq']['spearman']:+.4f}"
        )

    # Jetha 2019 HIC (n=97, 0% overlap, all <90% id!)
    y_tr_hic = gdpa["HIC"].to_numpy(dtype=np.float64)
    y_te_jetha = jetha["fitness"].to_numpy(dtype=np.float64)
    res_jetha = fit_and_predict_cross_dataset(
        X_seq, lm_experts_g, y_tr_hic, folds, X_jetha_seq, lm_experts_jetha,
        zs_phys_tr=f_gdpa_seq["zs_hic_seq"].to_numpy(dtype=np.float64),
        zs_phys_te=f_jetha_seq["zs_hic_seq"].to_numpy(dtype=np.float64),
    )
    res_jetha_esm = fit_and_predict_cross_dataset(X_seq, [X_esm2], y_tr_hic, folds, X_jetha_seq, [emb_jetha["esm2_vh_vl"]])
    res_jetha_ab2 = fit_and_predict_cross_dataset(X_seq, [X_ablang2_pll], y_tr_hic, folds, X_jetha_seq, [X_jetha_ab2])
    jetha_entry = {
        "ESM2_650M": bootstrap_metrics(y_te_jetha, res_jetha_esm["pred_lm"]),
        "AbLang2": bootstrap_metrics(y_te_jetha, res_jetha_ab2["pred_lm"]),
        "MultiLM": bootstrap_metrics(y_te_jetha, res_jetha["pred_lm"]),
        "ThermoAb_ZS_Seq": bootstrap_metrics(y_te_jetha, f_jetha_seq["zs_hic_seq"].to_numpy(dtype=np.float64)),
        "ThermoAb_Seq": bootstrap_metrics(y_te_jetha, res_jetha["pred_phys"]),
        "ThermoAb_Gate_Seq": bootstrap_metrics(y_te_jetha, res_jetha["pred_gated"]),
    }
    transfer_results["GDPa1_to_Jetha2019_HIC"] = jetha_entry
    print(
        f"  Jetha19 HIC->HIC (n=97, <90% id) | ESM2={jetha_entry['ESM2_650M']['spearman']:+.4f} | "
        f"AbLang2={jetha_entry['AbLang2']['spearman']:+.4f} | MultiLM={jetha_entry['MultiLM']['spearman']:+.4f} | "
        f"ZS-Seq={jetha_entry['ThermoAb_ZS_Seq']['spearman']:+.4f} | Gate-Seq={jetha_entry['ThermoAb_Gate_Seq']['spearman']:+.4f}"
    )

    # =========================================================================
    # 3B. PAIRED BOOTSTRAP TESTS FOR TRACK B (FULL-IgG), JAIN 2017 CV, & ABLATIONS
    # =========================================================================
    paired_tests_trackB: Dict[str, Dict] = {}
    print("\n--- PAIRED 5,000-BOOTSTRAP TESTS: ThermoAb_Gate_3D_FullIgG vs TRACK B BASELINES ---")
    for base in ["ESM2_650M_FullIgG", "AbLang2_FullIgG", "MultiLM_FullIgG", "ThermoAb_3D_FullIgG"]:
        paired_tests_trackB[base] = {}
        deltas = []
        p_strs = []
        for a in CORE5:
            y = gdpa[a].to_numpy(dtype=np.float64)
            pt = paired_bootstrap_test(y, cv_preds["ThermoAb_Gate_3D_FullIgG"][a], cv_preds[base][a], n_boot=5000, seed=42)
            paired_tests_trackB[base][a] = pt
            deltas.append(pt["delta_rho"])
            p_strs.append(f"{a[:6]}:{pt['delta_rho']:+.3f}(p={pt['p_value_two_sided']:.3g})")
        rng = np.random.default_rng(42)
        n_ab = len(gdpa)
        boot_dmean = np.zeros(5000, dtype=np.float64)
        ys_arr = [gdpa[a].to_numpy(dtype=np.float64) for a in CORE5]
        pas_arr = [cv_preds["ThermoAb_Gate_3D_FullIgG"][a] for a in CORE5]
        pbs_arr = [cv_preds[base][a] for a in CORE5]
        for b in range(5000):
            ii = rng.integers(0, n_ab, size=n_ab)
            d5 = 0.0
            for y_a, pa, pb in zip(ys_arr, pas_arr, pbs_arr):
                yb, pab, pbb = y_a[ii], pa[ii], pb[ii]
                vm = np.isfinite(yb) & np.isfinite(pab) & np.isfinite(pbb)
                if vm.sum() >= 6:
                    d5 += safe_spearman(yb[vm], pab[vm]) - safe_spearman(yb[vm], pbb[vm])
            boot_dmean[b] = d5 / 5.0
        obs_dmean = float(np.mean(deltas))
        ci_lo, ci_hi = np.percentile(boot_dmean, [2.5, 97.5])
        p_mean = min(1.0, 2.0 * min(float(np.mean(boot_dmean <= 0)), float(np.mean(boot_dmean >= 0))))
        paired_tests_trackB[base]["Mean5"] = {
            "delta_mean5": round(obs_dmean, 4),
            "ci95_lo": round(float(ci_lo), 4),
            "ci95_hi": round(float(ci_hi), 4),
            "p_value_two_sided": float(f"{p_mean:.4g}"),
        }
        print(f"  vs {base:20s} | Mean5 delta={obs_dmean:+.4f} [{ci_lo:+.4f},{ci_hi:+.4f}] p={p_mean:.4g} | " + ", ".join(p_strs))

    # =========================================================================
    # 3C. JAIN 2017 UNIFORM-IgG1 9-ASSAY 5-FOLD CLUSTER CV BENCHMARK (n=137)
    # =========================================================================
    print("\n" + "=" * 95)
    print("BENCHMARK 4: JAIN 2017 UNIFORM-IgG1 9-ASSAY 5-FOLD CLUSTER CV (n=137)")
    print("=" * 95)
    jain17_cv_results: Dict[str, Dict] = {}
    j17_cv_assays = [
        ("HIC", "HIC", "Jain17_HIC"),
        ("SMAC", "SMAC", "Jain17_SMAC"),
        ("ACSINS", "AC-SINS_pH7.4", "Jain17_ACSINS"),
        ("CSI_BLI", "AC-SINS_pH7.4", "Jain17_CSI_BLI"),
        ("PSR", "PR_CHO", "Jain17_PSR"),
        ("CIC", "PR_CHO", "Jain17_CIC"),
        ("BVP_ELISA", "PR_CHO", "Jain17_BVP_ELISA"),
        ("Fab_Tm", "Tm2", "Jain17_Fab_Tm"),
        ("HEK_Titer", "Titer", "Jain17_HEK_Titer"),
    ]
    for j_col, zs_key, rf_key in j17_cv_assays:
        y = j17[j_col].to_numpy(dtype=np.float64)
        rf_cfg = CLINICAL_RED_FLAGS.get(rf_key)
        zs_s, zs_3 = make_zs_combined(f_j17_seq, f_j17_3d, zs_key)
        p_esm_j, _ = nested_cv_single_expert(emb_j17["esm2_vh_vl"], y, j17_groups, alphas=(10, 30, 100, 300, 1000, 3000, 10000))
        p_ab2_j, _ = nested_cv_single_expert(X_j17_ab2, y, j17_groups, alphas=(10, 30, 100, 300, 1000, 3000, 10000))
        p_3d_j, _ = nested_cv_single_expert(X_j17_phys3d, y, j17_groups, alphas=(1, 3, 10, 30, 100, 300, 1000), scaler_cls=RobustScaler)
        res_g_seq = nested_cv_physics_gated(X_j17_seq, lm_experts_j17, y, j17_groups, zs_phys=zs_s if j_col not in ("Fab_Tm", "HEK_Titer") else None)
        res_g_3d = nested_cv_physics_gated(X_j17_phys3d, lm_experts_j17, y, j17_groups, zs_phys=zs_3 if j_col not in ("Fab_Tm", "HEK_Titer") else None)
        row_j = {
            "ESM2_650M": bootstrap_metrics(y, p_esm_j, n_boot=5000, seed=42, redflag_cfg=rf_cfg),
            "AbLang2": bootstrap_metrics(y, p_ab2_j, n_boot=5000, seed=42, redflag_cfg=rf_cfg),
            "MultiLM": bootstrap_metrics(y, res_g_3d["oof_lm"], n_boot=5000, seed=42, redflag_cfg=rf_cfg),
            "ThermoAb_ZS_3D": bootstrap_metrics(y, zs_3, n_boot=5000, seed=42, redflag_cfg=rf_cfg),
            "ThermoAb_3D_Ridge": bootstrap_metrics(y, p_3d_j, n_boot=5000, seed=42, redflag_cfg=rf_cfg),
            "ThermoAb_Gate_Seq": bootstrap_metrics(y, res_g_seq["oof_gated"], n_boot=5000, seed=42, redflag_cfg=rf_cfg),
            "ThermoAb_Gate_3D": bootstrap_metrics(y, res_g_3d["oof_gated"], n_boot=5000, seed=42, redflag_cfg=rf_cfg),
            "mean_g_phys": round(res_g_3d["mean_gate"], 3),
        }
        jain17_cv_results[j_col] = row_j
        print(
            f"  Jain17 {j_col:10s} | ESM2={row_j['ESM2_650M']['spearman']:+.4f} | AbLang2={row_j['AbLang2']['spearman']:+.4f} | "
            f"MultiLM={row_j['MultiLM']['spearman']:+.4f} | ZS-3D={row_j['ThermoAb_ZS_3D']['spearman']:+.4f} | "
            f"Gate-Seq={row_j['ThermoAb_Gate_Seq']['spearman']:+.4f} | Gate-3D={row_j['ThermoAb_Gate_3D']['spearman']:+.4f} "
            f"(AUC={str(row_j['ThermoAb_Gate_3D']['roc_auc']):>6s}, g={row_j['mean_g_phys']:.2f})"
        )

    # =========================================================================
    # 3D. MECHANISTIC 3D BIOPHYSICAL ABLATION ON GDPa1 (PURE PHYSICS EXPERT)
    # =========================================================================
    print("\n" + "=" * 95)
    print("BENCHMARK 5: MECHANISTIC BIOPHYSICAL ABLATIONS ON GDPa1 5-FOLD CV")
    print("=" * 95)
    ablation_results: Dict[str, Dict[str, float]] = {}
    all_phys_names = SEQ_PHYS_COLS + PHYS_3D_COLS
    ablation_drops = {
        "Full_ThermoAb_3D": lambda c: False,
        "No_3D_Geometry (1D_Seq_Only)": lambda c: c in PHYS_3D_COLS,
        "No_3D_Axial_Dipole_and_ESP3D": lambda c: any(k in c for k in ("dipole3d", "quadrupole3d", "esp3d", "scm3d", "patch3d_pos", "patch3d_neg", "q_exp_", "zs_acsins", "zs_pr_3d")),
        "No_3D_Hydro_ASP_and_SAP3D": lambda c: any(k in c for k in ("asp_em86", "sap3d_", "dg_surf_", "patch3d_hydro", "sasa_arom", "sasa_c_", "sasa_apolar", "sasa_hydro", "zs_hic_3d")),
        "No_CALVADOS2_Stickiness": lambda c: "calv" in c,
    }
    for abl_name, drop_fn in ablation_drops.items():
        keep_idx = [i for i, c in enumerate(all_phys_names) if not drop_fn(c)]
        X_sub = X_phys3d[:, keep_idx]
        ablation_results[abl_name] = {}
        row_s = []
        for a in ["HIC", "PR_CHO", "AC-SINS_pH7.4"]:
            y = gdpa[a].to_numpy(dtype=np.float64)
            p_sub, _ = nested_cv_single_expert(X_sub, y, folds, alphas=(1, 3, 10, 30, 100, 300, 1000), scaler_cls=RobustScaler)
            r_sub = round(safe_spearman(y, p_sub), 4)
            ablation_results[abl_name][a] = r_sub
            row_s.append(f"{a}={r_sub:+.4f}")
        ablation_results[abl_name]["Mean3_Colloidal"] = round(float(np.mean([ablation_results[abl_name][a] for a in ("HIC", "PR_CHO", "AC-SINS_pH7.4")])), 4)
        print(f"  {abl_name:32s} (p={len(keep_idx):3d}) | " + " | ".join(row_s) + f" | Mean3={ablation_results[abl_name]['Mean3_Colloidal']:.4f}")

    # =========================================================================
    # 4. SAVE COMPLETE RESULTS & OUT-OF-FOLD PREDICTIONS FOR INDEPENDENT VERIFICATION
    # =========================================================================
    oof_df = pd.DataFrame({"antibody_name": gdpa["antibody_name"], "fold": folds})
    for a in CORE5:
        oof_df[f"true_{a}"] = gdpa[a]
        for m in ["ESM2_650M_Ridge", "AbLang2_Ridge", "AntiBERTa2_Ridge", "MultiLM_Ensemble", "ThermoAb_ZS_3D", "ThermoAb_3D_Ridge", "ThermoAb_Gate_Seq", "ThermoAb_Gate_3D", "Isotype_Only_Ridge", "MultiLM_FullIgG", "ThermoAb_3D_FullIgG", "ThermoAb_Gate_3D_FullIgG"]:
            oof_df[f"{m}__{a}"] = cv_preds[m][a]
    oof_df.to_csv(RES_DIR / "gdpa1_cv_oof_predictions.csv", index=False)

    summary = {
        "official_abdev_baselines": load_official_abdev_baselines(),
        "zero_shot": zs_results,
        "gdpa1_5fold_cv": cv_metrics,
        "gate_diagnostics": gate_diagnostics,
        "paired_bootstrap_vs_baselines_trackA": paired_tests,
        "paired_bootstrap_vs_baselines_trackB": paired_tests_trackB,
        "jain2017_9assay_5fold_cv": jain17_cv_results,
        "mechanistic_ablations_gdpa1": ablation_results,
        "cross_dataset_zero_overlap_transfer": transfer_results,
    }
    with open(RES_DIR / "benchmark_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nSaved complete benchmark artifacts to {RES_DIR / 'benchmark_summary.json'} and gdpa1_cv_oof_predictions.csv")


if __name__ == "__main__":
    main()
