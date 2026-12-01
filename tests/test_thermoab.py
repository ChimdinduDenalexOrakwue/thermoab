"""Deterministic unit and physical-invariant tests for ThermoAb."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from thermoab.numbering import infer_light_isotype, segment_vh, segment_vl
from thermoab.physics_seq import isoelectric_point, net_charge, score_antibody_seq
from thermoab.scales import CALVADOS_LAM, WW_IF, residue_charge

# Adalimumab Fv (public clinical antibody, IMGT/mAb-DB)
ADALIMUMAB_VH = (
    "EVQLVESGGGLVQPGRSLRLSCAASGFTFDDYAMHWVRQAPGKGLEWVSAITWNSGHIDYADSVEGRFTISRDNAKNSLYLQMNSLRAEDTAVYYCAKVSYLSTASSLDYWGQGTLVTVSS"
)
ADALIMUMAB_VL = (
    "DIQMTQSPSSLSASVGDRVTITCRASQGIRNYLAWYQQKPGKAPKLLIYAASTLQSGVPSRFSGSGSGTDFTLTISSLQPEDVATYYCQRYNRAPYTFGQGTKVEIK"
)
# Belimumab Lambda VL (public clinical antibody)
LAMBDA_VL = (
    "SSELTQDPAVSVALGQTVRITCQGDSLRSYYASWYQQKPGQAPVLVIYGKNNRPSGIPDRFSGSSSGNTASLTITGAQAEDEADYYCNSRDSSGNHLVFGGGTKLTVL"
)


def test_henderson_hasselbalch_monotonicity_and_pi() -> None:
    """Net charge must strictly decrease with pH, and Q(pI) == 0."""
    q55 = net_charge(ADALIMUMAB_VH, ph=5.5, include_termini=True)
    q60 = net_charge(ADALIMUMAB_VH, ph=6.0, include_termini=True)
    q74 = net_charge(ADALIMUMAB_VH, ph=7.4, include_termini=True)
    q90 = net_charge(ADALIMUMAB_VH, ph=9.0, include_termini=True)
    assert q55 > q60 > q74 > q90

    pi = isoelectric_point(ADALIMUMAB_VH, include_termini=True)
    q_at_pi = net_charge(ADALIMUMAB_VH, ph=pi, include_termini=True)
    assert abs(q_at_pi) < 1e-6


def test_calvados_arg_vs_lys_and_wimley_white_aromatics() -> None:
    """Physical scales must preserve Arg >> Lys stickiness and aromatic hydrophobicity."""
    assert CALVADOS_LAM["R"] > 3.5 * CALVADOS_LAM["K"]
    assert CALVADOS_LAM["W"] > CALVADOS_LAM["Y"] > CALVADOS_LAM["F"] > CALVADOS_LAM["D"] > CALVADOS_LAM["E"]
    assert WW_IF["W"] < WW_IF["F"] < WW_IF["Y"] < 0.0 < WW_IF["D"] < WW_IF["E"]
    assert abs(residue_charge("H", ph=6.0) - 0.5) < 1e-9


def test_numbering_anchors_and_isotype() -> None:
    """Pure-Python segmenter must recover conserved Cys23/Trp43/Cys106/J139 anchors."""
    rh = segment_vh(ADALIMUMAB_VH)
    rl = segment_vl(ADALIMUMAB_VL)
    assert ADALIMUMAB_VH[rh.cys23_idx] == "C"
    assert ADALIMUMAB_VH[rh.trp43_idx] == "W"
    assert ADALIMUMAB_VH[rh.cys106_idx] == "C"
    assert ADALIMUMAB_VH[rh.j_anchor_idx : rh.j_anchor_idx + 4] == "WGQG"
    assert rh.cdr3 == "AKVSYLSTASSLDY"
    assert rh.fr1 + rh.cdr1 + rh.fr2 + rh.cdr2 + rh.fr3 + rh.cdr3 + rh.fr4 == ADALIMUMAB_VH

    assert ADALIMUMAB_VL[rl.cys23_idx] == "C"
    assert ADALIMUMAB_VL[rl.trp43_idx] == "W"
    assert ADALIMUMAB_VL[rl.cys106_idx] == "C"
    assert ADALIMUMAB_VL[rl.j_anchor_idx : rl.j_anchor_idx + 4] == "FGQG"
    assert rl.is_lambda is False
    assert infer_light_isotype(LAMBDA_VL) is True


def test_seq_physics_perturbation_invariants() -> None:
    """Mutating CDR-H3 to Arg/Trp must increase polyreactivity & HIC zero-shot potentials;
    mutating CDR-H3 to Asp/Glu must decrease them."""
    base = score_antibody_seq(ADALIMUMAB_VH, ADALIMUMAB_VL)
    vh_sticky = ADALIMUMAB_VH.replace("VSYLSTASSLDY", "WRYWRWWRYWRY")
    vh_anionic = ADALIMUMAB_VH.replace("VSYLSTASSLDY", "DEDEDEDEDEDE")
    sticky = score_antibody_seq(vh_sticky, ADALIMUMAB_VL)
    anionic = score_antibody_seq(vh_anionic, ADALIMUMAB_VL)

    assert sticky["zs_hic_seq"] > base["zs_hic_seq"] > anionic["zs_hic_seq"]
    assert sticky["zs_pr_seq"] > base["zs_pr_seq"] > anionic["zs_pr_seq"]
    assert sticky["zs_acsins_74_seq"] > base["zs_acsins_74_seq"] > anionic["zs_acsins_74_seq"]
    assert sticky["q_cdr_74"] > base["q_cdr_74"] > anionic["q_cdr_74"]
    assert all(math.isfinite(v) for v in base.values())


def test_3d_physics_on_adalimumab_pdb() -> None:
    """3D Shrake-Rupley SASA, ASP, SAP3D, ESP3D, and axial dipole must be finite & physically valid."""
    pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    from thermoab.physics_3d import score_antibody_3d

    pdb_path = ROOT / "data" / "structures" / "abb3_gdpa1" / "adalimumab.pdb"
    if not pdb_path.exists():
        pytest.skip("ABB3 adalimumab PDB not present")
    f3 = score_antibody_3d(pdb_path)
    assert all(math.isfinite(v) for v in f3.values())
    assert 6000.0 < f3["sasa_total_3d"] < 15000.0
    assert 500.0 < f3["iface3d_vh_vl_bsa"] < 3000.0
    assert f3["sap3d_ww_r10_fv_sum"] >= f3["sap3d_ww_r10_cdr_sum"] >= 0.0
    assert f3["esp3d_pos_fv_74"] >= 0.0 and f3["esp3d_neg_fv_74"] >= 0.0


def test_nested_cv_zero_leakage_sanity() -> None:
    """On pure Gaussian noise labels, nested CV must yield Spearman near 0 (zero leakage)."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    pytest.importorskip("sklearn")
    from thermoab.fusion import bootstrap_metrics, nested_cv_physics_gated, paired_bootstrap_test, safe_spearman

    rng = np.random.default_rng(1234)
    n = 100
    X_phys = rng.normal(size=(n, 20))
    X_lm = rng.normal(size=(n, 64))
    y_noise = rng.normal(size=n)
    folds = np.arange(n) % 5

    res = nested_cv_physics_gated(X_phys, [X_lm], y_noise, folds)
    rho = safe_spearman(y_noise, res["oof_gated"])
    assert abs(rho) < 0.30
    bm = bootstrap_metrics(y_noise, res["oof_gated"], n_boot=200, seed=7)
    assert bm["spearman_ci95_lo"] <= bm["spearman"] <= bm["spearman_ci95_hi"]
    pt = paired_bootstrap_test(y_noise, res["oof_gated"], res["oof_lm"], n_boot=200, seed=7)
    assert 0.0 <= pt["p_value_two_sided"] <= 1.0
