"""First-principles 1D sequence + CDR-topology antibody physics (ThermoAb-Seq).

Pure Python standard library implementation (zero external runtime dependencies).
Computes exact Henderson-Hasselbalch pH titration & isoelectric points, colloidal
electrostatic dipole & charge patterning (SCD, kappa, charge patches), CALVADOS-2
and Wimley-White interfacial stickiness patches, aromatic/cation-pi clusters,
folding/liability descriptors, and zero-parameter physical developability potentials.
"""

from __future__ import annotations

import math
import re
from typing import Dict, List, Optional, Sequence, Tuple

from .numbering import ChainRegions, segment_vh, segment_vl
from .scales import (
    AROMATIC_SET,
    BLACK_MOULD_SAP,
    CALVADOS_LAM,
    CF_ALPHA,
    CF_BETA,
    HUMAN_CONSTANT_SEQS,
    KD_HYDRO,
    RT_KCAL,
    WW_IF,
    WW_OCT,
    residue_charge,
    terminal_charge,
)


def net_charge(
    seq: str,
    ph: float = 7.4,
    include_termini: bool = False,
    disulfide_indices: Optional[Sequence[int]] = None,
) -> float:
    """Exact Henderson-Hasselbalch net charge of `seq` at exact `ph`.

    Canonical intramolecular disulfide cysteines (`disulfide_indices`) do not
    titrate as free thiols.
    """
    disulf = set(disulfide_indices or ())
    q = terminal_charge(ph) if include_termini else 0.0
    for idx, aa in enumerate(seq):
        q += residue_charge(aa, ph=ph, free_cys=(aa == "C" and idx not in disulf))
    return q


def isoelectric_point(
    seq: str,
    include_termini: bool = True,
    disulfide_indices: Optional[Sequence[int]] = None,
    n_chains: int = 1,
) -> float:
    """Exact isoelectric point pI via bisection on Henderson-Hasselbalch Q(pH) = 0."""
    disulf = set(disulfide_indices or ())
    lo, hi = 1.0, 14.0
    for _ in range(44):
        mid = 0.5 * (lo + hi)
        q = (n_chains * terminal_charge(mid)) if include_termini else 0.0
        for idx, aa in enumerate(seq):
            q += residue_charge(aa, ph=mid, free_cys=(aa == "C" and idx not in disulf))
        if q > 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _window_stats(values: Sequence[float], window: int = 5) -> Tuple[float, float, float]:
    """Return (max_window_sum, min_window_sum, positive_window_excess_sum)."""
    n = len(values)
    if n == 0:
        return 0.0, 0.0, 0.0
    w = min(window, n)
    cur = sum(values[:w])
    mx = cur
    mn = cur
    pos_sum = max(0.0, cur)
    for i in range(w, n):
        cur += values[i] - values[i - w]
        if cur > mx:
            mx = cur
        if cur < mn:
            mn = cur
        if cur > 0.0:
            pos_sum += cur
    return mx, mn, pos_sum


def sequence_charge_decoration(seq: str, ph: float = 7.4) -> float:
    """Sawle & Ghosh (2015) Sequence Charge Decoration (SCD) at exact pH."""
    n = len(seq)
    if n < 2:
        return 0.0
    qs = [residue_charge(aa, ph=ph) for aa in seq]
    nz = [(i, q) for i, q in enumerate(qs) if abs(q) > 1e-6]
    total = 0.0
    m = len(nz)
    for a in range(m):
        i, qi = nz[a]
        for b in range(a + 1, m):
            j, qj = nz[b]
            total += qi * qj * math.sqrt(j - i)
    return total / n


