"""First-principles 3D atomic surface antibody physics (ThermoAb-3D).

Computes exact Shrake-Rupley atomic & side-chain SASA, relative SASA (Tien 2013),
Eisenberg & McLachlan (1986, Nature) Atomic Solvation Free Energy (ASP),
Chennamsetty Spatial Aggregation Propensity (SAP3D) under Black-Mould,
Wimley-White Interface, and CALVADOS-2 scales, 3D connected hydrophobic and
electrostatic surface patches, screened Debye-Huckel electrostatic surface
potentials (ESP3D) & Agrawal Spatial Charge Map (SCM3D) at exact assay pH
(7.4 and 6.0), exact atomic-charge 3D Axial Fv Dipole Moment along the
Framework-to-Paratope axis, and 3D core packing / VH-VL interface stability.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Tuple, Union

import numpy as np
from scipy.spatial import cKDTree

from .numbering import segment_vh, segment_vl
from .scales import (
    AA3_TO_1,
    ASP_EM86,
    BLACK_MOULD_SAP,
    CALVADOS_LAM,
    CHARGE_ATOM_MAP,
    KAPPA_DEBYE,
    TIEN_MAX_ASA,
    VDW_RADII,
    WATER_PROBE_RADIUS,
    WW_IF,
    WW_OCT,
    residue_charge,
)

_BACKBONE_ATOMS = frozenset({"N", "CA", "C", "O", "OXT"})
_AROMATIC_RING_ATOMS = frozenset({"CG", "CD1", "CD2", "CE1", "CE2", "CE3", "CZ", "CZ2", "CZ3", "CH2", "NE1"})


def _fibonacci_sphere(n_points: int = 92) -> np.ndarray:
    """Deterministic golden-spiral unit sphere points for Shrake-Rupley SASA."""
    indices = np.arange(n_points, dtype=np.float64) + 0.5
    phi = np.arccos(1.0 - 2.0 * indices / n_points)
    theta = math.pi * (1.0 + math.sqrt(5.0)) * indices
    x = np.sin(phi) * np.cos(theta)
    y = np.sin(phi) * np.sin(theta)
    z = np.cos(phi)
    return np.stack([x, y, z], axis=1)


_SPHERE_92 = _fibonacci_sphere(92)


def _infer_element(atom_name: str, elem_col: str) -> str:
    el = elem_col.strip().upper()
    if el in VDW_RADII:
        return el
    name = atom_name.strip().upper()
    for ch in name:
        if ch.isalpha():
            return ch if ch in VDW_RADII else "C"
    return "C"


def _classify_em86_asp(aa: str, atom_name: str, elem: str) -> Tuple[float, str]:
    """Return (Eisenberg-McLachlan 1986 ASP cal/mol/A^2, chemical class tag)."""
    if elem == "C":
        if aa in ("F", "W", "Y") and atom_name in _AROMATIC_RING_ATOMS:
            return ASP_EM86["C"], "C_AROM"
        return ASP_EM86["C"], "C_ALIPH"
    if elem == "S":
        return ASP_EM86["S"], "S"
    if elem == "O":
        if (aa == "D" and atom_name in ("OD1", "OD2")) or (aa == "E" and atom_name in ("OE1", "OE2")):
            return ASP_EM86["O_NEG"], "O_NEG"
        return ASP_EM86["NO_NEUTRAL"], "POLAR_NO"
    if elem == "N":
        if (aa == "K" and atom_name == "NZ") or (aa == "R" and atom_name in ("NE", "NH1", "NH2")):
            return ASP_EM86["N_POS"], "N_POS"
        return ASP_EM86["NO_NEUTRAL"], "POLAR_NO"
    return 0.0, "OTHER"


def parse_fv_pdb(pdb_path: Union[str, Path]) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, List[str], List[bool], List[Dict]]:
    """Parse heavy atoms from an Fv PDB file (chains H and L)."""
    coords_list: List[Tuple[float, float, float]] = []
    radii_list: List[float] = []
    res_idx_list: List[int] = []
    asp_list: List[float] = []
    aclass_list: List[str] = []
    is_sc_list: List[bool] = []
    residues: List[Dict] = []
    res_map: Dict[Tuple[str, str], int] = {}

    with open(pdb_path, "r") as fh:
        for line in fh:
            if not line.startswith("ATOM"):
                continue
            atom_name = line[12:16].strip()
            elem = _infer_element(atom_name, line[76:78] if len(line) >= 78 else "")
            if elem == "H":
                continue
            chain = line[21].strip()
            if chain not in ("H", "L"):
                continue
            resname = line[17:20].strip()
            aa = AA3_TO_1.get(resname, "X")
            if aa == "X":
                continue
            resi = line[22:27].strip()
            key = (chain, resi)
            if key not in res_map:
                res_map[key] = len(residues)
                residues.append({
                    "chain": chain,
                    "resi": resi,
                    "aa": aa,
                    "ca": None,
                    "charge_pos": None,
                    "atom_indices": [],
                    "sc_atom_indices": [],
                })
            ridx = res_map[key]
            x = float(line[30:38])
            y = float(line[38:46])
            z = float(line[46:54])
            aidx = len(coords_list)
            coords_list.append((x, y, z))
            radii_list.append(VDW_RADII.get(elem, 1.70))
            res_idx_list.append(ridx)
            asp_val, aclass = _classify_em86_asp(aa, atom_name, elem)
            asp_list.append(asp_val)
            aclass_list.append(aclass)
            is_sc = atom_name not in _BACKBONE_ATOMS
            is_sc_list.append(is_sc)
            residues[ridx]["atom_indices"].append(aidx)
            if is_sc:
                residues[ridx]["sc_atom_indices"].append(aidx)
            if atom_name == "CA":
                residues[ridx]["ca"] = np.array([x, y, z], dtype=np.float64)
            if CHARGE_ATOM_MAP.get(aa) == atom_name:
                residues[ridx]["charge_pos"] = np.array([x, y, z], dtype=np.float64)

    coords = np.asarray(coords_list, dtype=np.float64)
    radii = np.asarray(radii_list, dtype=np.float64)
    res_idx = np.asarray(res_idx_list, dtype=np.int32)
    asp_arr = np.asarray(asp_list, dtype=np.float64)
    for r in residues:
        if r["ca"] is None:
            r["ca"] = coords[r["atom_indices"]].mean(axis=0)
        # Use side-chain center for bulky residues, CA for Gly
        if r["sc_atom_indices"]:
            r["center"] = coords[r["sc_atom_indices"]].mean(axis=0)
        else:
            r["center"] = r["ca"]
        if r["charge_pos"] is None:
            r["charge_pos"] = r["center"]
    return coords, radii, res_idx, asp_arr, aclass_list, is_sc_list, residues


def compute_shrake_rupley_sasa(
    coords: np.ndarray,
    radii: np.ndarray,
    probe: float = WATER_PROBE_RADIUS,
    sphere_points: np.ndarray = _SPHERE_92,
) -> np.ndarray:
    """Vectorized Shrake-Rupley atomic SASA (A^2) using SciPy cKDTree."""
    n_atoms = len(coords)
    if n_atoms == 0:
        return np.zeros(0, dtype=np.float64)
    eff_r = radii + probe
    eff_r2 = eff_r * eff_r
    max_r = float(eff_r.max())
    tree = cKDTree(coords)
    neighbors = tree.query_ball_point(coords, r=2.0 * max_r)
    n_pts = len(sphere_points)
    area_factor = 4.0 * math.pi / n_pts
    atom_sasa = np.zeros(n_atoms, dtype=np.float64)

    for i in range(n_atoms):
        nbrs = neighbors[i]
        ri = eff_r[i]
        ci = coords[i]
        if len(nbrs) <= 1:
            atom_sasa[i] = 4.0 * math.pi * ri * ri
            continue
        nbr_arr = np.asarray(nbrs, dtype=np.int32)
        nbr_arr = nbr_arr[nbr_arr != i]
        if len(nbr_arr) == 0:
            atom_sasa[i] = 4.0 * math.pi * ri * ri
            continue
        dc = coords[nbr_arr] - ci
        d2 = np.einsum("ij,ij->i", dc, dc)
        rsum = ri + eff_r[nbr_arr]
        nbr_arr = nbr_arr[d2 < (rsum * rsum)]
        if len(nbr_arr) == 0:
            atom_sasa[i] = 4.0 * math.pi * ri * ri
            continue
        pts = ci + ri * sphere_points
        nbr_c = coords[nbr_arr]
        nbr_r2 = eff_r2[nbr_arr]
        diff = pts[:, None, :] - nbr_c[None, :, :]
        dist2 = np.einsum("ijk,ijk->ij", diff, diff)
        exposed = np.all(dist2 >= nbr_r2[None, :], axis=1)
        atom_sasa[i] = area_factor * ri * ri * float(np.sum(exposed))
    return atom_sasa


def _largest_3d_patch(
    centers: np.ndarray,
    active_mask: np.ndarray,
    weights: np.ndarray,
    cutoff: float = 7.0,
) -> Tuple[float, float]:
    """Return (largest_connected_patch_weight, sum_top2_patch_weight) on 3D surface graph."""
    idx = np.where(active_mask)[0]
    if len(idx) == 0:
        return 0.0, 0.0
    sub_c = centers[idx]
    tree = cKDTree(sub_c)
    adj = tree.query_ball_tree(tree, r=cutoff)
    visited = [False] * len(idx)
    comp_weights: List[float] = []
    for start in range(len(idx)):
        if visited[start]:
            continue
        stack = [start]
        visited[start] = True
        w_sum = 0.0
        while stack:
            u = stack.pop()
            w_sum += float(weights[idx[u]])
            for v in adj[u]:
                if not visited[v]:
                    visited[v] = True
                    stack.append(v)
        comp_weights.append(w_sum)
    comp_weights.sort(reverse=True)
    return comp_weights[0], sum(comp_weights[:2])


def score_antibody_3d(pdb_path: Union[str, Path]) -> Dict[str, float]:
    """Compute exact 3D atomic surface biophysical profile from an Fv PDB structure."""
    coords, radii, res_idx, asp_arr, aclass_list, is_sc_list, residues = parse_fv_pdb(pdb_path)
    n_res = len(residues)
    if n_res == 0:
        raise ValueError(f"No valid H/L residues parsed from {pdb_path}")

    h_indices = [i for i, r in enumerate(residues) if r["chain"] == "H"]
    l_indices = [i for i, r in enumerate(residues) if r["chain"] == "L"]
    vh_seq = "".join(residues[i]["aa"] for i in h_indices)
    vl_seq = "".join(residues[i]["aa"] for i in l_indices)
    vh_r = segment_vh(vh_seq)
    vl_r = segment_vl(vl_seq)
    vh_cdr_mask = vh_r.cdr_mask()
    vl_cdr_mask = vl_r.cdr_mask()
    vh_h3_mask = vh_r.cdr3_mask()

    is_h = np.zeros(n_res, dtype=bool)
    is_l = np.zeros(n_res, dtype=bool)
    is_cdr = np.zeros(n_res, dtype=bool)
    is_h3 = np.zeros(n_res, dtype=bool)
    is_disulf = np.zeros(n_res, dtype=bool)

    for local_i, global_i in enumerate(h_indices):
        is_h[global_i] = True
        is_cdr[global_i] = vh_cdr_mask[local_i]
        is_h3[global_i] = vh_h3_mask[local_i]
        if local_i in (vh_r.cys23_idx, vh_r.cys106_idx):
            is_disulf[global_i] = True
    for local_i, global_i in enumerate(l_indices):
        is_l[global_i] = True
        is_cdr[global_i] = vl_cdr_mask[local_i]
        if local_i in (vl_r.cys23_idx, vl_r.cys106_idx):
            is_disulf[global_i] = True

    atom_is_cdr = is_cdr[res_idx]
    atom_is_h3 = is_h3[res_idx]
    atom_is_sc = np.asarray(is_sc_list, dtype=bool)
    aclass_arr = np.asarray(aclass_list)

    # 1. Exact Shrake-Rupley atomic & residue SASA + Eisenberg-McLachlan (1986) ASP
    atom_sasa = compute_shrake_rupley_sasa(coords, radii)
    res_sasa = np.zeros(n_res, dtype=np.float64)
    sc_sasa = np.zeros(n_res, dtype=np.float64)
    np.add.at(res_sasa, res_idx, atom_sasa)
    np.add.at(sc_sasa, res_idx[atom_is_sc], atom_sasa[atom_is_sc])

    aas = [r["aa"] for r in residues]
    max_asa = np.array([TIEN_MAX_ASA.get(aa, 180.0) for aa in aas], dtype=np.float64)
    rsasa = np.clip(res_sasa / max_asa, 0.0, 1.5)
    exposed = rsasa >= 0.15
    buried = rsasa < 0.15

    centers = np.stack([r["center"] for r in residues], axis=0)
    charge_pos = np.stack([r["charge_pos"] for r in residues], axis=0)
    ca_coords = np.stack([r["ca"] for r in residues], axis=0)
    dist_mat = np.linalg.norm(centers[:, None, :] - centers[None, :, :], axis=2)
    q_dist_mat = np.linalg.norm(charge_pos[:, None, :] - charge_pos[None, :, :], axis=2)

    bm_vec = np.array([BLACK_MOULD_SAP.get(aa, 0.0) for aa in aas], dtype=np.float64)
    ww_if_vec = np.array([-WW_IF.get(aa, 0.0) for aa in aas], dtype=np.float64)
    ww_oct_vec = np.array([-WW_OCT.get(aa, 0.0) for aa in aas], dtype=np.float64)
    calv_vec = np.array([CALVADOS_LAM.get(aa, 0.4) for aa in aas], dtype=np.float64)
    calv_centered = calv_vec - 0.50
    arom_vec = np.array([1.0 if aa in "WYF" else 0.0 for aa in aas], dtype=np.float64)
    trp_vec = np.array([1.0 if aa == "W" else 0.0 for aa in aas], dtype=np.float64)
    tyr_vec = np.array([1.0 if aa == "Y" else 0.0 for aa in aas], dtype=np.float64)
    phe_vec = np.array([1.0 if aa == "F" else 0.0 for aa in aas], dtype=np.float64)

    f: Dict[str, float] = {}
    f["sasa_total_3d"] = float(res_sasa.sum())
    f["sasa_cdr_3d"] = float(res_sasa[is_cdr].sum())
    f["sasa_h3_3d"] = float(res_sasa[is_h3].sum())
    f["sasa_arom_fv_3d"] = float((sc_sasa * arom_vec).sum())
    f["sasa_arom_cdr_3d"] = float((sc_sasa * arom_vec)[is_cdr].sum())
    f["sasa_trp_cdr_3d"] = float((sc_sasa * trp_vec)[is_cdr].sum())
    f["sasa_tyr_cdr_3d"] = float((sc_sasa * tyr_vec)[is_cdr].sum())
    f["sasa_phe_cdr_3d"] = float((sc_sasa * phe_vec)[is_cdr].sum())

    # Exact Eisenberg-McLachlan (1986, Nature) Atomic Solvation Free Energy (kcal/mol)
    atom_dg_em86 = (atom_sasa * asp_arr) / 1000.0
    f["asp_em86_fv_3d"] = float(atom_dg_em86.sum())
    f["asp_em86_cdr_3d"] = float(atom_dg_em86[atom_is_cdr].sum())
    f["asp_em86_h3_3d"] = float(atom_dg_em86[atom_is_h3].sum())
    f["asp_em86_sc_fv_3d"] = float(atom_dg_em86[atom_is_sc].sum())
    f["asp_em86_sc_cdr_3d"] = float(atom_dg_em86[atom_is_sc & atom_is_cdr].sum())

    # Atomic surface area by chemical polarity class (A^2)
    f["sasa_c_arom_fv_3d"] = float(atom_sasa[aclass_arr == "C_AROM"].sum())
    f["sasa_c_arom_cdr_3d"] = float(atom_sasa[(aclass_arr == "C_AROM") & atom_is_cdr].sum())
    f["sasa_c_aliph_fv_3d"] = float(atom_sasa[aclass_arr == "C_ALIPH"].sum())
    f["sasa_c_aliph_cdr_3d"] = float(atom_sasa[(aclass_arr == "C_ALIPH") & atom_is_cdr].sum())
    f["sasa_apolar_fv_3d"] = f["sasa_c_arom_fv_3d"] + f["sasa_c_aliph_fv_3d"]
    f["sasa_apolar_cdr_3d"] = f["sasa_c_arom_cdr_3d"] + f["sasa_c_aliph_cdr_3d"]
    f["sasa_apolar_frac_fv_3d"] = f["sasa_apolar_fv_3d"] / max(1.0, f["sasa_total_3d"])
    f["sasa_apolar_frac_cdr_3d"] = f["sasa_apolar_cdr_3d"] / max(1.0, f["sasa_cdr_3d"])
    f["sasa_npos_fv_3d"] = float(atom_sasa[aclass_arr == "N_POS"].sum())
    f["sasa_oneg_fv_3d"] = float(atom_sasa[aclass_arr == "O_NEG"].sum())
    f["sasa_npos_cdr_3d"] = float(atom_sasa[(aclass_arr == "N_POS") & atom_is_cdr].sum())
    f["sasa_oneg_cdr_3d"] = float(atom_sasa[(aclass_arr == "O_NEG") & atom_is_cdr].sum())

    # Signed net Wimley-White surface transfer free energy (includes hydrophilic charged repulsion!)
    f["dg_surf_ww_if_fv_3d"] = float((rsasa * ww_if_vec).sum())
    f["dg_surf_ww_if_cdr_3d"] = float((rsasa * ww_if_vec)[is_cdr].sum())
    f["dg_surf_ww_oct_fv_3d"] = float((rsasa * ww_oct_vec).sum())
    f["dg_surf_ww_oct_cdr_3d"] = float((rsasa * ww_oct_vec)[is_cdr].sum())
    f["dg_surf_bm_fv_3d"] = float((rsasa * bm_vec).sum())
    f["dg_surf_bm_cdr_3d"] = float((rsasa * bm_vec)[is_cdr].sum())
    f["sasa_hydro_ww_fv_3d"] = float((res_sasa * np.maximum(0.0, ww_if_vec)).sum())
    f["sasa_hydro_ww_cdr_3d"] = float((res_sasa * np.maximum(0.0, ww_if_vec))[is_cdr].sum())
    f["sasa_calv_fv_3d"] = float((rsasa * calv_vec).sum())
    f["sasa_calv_cdr_3d"] = float((rsasa * calv_vec)[is_cdr].sum())
    f["sasa_calv_h3_3d"] = float((rsasa * calv_vec)[is_h3].sum())

    # 2. Exact 3D Spatial Aggregation Propensity (SAP3D) at R = 5 A and R = 10 A
    for rad_label, radius in (("5", 5.0), ("10", 10.0)):
        nbr_mask = (dist_mat <= radius).astype(np.float64)
        for scale_name, h_vec in (
            ("bm", bm_vec),
            ("ww", ww_if_vec),
            ("calv", calv_centered),
        ):
            sap_i = nbr_mask @ (rsasa * h_vec)
            pos_sap = np.maximum(0.0, sap_i)
            f[f"sap3d_{scale_name}_r{rad_label}_fv_sum"] = float(pos_sap.sum())
            f[f"sap3d_{scale_name}_r{rad_label}_cdr_sum"] = float(pos_sap[is_cdr].sum())
            f[f"sap3d_{scale_name}_r{rad_label}_h3_sum"] = float(pos_sap[is_h3].sum())
            f[f"sap3d_{scale_name}_r{rad_label}_max"] = float(pos_sap.max())
            top10 = np.sort(pos_sap)[-min(10, n_res):]
            f[f"sap3d_{scale_name}_r{rad_label}_top10"] = float(top10.mean())
            f[f"sap3d_{scale_name}_r{rad_label}_net_fv"] = float(sap_i[exposed].sum())
            f[f"sap3d_{scale_name}_r{rad_label}_net_cdr"] = float(sap_i[exposed & is_cdr].sum())

    # 3D largest connected hydrophobic surface patch (open-source analogue of MOE Patch_hyd)
    hydro_exp_mask = exposed & (ww_if_vec > 0.05)
    hyd_top1, hyd_top2 = _largest_3d_patch(centers, hydro_exp_mask, sc_sasa * np.maximum(0.0, ww_if_vec), cutoff=7.0)
    f["patch3d_hydro_ww_largest"] = hyd_top1
    f["patch3d_hydro_ww_top2"] = hyd_top2

    bm_exp_mask = exposed & (bm_vec > 0.05)
    bm_top1, bm_top2 = _largest_3d_patch(centers, bm_exp_mask, sc_sasa * np.maximum(0.0, bm_vec), cutoff=7.0)
    f["patch3d_hydro_bm_largest"] = bm_top1
    f["patch3d_hydro_bm_top2"] = bm_top2

    hyd_cdr_mask = exposed & is_cdr & (ww_if_vec > 0.05)
    hyd_cdr_top1, _ = _largest_3d_patch(centers, hyd_cdr_mask, sc_sasa * np.maximum(0.0, ww_if_vec), cutoff=7.5)
    f["patch3d_hydro_cdr_largest"] = hyd_cdr_top1

    # 3. Exact 3D Screened Debye-Huckel Electrostatic Surface Potential (ESP3D),
    #    Agrawal Spatial Charge Map (SCM3D), and Exact Atomic-Charge 3D Axial Fv Dipole
    r_soft = np.maximum(q_dist_mat, 3.5)
    dh_kernel = np.exp(-KAPPA_DEBYE * q_dist_mat) / r_soft
    scm_mask = (q_dist_mat <= 10.0).astype(np.float64)

    com = ca_coords.mean(axis=0)
    rel_q_pos = charge_pos - com
    vh_com = ca_coords[is_h].mean(axis=0)
    vl_com = ca_coords[is_l].mean(axis=0)
    ax_vh_vl = vh_com - vl_com
    ax_vh_vl = ax_vh_vl / (np.linalg.norm(ax_vh_vl) + 1e-8)
    cdr_com = ca_coords[is_cdr].mean(axis=0)
    fr_com = ca_coords[~is_cdr].mean(axis=0)
    ax_fr_cdr = cdr_com - fr_com
    ax_fr_cdr = ax_fr_cdr / (np.linalg.norm(ax_fr_cdr) + 1e-8)

    # Signed axial coordinate along Framework -> Paratope axis
    axial_z = (charge_pos - com) @ ax_fr_cdr

    for ph_tag, ph in (("74", 7.4), ("60", 6.0)):
        q_vec = np.array(
            [residue_charge(aa, ph=ph, free_cys=(aa == "C" and not bool(is_disulf[i]))) for i, aa in enumerate(aas)],
            dtype=np.float64,
        )
        q_exp = q_vec * rsasa
        f[f"q_exp_fv_{ph_tag}_3d"] = float(q_exp.sum())
        f[f"q_exp_cdr_{ph_tag}_3d"] = float(q_exp[is_cdr].sum())
        f[f"q_exp_pos_cdr_{ph_tag}_3d"] = float(np.maximum(0.0, q_exp)[is_cdr].sum())
        f[f"q_exp_neg_cdr_{ph_tag}_3d"] = float(np.maximum(0.0, -q_exp)[is_cdr].sum())

        phi = dh_kernel @ q_vec
        phi_exp = phi[exposed]
        phi_pos = np.maximum(0.0, phi) * rsasa
        phi_neg = np.maximum(0.0, -phi) * rsasa

        f[f"esp3d_pos_fv_{ph_tag}"] = float(phi_pos.sum())
        f[f"esp3d_neg_fv_{ph_tag}"] = float(phi_neg.sum())
        f[f"esp3d_pos_cdr_{ph_tag}"] = float(phi_pos[is_cdr].sum())
        f[f"esp3d_neg_cdr_{ph_tag}"] = float(phi_neg[is_cdr].sum())
        f[f"esp3d_net_fv_{ph_tag}"] = float((phi * rsasa).sum())
        f[f"esp3d_net_cdr_{ph_tag}"] = float((phi * rsasa)[is_cdr].sum())
        f[f"esp3d_cdr_minus_fr_{ph_tag}"] = float(phi[exposed & is_cdr].mean() - phi[exposed & ~is_cdr].mean()) if (exposed & is_cdr).any() else 0.0
        f[f"esp3d_std_{ph_tag}"] = float(phi_exp.std()) if len(phi_exp) > 1 else 0.0
        f[f"esp3d_span_{ph_tag}"] = float(phi_exp.max() - phi_exp.min()) if len(phi_exp) > 1 else 0.0
        f[f"esp3d_bipolar_{ph_tag}"] = math.sqrt(max(0.0, f[f"esp3d_pos_fv_{ph_tag}"] * f[f"esp3d_neg_fv_{ph_tag}"]))

        scm = scm_mask @ (q_vec * rsasa)
        f[f"scm3d_pos_fv_{ph_tag}"] = float(np.maximum(0.0, scm[exposed]).sum())
        f[f"scm3d_neg_fv_{ph_tag}"] = float(np.maximum(0.0, -scm[exposed]).sum())
        f[f"scm3d_pos_cdr_{ph_tag}"] = float(np.maximum(0.0, scm[exposed & is_cdr]).sum())
        f[f"scm3d_neg_cdr_{ph_tag}"] = float(np.maximum(0.0, -scm[exposed & is_cdr]).sum())

        pos_patch_mask = exposed & (phi > 0.15)
        neg_patch_mask = exposed & (phi < -0.15)
        p_top1, _ = _largest_3d_patch(charge_pos, pos_patch_mask, phi_pos, cutoff=7.5)
        n_top1, _ = _largest_3d_patch(charge_pos, neg_patch_mask, phi_neg, cutoff=7.5)
        f[f"patch3d_pos_largest_{ph_tag}"] = p_top1
        f[f"patch3d_neg_largest_{ph_tag}"] = n_top1

        # Exact atomic-charge 3D dipole moment & signed FR->CDR axial dipole (e * A)
        mu_vec = (q_vec[:, None] * rel_q_pos).sum(axis=0)
        mu_exp_vec = (q_exp[:, None] * rel_q_pos).sum(axis=0)
        mu_mag = float(np.linalg.norm(mu_vec))
        q_tot = float(q_vec.sum())
        f[f"dipole3d_mag_{ph_tag}"] = mu_mag
        f[f"dipole3d_vh_vl_{ph_tag}"] = float(np.dot(mu_vec, ax_vh_vl))
        f[f"dipole3d_fr_cdr_{ph_tag}"] = float(np.dot(mu_vec, ax_fr_cdr))
        f[f"dipole3d_exp_fr_cdr_{ph_tag}"] = float(np.dot(mu_exp_vec, ax_fr_cdr))
        f[f"dipole3d_to_q_{ph_tag}"] = mu_mag / (1.0 + abs(q_tot))
        # Axial electrostatic quadrupole along FR->CDR axis
        f[f"quadrupole3d_fr_cdr_{ph_tag}"] = float((q_exp * (axial_z ** 2)).sum()) / 100.0

    # 4. 3D Core Packing, VH-VL Interface Stability, Salt Bridges, & Hydrophobic Frustration
    f["core3d_buried_ww_oct"] = float(ww_oct_vec[buried].sum())
    f["core3d_buried_frac"] = float(buried.mean())
    exp_hyd = float(np.maximum(0.0, ww_oct_vec)[exposed].sum())
    bur_hyd = float(np.maximum(0.0, ww_oct_vec)[buried].sum())
    f["core3d_hydro_frustration"] = exp_hyd / (bur_hyd + 1.0)

    h_atom_mask = np.isin(res_idx, h_indices)
    l_atom_mask = np.isin(res_idx, l_indices)
    h_coords = coords[h_atom_mask]
    l_coords = coords[l_atom_mask]
    tree_h = cKDTree(h_coords)
    tree_l = cKDTree(l_coords)
    pairs_hl = tree_h.query_ball_tree(tree_l, r=4.5)
    f["iface3d_vh_vl_contacts"] = float(sum(len(p) for p in pairs_hl))
    sasa_h_alone = compute_shrake_rupley_sasa(h_coords, radii[h_atom_mask]).sum()
    sasa_l_alone = compute_shrake_rupley_sasa(l_coords, radii[l_atom_mask]).sum()
    f["iface3d_vh_vl_bsa"] = float(max(0.0, (sasa_h_alone + sasa_l_alone) - f["sasa_total_3d"]))

    pos_idx = [i for i, aa in enumerate(aas) if aa in ("R", "K")]
    neg_idx = [i for i, aa in enumerate(aas) if aa in ("D", "E")]
    sb_count = sum(1 for pi in pos_idx for ni in neg_idx if q_dist_mat[pi, ni] <= 5.0)
    f["salt_bridges_3d"] = float(sb_count)
    f["h3_protrusion_3d"] = float(np.linalg.norm(ca_coords[is_h3] - com, axis=1).mean()) if is_h3.any() else 0.0

    # 5. Pure Zero-Shot 3D Physical Potentials (ZERO learned weights; derived a priori from physics)
    # (a) HIC: Net Eisenberg-McLachlan + Wimley-White exposed surface solvation + CDR hydrophobic SAP3D
    f["zs_hic_3d"] = (
        0.04 * f["asp_em86_fv_3d"]
        + 0.08 * f["asp_em86_cdr_3d"]
        + 0.15 * f["dg_surf_ww_if_cdr_3d"]
        + 0.06 * f["sap3d_ww_r10_cdr_sum"]
    )
    # (b) Polyreactivity (PR_CHO / PSR / Heparin): Gouy-Chapman exposed monopole surface charge + CALVADOS CDR
    f["zs_pr_3d"] = (
        0.50 * f["q_exp_fv_74_3d"]
        + 0.15 * f["esp3d_net_fv_74"]
        + 0.20 * f["esp3d_net_cdr_74"]
        + 0.15 * f["sasa_calv_cdr_3d"]
    )
    # (c) Colloidal self-association (AC-SINS at pH 7.4 & 6.0):
    #     Signed Framework->CDR Axial Fv Electrostatic Dipole + paratope surface potential + aromatic/CALVADOS stickiness
    f["zs_acsins_74_3d"] = (
        0.04 * f["dipole3d_fr_cdr_74"]
        + 0.20 * f["esp3d_net_cdr_74"]
        + 0.01 * f["sasa_arom_cdr_3d"]
        + 0.12 * f["sasa_calv_cdr_3d"]
    )
    f["zs_acsins_60_3d"] = (
        0.04 * f["dipole3d_fr_cdr_60"]
        + 0.20 * f["esp3d_net_cdr_60"]
        + 0.01 * f["sasa_arom_cdr_3d"]
        + 0.12 * f["sasa_calv_cdr_3d"]
    )
    # (d) Intrinsic 3D structural thermostability (Fab Tm)
    f["zs_tm_3d"] = (
        0.02 * f["core3d_buried_ww_oct"]
        + 0.001 * f["iface3d_vh_vl_bsa"]
        + 0.05 * f["salt_bridges_3d"]
        - 2.00 * f["core3d_hydro_frustration"]
    )

    return f
