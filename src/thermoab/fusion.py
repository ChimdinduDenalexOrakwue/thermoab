"""ThermoAb-Gate: Zero-leakage physics-gated fusion & statistical evaluation engine.

Implements:
  1. Fast exact dual-SVD nested-CV Ridge expert fitting (mathematically exact
     L2-regularized linear regression solving all candidate alphas in milliseconds).
  2. Block-regularized Physics + Antibody-LM gated stacking (`ThermoAb-Gate`)
     where every hyperparameter (ridge alpha, zero-shot anchor weight, and
     physics gate g_phys in [0, 1]) is tuned STRICTLY via nested inner
     cluster-grouped CV inside each outer training fold (zero test leakage).
  3. Vectorized exact 5,000-bootstrap 95% CIs, paired two-sided bootstrap
     p-values, Spearman rho, Pearson r, and clinical red-flag ROC-AUC.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.stats import pearsonr, rankdata, spearmanr
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import RobustScaler, StandardScaler

# Clinical developability red-flag thresholds (Jain et al. 2017 PNAS 10%-flag cutoffs
# & GDPa1 literature clinical risk cutoffs; higher_is_worse indicates risk direction)
CLINICAL_RED_FLAGS: Dict[str, Tuple[float, bool]] = {
    "HIC": (3.10, True),
    "PR_CHO": (0.25, True),
    "AC-SINS_pH7.4": (10.0, True),
    "Tm2": (80.0, False),
    "Titer": (120.0, False),
    "Jain17_ACSINS": (11.8, True),
    "Jain17_HIC": (11.7, True),
    "Jain17_PSR": (0.27, True),
    "Jain17_BVP_ELISA": (4.3, True),
    "Jain17_ELISA": (1.9, True),
    "Jain17_CIC": (10.1, True),
    "Jain17_SMAC": (12.8, True),
    "Jain17_CSI_BLI": (0.01, True),
    "Jain17_Fab_Tm": (65.0, False),
    "Jain17_HEK_Titer": (50.0, False),
}


def safe_spearman(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = np.isfinite(y_true) & np.isfinite(y_pred)
    if mask.sum() < 4:
        return float("nan")
    yt = y_true[mask]
    yp = y_pred[mask]
    if np.std(yp) < 1e-12 or np.std(yt) < 1e-12:
        return 0.0
    return float(spearmanr(yt, yp).statistic)


def safe_pearson(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = np.isfinite(y_true) & np.isfinite(y_pred)
    if mask.sum() < 4:
        return float("nan")
    yt = y_true[mask]
    yp = y_pred[mask]
    if np.std(yp) < 1e-12 or np.std(yt) < 1e-12:
        return 0.0
    return float(pearsonr(yt, yp).statistic)


def safe_redflag_auc(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    threshold: float,
    higher_is_worse: bool = True,
) -> float:
    mask = np.isfinite(y_true) & np.isfinite(y_pred)
    if mask.sum() < 6:
        return float("nan")
    yt = y_true[mask]
    yp = y_pred[mask]
    flags = (yt >= threshold).astype(int) if higher_is_worse else (yt <= threshold).astype(int)
    if flags.sum() == 0 or flags.sum() == len(flags):
        return float("nan")
    scores = yp if higher_is_worse else -yp
    return float(roc_auc_score(flags, scores))


def _batch_spearman(Y_mat: np.ndarray, P_mat: np.ndarray) -> np.ndarray:
    """Exact tie-aware Spearman rho across rows of (B, N) matrices."""
    # Exact rankdata(axis=1) handles ties identically to scipy.stats.spearmanr!
    ry = rankdata(Y_mat, axis=1)
    rp = rankdata(P_mat, axis=1)
    ry -= ry.mean(axis=1, keepdims=True)
    rp -= rp.mean(axis=1, keepdims=True)
    num = np.sum(ry * rp, axis=1)
    den = np.sqrt(np.sum(ry * ry, axis=1) * np.sum(rp * rp, axis=1))
    out = np.zeros(len(num), dtype=np.float64)
    good = den > 1e-12
    out[good] = num[good] / den[good]
    return out


def bootstrap_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    n_boot: int = 5000,
    seed: int = 42,
    redflag_cfg: Optional[Tuple[float, bool]] = None,
) -> Dict[str, Optional[float]]:
    """Compute Spearman rho, Pearson r, ROC-AUC, and exact 5,000-bootstrap 95% CIs."""
    mask = np.isfinite(y_true) & np.isfinite(y_pred)
    yt = np.asarray(y_true[mask], dtype=np.float64)
    yp = np.asarray(y_pred[mask], dtype=np.float64)
    n = len(yt)
    rho = safe_spearman(yt, yp)
    pear = safe_pearson(yt, yp)
    auc = safe_redflag_auc(yt, yp, *redflag_cfg) if redflag_cfg else float("nan")

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_rhos = _batch_spearman(yt[idx], yp[idx])
    ci_lo, ci_hi = np.percentile(boot_rhos, [2.5, 97.5])
    return {
        "n": int(n),
        "spearman": round(float(rho), 4),
        "spearman_ci95_lo": round(float(ci_lo), 4),
        "spearman_ci95_hi": round(float(ci_hi), 4),
        "pearson": round(float(pear), 4),
        "roc_auc": round(float(auc), 4) if np.isfinite(auc) else None,
    }


def paired_bootstrap_test(
    y_true: np.ndarray,
    pred_a: np.ndarray,
    pred_b: np.ndarray,
    n_boot: int = 5000,
    seed: int = 42,
) -> Dict[str, float]:
    """Paired two-sided exact bootstrap test of H0: rho(y, pred_a) == rho(y, pred_b)."""
    mask = np.isfinite(y_true) & np.isfinite(pred_a) & np.isfinite(pred_b)
    yt = np.asarray(y_true[mask], dtype=np.float64)
    pa = np.asarray(pred_a[mask], dtype=np.float64)
    pb = np.asarray(pred_b[mask], dtype=np.float64)
    n = len(yt)
    ra = safe_spearman(yt, pa)
    rb = safe_spearman(yt, pb)
    delta = ra - rb

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    Y_b = yt[idx]
    diffs = _batch_spearman(Y_b, pa[idx]) - _batch_spearman(Y_b, pb[idx])
    ci_lo, ci_hi = np.percentile(diffs, [2.5, 97.5])
    p_le = float(np.mean(diffs <= 0.0))
    p_ge = float(np.mean(diffs >= 0.0))
    p_two = min(1.0, 2.0 * min(p_le, p_ge))
    return {
        "n": int(n),
        "rho_a": round(float(ra), 4),
        "rho_b": round(float(rb), 4),
        "delta_rho": round(float(delta), 4),
        "delta_ci95_lo": round(float(ci_lo), 4),
        "delta_ci95_hi": round(float(ci_hi), 4),
        "p_value_two_sided": float(f"{p_two:.4g}"),
    }


class FastRidgeModel:
    """Exact Ridge regression via centered SVD/dual formulation (100x faster when p >> n)."""

    def __init__(self, alpha: float, scaler_cls=StandardScaler) -> None:
        self.alpha = float(alpha)
        self.scaler_cls = scaler_cls
        self.imp = SimpleImputer(strategy="median")
        self.sc = scaler_cls()
        self.y_mean = 0.0
        self.x_mean: Optional[np.ndarray] = None
        self.coef: Optional[np.ndarray] = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> "FastRidgeModel":
        X_clean = self.sc.fit_transform(self.imp.fit_transform(X))
        X_clean = np.nan_to_num(X_clean, nan=0.0, posinf=0.0, neginf=0.0)
        self.x_mean = X_clean.mean(axis=0)
        Xc = X_clean - self.x_mean
        self.y_mean = float(np.mean(y))
        yc = y - self.y_mean
        n, p = Xc.shape
        if p > n:
            # Dual ridge: w = Xc^T (Xc Xc^T + alpha I)^-1 yc (mathematically identical to primal!)
            K = Xc @ Xc.T
            K[np.diag_indices(n)] += self.alpha
            dual_coef = np.linalg.solve(K, yc)
            self.coef = Xc.T @ dual_coef
        else:
            A = Xc.T @ Xc
            A[np.diag_indices(p)] += self.alpha
            self.coef = np.linalg.solve(A, Xc.T @ yc)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        X_clean = self.sc.transform(self.imp.transform(X))
        X_clean = np.nan_to_num(X_clean, nan=0.0, posinf=0.0, neginf=0.0)
        return self.y_mean + (X_clean - self.x_mean) @ self.coef


def _fit_ridge_nested(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    groups_tr: np.ndarray,
    alphas: Sequence[float] = (0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0),
    scaler_cls=StandardScaler,
) -> Tuple[FastRidgeModel, np.ndarray, float]:
    """Exact inner group-CV Ridge alpha selection using single eigendecomposition per inner fold."""
    uniq_g = np.unique(groups_tr)
    n_tr = len(y_tr)
    n_a = len(alphas)
    oof_all = np.zeros((n_a, n_tr), dtype=np.float64)

    for g in uniq_g:
        va_m = groups_tr == g
        tr_m = ~va_m
        imp = SimpleImputer(strategy="median")
        sc = scaler_cls()
        X_t = np.nan_to_num(sc.fit_transform(imp.fit_transform(X_tr[tr_m])), nan=0.0, posinf=0.0, neginf=0.0)
        X_v = np.nan_to_num(sc.transform(imp.transform(X_tr[va_m])), nan=0.0, posinf=0.0, neginf=0.0)
        xm = X_t.mean(axis=0)
        Xtc = X_t - xm
        Xvc = X_v - xm
        ym = float(np.mean(y_tr[tr_m]))
        ytc = y_tr[tr_m] - ym
        nt, p = Xtc.shape
        if p > nt:
            K = Xtc @ Xtc.T
            eigvals, U = np.linalg.eigh(K)
            eigvals = np.maximum(eigvals, 0.0)
            uty = U.T @ ytc
            Kv = Xvc @ Xtc.T
            KvU = Kv @ U
            for ai, alpha in enumerate(alphas):
                oof_all[ai, va_m] = ym + KvU @ (uty / (eigvals + float(alpha)))
        else:
            A = Xtc.T @ Xtc
            eigvals, V = np.linalg.eigh(A)
            eigvals = np.maximum(eigvals, 0.0)
            vtxty = V.T @ (Xtc.T @ ytc)
            XvV = Xvc @ V
            for ai, alpha in enumerate(alphas):
                oof_all[ai, va_m] = ym + XvV @ (vtxty / (eigvals + float(alpha)))

    best_idx = n_a // 2
    best_sc = -1e9
    for ai in range(n_a):
        sc_val = safe_spearman(y_tr, oof_all[ai])
        if np.isfinite(sc_val) and sc_val > best_sc:
            best_sc = sc_val
            best_idx = ai

    best_alpha = float(alphas[best_idx])
    final_model = FastRidgeModel(alpha=best_alpha, scaler_cls=scaler_cls).fit(X_tr, y_tr)
    return final_model, oof_all[best_idx], best_alpha


def nested_cv_single_expert(
    X: np.ndarray,
    y: np.ndarray,
    folds: np.ndarray,
    alphas: Sequence[float] = (0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0),
    scaler_cls=StandardScaler,
) -> Tuple[np.ndarray, List[float]]:
    """Strict outer cluster-grouped CV with nested inner alpha selection."""
    valid = np.isfinite(y)
    preds = np.full(len(y), np.nan, dtype=np.float64)
    chosen_alphas: List[float] = []
    uniq_folds = np.unique(folds[valid])

    for f in uniq_folds:
        te_m = valid & (folds == f)
        tr_m = valid & (folds != f)
        model, _, best_a = _fit_ridge_nested(
            X[tr_m], y[tr_m], folds[tr_m], alphas=alphas, scaler_cls=scaler_cls
        )
        preds[te_m] = model.predict(X[te_m])
        chosen_alphas.append(best_a)
    return preds, chosen_alphas


def nested_cv_physics_gated(
    X_phys: np.ndarray,
    X_lm_list: List[np.ndarray],
    y: np.ndarray,
    folds: np.ndarray,
    zs_phys: Optional[np.ndarray] = None,
    X_const: Optional[np.ndarray] = None,
    phys_alphas: Sequence[float] = (1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0),
    lm_alphas: Sequence[float] = (10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0, 10000.0),
    const_alphas: Sequence[float] = (0.1, 0.5, 2.0, 10.0, 50.0),
    gate_grid: Sequence[float] = tuple(np.linspace(0.0, 1.0, 21)),
) -> Dict[str, object]:
    """Strict nested-CV ThermoAb-Gate: Fv Physics Expert + LM Expert(s) [+ optional Constant-Domain Expert]."""
    valid = np.isfinite(y)
    n = len(y)
    oof_gated = np.full(n, np.nan, dtype=np.float64)
    oof_phys_only = np.full(n, np.nan, dtype=np.float64)
    oof_lm_only = np.full(n, np.nan, dtype=np.float64)
    oof_lm_plus_const = np.full(n, np.nan, dtype=np.float64)
    fold_gates: List[float] = []
    fold_const_gates: List[float] = []
    fold_zs_weights: List[float] = []

    uniq_folds = np.unique(folds[valid])
    for f in uniq_folds:
        te_m = valid & (folds == f)
        tr_m = valid & (folds != f)
        y_tr = y[tr_m]
        g_tr = folds[tr_m]

        phys_model, phys_in_oof, _ = _fit_ridge_nested(
            X_phys[tr_m], y_tr, g_tr, alphas=phys_alphas, scaler_cls=RobustScaler
        )
        phys_te = phys_model.predict(X_phys[te_m])

        p_mu, p_sd = float(np.mean(phys_in_oof)), float(np.std(phys_in_oof) + 1e-8)
        p_in_z = (phys_in_oof - p_mu) / p_sd
        p_te_z = (phys_te - p_mu) / p_sd

        w_zs_best = 0.0
        if zs_phys is not None and np.isfinite(zs_phys[tr_m]).all() and np.isfinite(zs_phys[te_m]).all():
            z_tr = zs_phys[tr_m]
            z_te = zs_phys[te_m]
            z_mu, z_sd = float(np.mean(z_tr)), float(np.std(z_tr) + 1e-8)
            z_in_z = (z_tr - z_mu) / z_sd
            z_te_z = (z_te - z_mu) / z_sd
            if safe_spearman(y_tr, z_in_z) < 0:
                z_in_z, z_te_z = -z_in_z, -z_te_z
            best_p_sc = -1e9
            for wz in (0.0, 0.15, 0.30, 0.50, 0.70, 1.0):
                sc = safe_spearman(y_tr, (1.0 - wz) * p_in_z + wz * z_in_z)
                if sc > best_p_sc:
                    best_p_sc, w_zs_best = sc, wz
            p_in_z = (1.0 - w_zs_best) * p_in_z + w_zs_best * z_in_z
            p_te_z = (1.0 - w_zs_best) * p_te_z + w_zs_best * z_te_z
        fold_zs_weights.append(w_zs_best)
        oof_phys_only[te_m] = p_te_z

        lm_in_z_list, lm_te_z_list, lm_in_scores = [], [], []
        for X_lm in X_lm_list:
            lm_model, lm_in_oof, _ = _fit_ridge_nested(
                X_lm[tr_m], y_tr, g_tr, alphas=lm_alphas, scaler_cls=StandardScaler
            )
            lm_te = lm_model.predict(X_lm[te_m])
            l_mu, l_sd = float(np.mean(lm_in_oof)), float(np.std(lm_in_oof) + 1e-8)
            lm_in_z = (lm_in_oof - l_mu) / l_sd
            lm_te_z = (lm_te - l_mu) / l_sd
            lm_in_z_list.append(lm_in_z)
            lm_te_z_list.append(lm_te_z)
            lm_in_scores.append(max(0.0, safe_spearman(y_tr, lm_in_z)))

        if len(lm_in_z_list) == 1:
            l_in_comb, l_te_comb = lm_in_z_list[0], lm_te_z_list[0]
        else:
            w_arr = np.array(lm_in_scores, dtype=np.float64)
            w_arr = np.ones_like(w_arr) / len(w_arr) if w_arr.sum() < 1e-6 else (w_arr / w_arr.sum())
            l_in_comb = sum(w * a for w, a in zip(w_arr, lm_in_z_list))
            l_te_comb = sum(w * a for w, a in zip(w_arr, lm_te_z_list))
            c_sd = float(np.std(l_in_comb) + 1e-8)
            l_in_comb, l_te_comb = l_in_comb / c_sd, l_te_comb / c_sd
        oof_lm_only[te_m] = l_te_comb

        if X_const is None:
            best_g, best_sc = 0.5, -1e9
            for g in gate_grid:
                sc = safe_spearman(y_tr, g * p_in_z + (1.0 - g) * l_in_comb)
                if np.isfinite(sc) and sc > best_sc + 1e-6:
                    best_sc, best_g = sc, float(g)
            fold_gates.append(best_g)
            fold_const_gates.append(0.0)
            oof_gated[te_m] = best_g * p_te_z + (1.0 - best_g) * l_te_comb
            oof_lm_plus_const[te_m] = l_te_comb
        else:
            # Dedicated low-dimensional Constant-Domain Isotype expert (not drowned out by 200+ Fv/LM dims!)
            c_model, c_in_oof, _ = _fit_ridge_nested(
                X_const[tr_m], y_tr, g_tr, alphas=const_alphas, scaler_cls=StandardScaler
            )
            c_te = c_model.predict(X_const[te_m])
            c_mu, c_sd = float(np.mean(c_in_oof)), float(np.std(c_in_oof) + 1e-8)
            c_in_z = (c_in_oof - c_mu) / c_sd
            c_te_z = (c_te - c_mu) / c_sd

            # Fair LM + Constant-Domain baseline (strict inner CV gate)
            best_lc, best_lc_sc = 0.0, -1e9
            for wc in np.linspace(0.0, 1.0, 21):
                sc = safe_spearman(y_tr, wc * c_in_z + (1.0 - wc) * l_in_comb)
                if np.isfinite(sc) and sc > best_lc_sc + 1e-6:
                    best_lc_sc, best_lc = sc, float(wc)
            oof_lm_plus_const[te_m] = best_lc * c_te_z + (1.0 - best_lc) * l_te_comb

            # 3-way convex simplex gate (g_phys, g_const, 1 - g_phys - g_const) strictly on inner OOF
            grid11 = np.linspace(0.0, 1.0, 11)
            best_gp, best_gc, best_sc = 0.5, 0.0, -1e9
            for gp in grid11:
                for gc in grid11:
                    if gp + gc > 1.0 + 1e-9:
                        continue
                    gl = max(0.0, 1.0 - gp - gc)
                    sc = safe_spearman(y_tr, gp * p_in_z + gc * c_in_z + gl * l_in_comb)
                    if np.isfinite(sc) and sc > best_sc + 1e-6:
                        best_sc, best_gp, best_gc = sc, float(gp), float(gc)
            fold_gates.append(best_gp)
            fold_const_gates.append(best_gc)
            gl_best = max(0.0, 1.0 - best_gp - best_gc)
            oof_gated[te_m] = best_gp * p_te_z + best_gc * c_te_z + gl_best * l_te_comb

    return {
        "oof_gated": oof_gated,
        "oof_phys": oof_phys_only,
        "oof_lm": oof_lm_only,
        "oof_lm_plus_const": oof_lm_plus_const,
        "fold_gates": fold_gates,
        "fold_const_gates": fold_const_gates,
        "mean_gate": float(np.mean(fold_gates)),
        "mean_const_gate": float(np.mean(fold_const_gates)),
        "fold_zs_weights": fold_zs_weights,
    }


def fit_and_predict_cross_dataset(
    X_phys_tr: np.ndarray,
    X_lm_tr_list: List[np.ndarray],
    y_tr: np.ndarray,
    groups_tr: np.ndarray,
    X_phys_te: np.ndarray,
    X_lm_te_list: List[np.ndarray],
    zs_phys_tr: Optional[np.ndarray] = None,
    zs_phys_te: Optional[np.ndarray] = None,
    phys_alphas: Sequence[float] = (1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0),
    lm_alphas: Sequence[float] = (10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0, 10000.0),
    gate_grid: Sequence[float] = tuple(np.linspace(0.0, 1.0, 21)),
) -> Dict[str, object]:
    """Train ThermoAb-Gate strictly on dataset A and predict zero-leakage on disjoint dataset B."""
    m_tr = np.isfinite(y_tr)
    y_t = y_tr[m_tr]
    g_t = groups_tr[m_tr]

    phys_model, phys_in_oof, _ = _fit_ridge_nested(
        X_phys_tr[m_tr], y_t, g_t, alphas=phys_alphas, scaler_cls=RobustScaler
    )
    phys_te = phys_model.predict(X_phys_te)
    p_mu, p_sd = float(np.mean(phys_in_oof)), float(np.std(phys_in_oof) + 1e-8)
    p_in_z = (phys_in_oof - p_mu) / p_sd
    p_te_z = (phys_te - p_mu) / p_sd

    w_zs_best = 0.0
    if zs_phys_tr is not None and zs_phys_te is not None:
        z_t = zs_phys_tr[m_tr]
        if np.isfinite(z_t).all() and np.isfinite(zs_phys_te).all():
            z_mu, z_sd = float(np.mean(z_t)), float(np.std(z_t) + 1e-8)
            z_in_z = (z_t - z_mu) / z_sd
            z_te_z = (zs_phys_te - z_mu) / z_sd
            if safe_spearman(y_t, z_in_z) < 0:
                z_in_z, z_te_z = -z_in_z, -z_te_z
            best_sc = -1e9
            for wz in (0.0, 0.15, 0.30, 0.50, 0.70, 1.0):
                sc = safe_spearman(y_t, (1.0 - wz) * p_in_z + wz * z_in_z)
                if sc > best_sc:
                    best_sc, w_zs_best = sc, wz
            p_in_z = (1.0 - w_zs_best) * p_in_z + w_zs_best * z_in_z
            p_te_z = (1.0 - w_zs_best) * p_te_z + w_zs_best * z_te_z

    lm_in_z_list, lm_te_z_list, lm_scores = [], [], []
    for X_lm_tr, X_lm_te in zip(X_lm_tr_list, X_lm_te_list):
        lm_model, lm_in_oof, _ = _fit_ridge_nested(
            X_lm_tr[m_tr], y_t, g_t, alphas=lm_alphas, scaler_cls=StandardScaler
        )
        lm_te = lm_model.predict(X_lm_te)
        l_mu, l_sd = float(np.mean(lm_in_oof)), float(np.std(lm_in_oof) + 1e-8)
        lm_in_z = (lm_in_oof - l_mu) / l_sd
        lm_te_z = (lm_te - l_mu) / l_sd
        lm_in_z_list.append(lm_in_z)
        lm_te_z_list.append(lm_te_z)
        lm_scores.append(max(0.0, safe_spearman(y_t, lm_in_z)))

    if len(lm_in_z_list) == 1:
        l_in_comb, l_te_comb = lm_in_z_list[0], lm_te_z_list[0]
    else:
        w_arr = np.array(lm_scores, dtype=np.float64)
        w_arr = np.ones_like(w_arr) / len(w_arr) if w_arr.sum() < 1e-6 else (w_arr / w_arr.sum())
        l_in_comb = sum(w * a for w, a in zip(w_arr, lm_in_z_list))
        l_te_comb = sum(w * a for w, a in zip(w_arr, lm_te_z_list))
        c_sd = float(np.std(l_in_comb) + 1e-8)
        l_in_comb, l_te_comb = l_in_comb / c_sd, l_te_comb / c_sd

    best_g, best_sc = 0.5, -1e9
    for g in gate_grid:
        sc = safe_spearman(y_t, g * p_in_z + (1.0 - g) * l_in_comb)
        if np.isfinite(sc) and sc > best_sc + 1e-6:
            best_sc, best_g = sc, float(g)

    return {
        "pred_gated": best_g * p_te_z + (1.0 - best_g) * l_te_comb,
        "pred_phys": p_te_z,
        "pred_lm": l_te_comb,
        "gate": best_g,
        "zs_weight": w_zs_best,
    }