def das_pappu_kappa_proxy(seq: str, ph: float = 7.4, blob: int = 5) -> float:
    """Local charge asymmetry variance (Das & Pappu 2013 blob-asymmetry sigma)."""
    n = len(seq)
    if n < blob:
        return 0.0
    pos = [max(0.0, residue_charge(aa, ph=ph)) for aa in seq]
    neg = [max(0.0, -residue_charge(aa, ph=ph)) for aa in seq]
    f_pos = sum(pos) / n
    f_neg = sum(neg) / n
    f_tot = f_pos + f_neg
    if f_tot < 1e-6:
        return 0.0
    sigma_global = ((f_pos - f_neg) ** 2) / f_tot
    diffs = []
    for i in range(n - blob + 1):
        bp = sum(pos[i : i + blob]) / blob
        bn = sum(neg[i : i + blob]) / blob
        bt = bp + bn
        sb = ((bp - bn) ** 2) / bt if bt > 1e-6 else 0.0
        diffs.append((sb - sigma_global) ** 2)
    return sum(diffs) / len(diffs)


def aliphatic_index(seq: str) -> float:
    """Ikai (1980) aliphatic index: 100 * (X_A + 2.9 X_V + 3.9 (X_I + X_L))."""
    n = len(seq)
    if n == 0:
        return 0.0
    a = seq.count("A") / n
    v = seq.count("V") / n
    il = (seq.count("I") + seq.count("L")) / n
    return 100.0 * (a + 2.9 * v + 3.9 * il)


def _mean_scale(seq: str, table: Dict[str, float], default: float = 0.0) -> float:
    if not seq:
        return 0.0
    return sum(table.get(aa, default) for aa in seq) / len(seq)


def _sum_scale(seq: str, table: Dict[str, float], default: float = 0.0) -> float:
    return sum(table.get(aa, default) for aa in seq)


def _sum_pos_scale(seq: str, table: Dict[str, float], sign: float = 1.0, shift: float = 0.0) -> float:
    total = 0.0
    for aa in seq:
        v = sign * table.get(aa, 0.0) - shift
        if v > 0.0:
            total += v
    return total


def _count_liabilities(seq: str) -> Dict[str, float]:
    n_glyco = len(re.findall(r"N[^P][ST]", seq))
    deamid = sum(seq.count(m) for m in ("NG", "NS", "NT"))
    isom = sum(seq.count(m) for m in ("DG", "DS", "DT"))
    ox = seq.count("M") + seq.count("W")
    return {
        "n_glyco": float(n_glyco),
        "deamid": float(deamid),
        "isom": float(isom),
        "ox": float(ox),
    }


def score_antibody_seq(
    vh_seq: str,
    vl_seq: str,
    hc_subtype: Optional[str] = None,
    lc_subtype: Optional[str] = None,
) -> Dict[str, float]:
    """Compute complete first-principles 1D biophysical feature profile for an Fv.

    Parameters
    ----------
    vh_seq : str
        Variable heavy chain amino-acid sequence.
    vl_seq : str
        Variable light chain amino-acid sequence.
    hc_subtype : str, optional
        Optional IgG heavy isotype ("IgG1", "IgG2", "IgG4") for full-IgG Track B
        features. Leave None for strict Fv-only Track A evaluation.
    lc_subtype : str, optional
        Optional light-chain constant subtype ("Kappa", "Lambda"). Note that
        `is_lambda_seq` is always inferred strictly from `vl_seq` alone.
    """
    vh_r: ChainRegions = segment_vh(vh_seq)
    vl_r: ChainRegions = segment_vl(vl_seq)
    vh = vh_r.sequence
    vl = vl_r.sequence
    fv = vh + vl

    vh_disulf = (vh_r.cys23_idx, vh_r.cys106_idx)
    vl_disulf = (vl_r.cys23_idx, vl_r.cys106_idx)
    fv_disulf = (vh_r.cys23_idx, vh_r.cys106_idx, len(vh) + vl_r.cys23_idx, len(vh) + vl_r.cys106_idx)

    cdrs_h = vh_r.cdrs
    cdrs_l = vl_r.cdrs
    cdrs_all = cdrs_h + cdrs_l
    fr_h = vh_r.framework
    fr_l = vl_r.framework
    fr_all = fr_h + fr_l

    f: Dict[str, float] = {}

    # 1. Exact Henderson-Hasselbalch titration at exact assay pHs (7.4, 6.0, 5.5)
    for ph_tag, ph in (("74", 7.4), ("60", 6.0), ("55", 5.5)):
        q_vh = net_charge(vh, ph, include_termini=False, disulfide_indices=vh_disulf)
        q_vl = net_charge(vl, ph, include_termini=False, disulfide_indices=vl_disulf)
        q_fv = q_vh + q_vl
        q_cdrs = net_charge(cdrs_all, ph)
        q_cdrh = net_charge(cdrs_h, ph)
        q_cdrl = net_charge(cdrs_l, ph)
        q_fr = net_charge(fr_all, ph, disulfide_indices=())
        q_h1 = net_charge(vh_r.cdr1, ph)
        q_h2 = net_charge(vh_r.cdr2, ph)
        q_h3 = net_charge(vh_r.cdr3, ph)
        q_l1 = net_charge(vl_r.cdr1, ph)
        q_l2 = net_charge(vl_r.cdr2, ph)
        q_l3 = net_charge(vl_r.cdr3, ph)

        f[f"q_vh_{ph_tag}"] = q_vh
        f[f"q_vl_{ph_tag}"] = q_vl
        f[f"q_fv_{ph_tag}"] = q_fv
        f[f"q_fv_abs_{ph_tag}"] = abs(q_fv)
        f[f"q_cdr_{ph_tag}"] = q_cdrs
        f[f"q_cdrh_{ph_tag}"] = q_cdrh
        f[f"q_cdrl_{ph_tag}"] = q_cdrl
        f[f"q_fr_{ph_tag}"] = q_fr
        f[f"q_h1_{ph_tag}"] = q_h1
        f[f"q_h2_{ph_tag}"] = q_h2
        f[f"q_h3_{ph_tag}"] = q_h3
        f[f"q_l1_{ph_tag}"] = q_l1
        f[f"q_l2_{ph_tag}"] = q_l2
        f[f"q_l3_{ph_tag}"] = q_l3

        # Colloidal electrostatic dipole & asymmetry terms (Sharma 2014 / DLVO)
        f[f"q_vh_x_vl_{ph_tag}"] = q_vh * q_vl
        f[f"q_vh_minus_vl_{ph_tag}"] = q_vh - q_vl
        f[f"q_vh_vl_asym_{ph_tag}"] = abs(q_vh - q_vl)
        f[f"q_cdr_minus_fr_{ph_tag}"] = q_cdrs - q_fr
        f[f"q_cdr_x_fr_{ph_tag}"] = q_cdrs * q_fr
        dipole_1d_sq = (q_vh - q_vl) ** 2 + (q_cdrs - q_fr) ** 2
        f[f"dlvo_dipole_ratio_{ph_tag}"] = math.sqrt(dipole_1d_sq) / (1.0 + abs(q_fv))

    # pH sensitivity (His protonation shift between pH 7.4 and pH 6.0)
    f["dq_fv_60_74"] = f["q_fv_60"] - f["q_fv_74"]
    f["dq_cdr_60_74"] = f["q_cdr_60"] - f["q_cdr_74"]

    # Exact bisection isoelectric points
    f["pi_fv"] = isoelectric_point(fv, include_termini=True, disulfide_indices=fv_disulf, n_chains=2)
    f["pi_vh"] = isoelectric_point(vh, include_termini=True, disulfide_indices=vh_disulf, n_chains=1)
    f["pi_vl"] = isoelectric_point(vl, include_termini=True, disulfide_indices=vl_disulf, n_chains=1)
    f["pi_cdr"] = isoelectric_point(cdrs_all, include_termini=False)
    f["pi_vh_minus_vl"] = f["pi_vh"] - f["pi_vl"]

    # 2. Contiguous charge patches, SCD, Das-Pappu charge segregation, Arg-vs-Lys asymmetry
    q74_cdr_vec = [residue_charge(aa, 7.4) for aa in cdrs_all]
    q74_fv_vec = [residue_charge(aa, 7.4) for aa in fv]
    pos_cdr_5, neg_cdr_5, pos_sum_cdr_5 = _window_stats(q74_cdr_vec, window=5)
    pos_fv_7, neg_fv_7, pos_sum_fv_7 = _window_stats(q74_fv_vec, window=7)
    _, _, neg_sum_cdr_5 = _window_stats([-x for x in q74_cdr_vec], window=5)
    _, _, neg_sum_fv_7 = _window_stats([-x for x in q74_fv_vec], window=7)

    f["max_pos_patch_cdr5"] = pos_cdr_5
    f["min_neg_patch_cdr5"] = neg_cdr_5
    f["sum_pos_patch_cdr5"] = pos_sum_cdr_5
    f["sum_neg_patch_cdr5"] = neg_sum_cdr_5
    f["max_pos_patch_fv7"] = pos_fv_7
    f["min_neg_patch_fv7"] = neg_fv_7
    f["sum_pos_patch_fv7"] = pos_sum_fv_7
    f["sum_neg_patch_fv7"] = neg_sum_fv_7
    f["bipolar_patch_cdr5"] = math.sqrt(max(0.0, pos_sum_cdr_5 * neg_sum_cdr_5))

    f["scd_cdr_74"] = sequence_charge_decoration(cdrs_all, 7.4)
    f["scd_fv_74"] = sequence_charge_decoration(fv, 7.4)
    f["kappa_proxy_cdr"] = das_pappu_kappa_proxy(cdrs_all, 7.4, blob=5)
    f["kappa_proxy_fv"] = das_pappu_kappa_proxy(fv, 7.4, blob=5)

    # Arg vs Lys guanidinium asymmetry & anionic solubilizers (D/E)
    n_r_cdr = cdrs_all.count("R")
    n_k_cdr = cdrs_all.count("K")
    n_d_cdr = cdrs_all.count("D")
    n_e_cdr = cdrs_all.count("E")
    n_h_cdr = cdrs_all.count("H")
    n_r_fv = fv.count("R")
    n_k_fv = fv.count("K")
    n_d_fv = fv.count("D")
    n_e_fv = fv.count("E")
    n_r_h3 = vh_r.cdr3.count("R")

    f["arg_cdr"] = float(n_r_cdr)
    f["lys_cdr"] = float(n_k_cdr)
    f["asp_glu_cdr"] = float(n_d_cdr + n_e_cdr)
    f["his_cdr"] = float(n_h_cdr)
    f["arg_minus_lys_cdr"] = float(n_r_cdr - n_k_cdr)
    f["arg_minus_lys_fv"] = float(n_r_fv - n_k_fv)
    f["arg_frac_pos_fv"] = n_r_fv / (n_r_fv + n_k_fv + 1.0)
    f["arg_h3"] = float(n_r_h3)
    f["pos_minus_neg_rk_de_cdr"] = float(n_r_cdr + 0.5 * n_k_cdr - n_d_cdr - n_e_cdr)
    f["charged_frac_cdr"] = (n_r_cdr + n_k_cdr + n_d_cdr + n_e_cdr) / max(1, len(cdrs_all))
    f["charged_frac_fv"] = (n_r_fv + n_k_fv + n_d_fv + n_e_fv) / max(1, len(fv))

    # 3. CALVADOS-2, Wimley-White, Black-Mould, and Kyte-Doolittle stickiness & patches
    f["calv_mean_cdr"] = _mean_scale(cdrs_all, CALVADOS_LAM)
    f["calv_sum_cdr"] = _sum_scale(cdrs_all, CALVADOS_LAM)
    f["calv_mean_h3"] = _mean_scale(vh_r.cdr3, CALVADOS_LAM)
    f["calv_sum_h3"] = _sum_scale(vh_r.cdr3, CALVADOS_LAM)
    f["calv_mean_cdrh"] = _mean_scale(cdrs_h, CALVADOS_LAM)
    f["calv_mean_cdrl"] = _mean_scale(cdrs_l, CALVADOS_LAM)
    f["calv_mean_fv"] = _mean_scale(fv, CALVADOS_LAM)
    f["calv_excess_cdr"] = _sum_pos_scale(cdrs_all, CALVADOS_LAM, sign=1.0, shift=0.50)

    calv_cdr_vec = [CALVADOS_LAM.get(aa, 0.4) - 0.50 for aa in cdrs_all]
    calv_max5, _, calv_pos5 = _window_stats(calv_cdr_vec, window=5)
    f["calv_max_patch_cdr5"] = calv_max5
    f["calv_pos_patch_cdr5"] = calv_pos5

    # Wimley-White bilayer interface (-dG_wif: higher = more hydrophobic/aromatic stickiness)
    f["ww_if_sum_cdr"] = -_sum_scale(cdrs_all, WW_IF)
    f["ww_if_mean_cdr"] = -_mean_scale(cdrs_all, WW_IF)
    f["ww_if_pos_sum_cdr"] = _sum_pos_scale(cdrs_all, WW_IF, sign=-1.0, shift=0.0)
    f["ww_if_pos_sum_h3"] = _sum_pos_scale(vh_r.cdr3, WW_IF, sign=-1.0, shift=0.0)
    f["ww_if_pos_sum_fv"] = _sum_pos_scale(fv, WW_IF, sign=-1.0, shift=0.0)
    ww_if_cdr_vec = [-WW_IF.get(aa, 0.0) for aa in cdrs_all]
    ww_if_max5, _, ww_if_pos5 = _window_stats(ww_if_cdr_vec, window=5)
    f["ww_if_max_patch_cdr5"] = ww_if_max5
    f["ww_if_pos_patch_cdr5"] = ww_if_pos5

    # Wimley-White octanol (-dG_woct: core hydrophobic packing & resin partitioning)
    f["ww_oct_mean_cdr"] = -_mean_scale(cdrs_all, WW_OCT)
    f["ww_oct_pos_sum_cdr"] = _sum_pos_scale(cdrs_all, WW_OCT, sign=-1.0, shift=0.0)
    f["ww_oct_mean_fr"] = -_mean_scale(fr_all, WW_OCT)
    f["ww_oct_mean_fv"] = -_mean_scale(fv, WW_OCT)

    # Black & Mould (1991) SAP 1D proxy (original Chennamsetty SAP scale)
    bm_cdr_vec = [BLACK_MOULD_SAP.get(aa, 0.0) for aa in cdrs_all]
    bm_fv_vec = [BLACK_MOULD_SAP.get(aa, 0.0) for aa in fv]
    bm_cdr_max5, _, bm_cdr_pos5 = _window_stats(bm_cdr_vec, window=5)
    bm_fv_max7, _, bm_fv_pos7 = _window_stats(bm_fv_vec, window=7)
    f["sap1d_bm_sum_cdr"] = _sum_pos_scale(cdrs_all, BLACK_MOULD_SAP, sign=1.0, shift=0.0)
    f["sap1d_bm_max_cdr5"] = bm_cdr_max5
    f["sap1d_bm_pos_cdr5"] = bm_cdr_pos5
    f["sap1d_bm_max_fv7"] = bm_fv_max7
    f["sap1d_bm_pos_fv7"] = bm_fv_pos7

    # Kyte-Doolittle hydropathy
    f["kd_mean_cdr"] = _mean_scale(cdrs_all, KD_HYDRO)
    f["kd_mean_fr"] = _mean_scale(fr_all, KD_HYDRO)
    f["kd_mean_fv"] = _mean_scale(fv, KD_HYDRO)

    # Aromatic (W/Y/F) & cation-pi stickiness in CDRs
    w_cdr = cdrs_all.count("W")
    y_cdr = cdrs_all.count("Y")
    f_cdr = cdrs_all.count("F")
    arom_cdr = w_cdr + y_cdr + f_cdr
    arom_h3 = sum(vh_r.cdr3.count(a) for a in "WYF")
    arom_fv = sum(fv.count(a) for a in "WYF")
    f["trp_cdr"] = float(w_cdr)
    f["tyr_cdr"] = float(y_cdr)
    f["phe_cdr"] = float(f_cdr)
    f["arom_cdr"] = float(arom_cdr)
    f["arom_frac_cdr"] = arom_cdr / max(1, len(cdrs_all))
    f["arom_h3"] = float(arom_h3)
    f["arom_fv"] = float(arom_fv)
    f["cation_pi_cdr"] = float(n_r_cdr * arom_cdr) / max(1, len(cdrs_all))

    # 4. Conformational, beta-zipper, loop length, framework stability, and liabilities
    f["len_vh"] = float(len(vh))
    f["len_vl"] = float(len(vl))
    f["len_cdr_h1"] = float(len(vh_r.cdr1))
    f["len_cdr_h2"] = float(len(vh_r.cdr2))
    f["len_cdr_h3"] = float(len(vh_r.cdr3))
    f["len_cdr_l1"] = float(len(vl_r.cdr1))
    f["len_cdr_l2"] = float(len(vl_r.cdr2))
    f["len_cdr_l3"] = float(len(vl_r.cdr3))
    f["len_cdr_total"] = float(len(cdrs_all))

    # ThermoIDP cross-beta stacking propensity in CDRs
    dg_beta_cdr = [-RT_KCAL * math.log(CF_BETA.get(aa, 1.0)) + (3.16 if aa == "P" else 0.0) for aa in cdrs_all]
    f["beta_prop_cdr"] = _mean_scale(cdrs_all, CF_BETA, default=1.0)
    f["alpha_prop_cdr"] = _mean_scale(cdrs_all, CF_ALPHA, default=1.0)
    f["neg_dg_beta_cdr"] = -sum(dg_beta_cdr) / max(1, len(dg_beta_cdr))
    f["aliphatic_fr"] = aliphatic_index(fr_all)
    f["aliphatic_fv"] = aliphatic_index(fv)
    f["gly_pro_frac_h3"] = (vh_r.cdr3.count("G") + vh_r.cdr3.count("P")) / max(1, len(vh_r.cdr3))

    # Sequence-inferred light chain class (Lambda vs Kappa)
    f["is_lambda_seq"] = 1.0 if vl_r.is_lambda else 0.0

    # Chemical / folding liabilities
    liab_cdr = _count_liabilities(cdrs_all)
    liab_fv = _count_liabilities(fv)
    unpaired_cys_vh = max(0, vh.count("C") - 2)
    unpaired_cys_vl = max(0, vl.count("C") - 2)
    f["unpaired_cys_fv"] = float(unpaired_cys_vh + unpaired_cys_vl)
    f["n_glyco_cdr"] = liab_cdr["n_glyco"]
    f["deamid_cdr"] = liab_cdr["deamid"]
    f["isom_cdr"] = liab_cdr["isom"]
    f["ox_cdr"] = liab_cdr["ox"]
    f["total_liab_cdr"] = liab_cdr["n_glyco"] + liab_cdr["deamid"] + liab_cdr["isom"] + f["unpaired_cys_fv"]
    f["total_liab_fv"] = liab_fv["n_glyco"] + liab_fv["deamid"] + liab_fv["isom"] + f["unpaired_cys_fv"]

    # 5. Pure Zero-Shot Physical Potentials (ZERO learned weights; signs fixed a priori by physics)
    # (a) HIC hydrophobicity: exposed CDR hydrophobic/aromatic Wimley-White + Black-Mould patch
    f["zs_hic_seq"] = (
        f["ww_if_pos_sum_cdr"]
        + 0.25 * f["ww_if_pos_patch_cdr5"]
        + 1.50 * f["sap1d_bm_sum_cdr"]
        + 2.00 * f["calv_excess_cdr"]
    )
    # (b) Anionic polyreactivity (PR_CHO / PSR / Heparin / BVP):
    #     positive CDR/Fv electrostatic attraction at pH 7.4 + Arg/aromatic CALVADOS-2 stickiness
    f["zs_pr_seq"] = (
        f["q_cdr_74"]
        + 0.35 * f["q_fv_74"]
        + 0.50 * f["sum_pos_patch_cdr5"]
        + 2.00 * f["calv_excess_cdr"]
        + 0.50 * f["arg_minus_lys_cdr"]
    )
    # (c) Colloidal self-association (AC-SINS at pH 7.4 & pH 6.0):
    #     paratope CALVADOS-2/aromatic stickiness + positive CDR charge + dipolar/patch asymmetry
    f["zs_acsins_74_seq"] = (
        f["q_cdr_74"]
        + 0.25 * f["q_fv_74"]
        + 0.30 * f["q_vh_vl_asym_74"]
        + 2.00 * f["calv_excess_cdr"]
        + 0.50 * f["ww_if_pos_sum_cdr"]
        + 0.50 * f["arg_minus_lys_cdr"]
    )
    f["zs_acsins_60_seq"] = (
        f["q_cdr_60"]
        + 0.25 * f["q_fv_60"]
        + 0.30 * f["q_vh_vl_asym_60"]
        + 2.00 * f["calv_excess_cdr"]
        + 0.50 * f["ww_if_pos_sum_cdr"]
        + 0.50 * f["arg_minus_lys_cdr"]
    )
    # (d) Intrinsic framework thermostability (Tm): buried framework hydropathy + aliphatic index - loop entropy
    f["zs_tm_seq"] = (
        0.10 * f["aliphatic_fr"]
        + 5.00 * f["ww_oct_mean_fr"]
        - 0.15 * f["len_cdr_h3"]
        - 0.25 * f["ww_if_pos_sum_cdr"]
    )

    # Optional Track B: Full-IgG constant-domain physics (ONLY when hc_subtype is explicitly passed)
    if hc_subtype is not None:
        hc_key = str(hc_subtype).strip()
        lc_key = str(lc_subtype).strip() if lc_subtype is not None else ("Lambda" if vl_r.is_lambda else "Kappa")
        hc_const = HUMAN_CONSTANT_SEQS.get(hc_key, "")
        lc_const = HUMAN_CONSTANT_SEQS.get(lc_key, "")
        f["is_igg1"] = 1.0 if hc_key == "IgG1" else 0.0
        f["is_igg2"] = 1.0 if hc_key == "IgG2" else 0.0
        f["is_igg4"] = 1.0 if hc_key == "IgG4" else 0.0
        f["is_lambda_const"] = 1.0 if lc_key == "Lambda" else 0.0
        if hc_const and lc_const:
            # Full-IgG (2 heavy + 2 light chains) Henderson-Hasselbalch charge at pH 7.4 and 6.0
            full_hc = vh + hc_const
            full_lc = vl + lc_const
            f["q_full_igg_74"] = 2.0 * (net_charge(full_hc, 7.4, True) + net_charge(full_lc, 7.4, True))
            f["q_full_igg_60"] = 2.0 * (net_charge(full_hc, 6.0, True) + net_charge(full_lc, 6.0, True))
            f["q_const_hc_74"] = net_charge(hc_const, 7.4, False)
            f["q_fv_x_fc_74"] = f["q_fv_74"] * f["q_const_hc_74"]
            f["pi_full_igg"] = isoelectric_point(full_hc + full_lc, include_termini=True, n_chains=2)

    return f
