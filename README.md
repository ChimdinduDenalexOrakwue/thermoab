# ThermoAb

[![Web App](https://img.shields.io/badge/web-thermoab.dev-C84B31)](https://thermoab.dev)
[![PyPI](https://img.shields.io/pypi/v/thermoab?color=2457C5)](https://pypi.org/project/thermoab/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24727880.svg)](https://doi.org/10.5281/zenodo.24727880)
[![CI](https://github.com/ChimdinduDenalexOrakwue/thermoab/actions/workflows/ci.yml/badge.svg)](https://github.com/ChimdinduDenalexOrakwue/thermoab/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-47505E)](LICENSE)

> **Try it live in your browser (zero install):** **[thermoab.dev](https://thermoab.dev)**

## What ThermoAb Does

Antibody drugs are tiny Y-shaped proteins. In a dense liquid dose, they have to stay spread out. If an antibody has oily patches or uneven charge at its tip, copies can clump or stick to lab filters. That makes the drug hard to clean, store, and make in the lab.

**ThermoAb** checks these lab prep risks from sequence and 3D shape. It pairs simple surface physics with antibody AI models in one smooth blend. These scores track lab prep tests (developability), not clinical trial outcomes.

![ThermoAb 3D Axial Electrostatics & Unseen-Antibody Generalization](docs/figures/thermoab_hero.svg)

---

## Why Pure AI Falls Short

Protein and antibody AI tools—like **AbLang2**, **ESM-2 650M**, and **AntiBERTa2**—learn what looks like a natural antibody. That helps check if a protein folds well. The catch is that most drug-stage antibodies already look natural. Across 480 clinical drugs, raw `AbLang2` scores reach at most `|ρ| ≤ 0.112` on the five core tests in Ginkgo's **GDPa1** panel.

Training AI on lab scores hits a second wall. Drug antibody sets are small—only a few hundred drugs—and share close family traits. Pure AI can learn those family shortcuts inside one lab, then fail on new families in another lab. Below `90%` global sequence match (Needleman–Wunsch), `AbLang2` drops to **`ρ = +0.0319`** on **Jain 2024 HIC** (`n = 37`) and **`+0.0204`** on **Jetha 2018 HIC** (`n = 97`, variants of one parent scaffold).

---

## How ThermoAb Works

Building on [**ThermoIDP**](https://github.com/ChimdinduDenalexOrakwue/thermoidp), **ThermoAb** scores 3D surface charge and oiliness before blending with frozen AI models:

1. **Signed 3D Tip-to-Base Charge Dipole (Proposed Mechanism):** Each antibody arm has a steady base and six target-binding loops (`CDRs`) at its tip. Older tools checked only dipole size (`|μ|`), which points the wrong way (`ρ = −0.2024`) on self-clumping (`AC-SINS pH 7.4`). Projecting the 3D charge arrow onto the signed **base → tip axis** captures a proposed mechanism linked to colloidal self-interaction: a strong positive tip over a neutral or negative base tracks higher clumping risk. That single raw 3D score hits **`ρ = +0.5095`** (`p = 2.17 × 10⁻¹⁷`, `n = 242`) with zero training labels. It beats `12` of `13` official baselines on `AC-SINS` (trailing trained `ablang2_elastic_net` at `+0.5344`).
2. **Exact Sequence + 3D Surface Physics:** A pure-Python 1D core needs zero extra packages. It splits all six loops (`246/246` exact vs. official AHo), finds exact `pI` (`+0.9777` zero-shot on Jain 2024 `Fab_pI`), and spots oily sites. The optional `numpy` + `scipy` 3D module adds surface area (`SASA`), oily patches (`ASP`, `SAP3D`), and 3D charge fields (`ESP3D`).
3. **Automatic Physics-and-AI Blending:** A smooth weight ($g_{\text{phys}} \in [0, 1]$) blends 3D physics with frozen AI (`AbLang2`, `ESM-2 650M`, `AntiBERTa2`)—not a hard pass/fail cutoff. Without being told any biology, it leans on 3D physics for stickiness `HIC` (`77%`) and clumping `AC-SINS` (`67%`). It leans on AI for cell yield `Titer` (`73%`), and uses constant `IgG1/2/4` type for full-antibody heat stability `Tm2` (`68%`).

---

## Key Verified Results

Results below come from four distinct test protocols across seven public cohorts ([`results/benchmark_summary.json`](results/benchmark_summary.json)). Each row states its exact setup: unfitted zero-shot physics (0 training labels), official 5-fold cluster CV (nested inner CV for local trained models), Jain 2017 cross-lab reassay, or strict `< 90%` global Needleman–Wunsch (NW) external transfer (including single-scaffold Jetha 2018). Scores measure lab prep assays, not clinical trial outcomes.

- **Zero-Shot 3D Physics Beats All 13 Official Baselines on Clumping:** With **0 training labels** (unfitted zero-shot), `ThermoAb-ZS (3D)` hits **`ρ = +0.5518`** (`95% CI [+0.458, +0.636]`, `p = 1.1 × 10⁻²⁰`, AUC `0.7868`) on GDPa1 `AC-SINS_pH7.4` (`n = 242`). That beats all **13** official baselines reporting `AC-SINS` (best AI `ablang2_elastic_net` `+0.5344`; commercial 3D `moe_baseline` `+0.4656`). The raw 3D axial dipole alone scores **`+0.5095`** (`12/13`).
- **Top Scores Across 5 Core Lab Tests & Cross-Lab Reassay:** In official 5-fold nested cluster CV on **Full-IgG** GDPa1, blended `ThermoAb-Gate-3D` hits **`0.4938`** 5-test mean `ρ` vs. **`0.3693`** mean `ρ` for the top official baseline (`esm2_tap_ridge`). Separately, its 5-test red-flag AUC is **`0.7913`**. On strict **Fv-only** GDPa1 (5-fold nested CV), it hits **`0.4561`** mean `ρ` (vs. `0.4004` for `MultiLM`). On uniform-IgG1 **Jain 2017** (`n = 137`, cross-lab reassay 5-fold CV on matched sequences), it reaches **`0.5191`** across 9 lab tests.
- **Holds Up on Unseen `<90%` Match Drugs Across Labs:** On strict `< 90%` NW external transfer tests (including single-scaffold Jetha 2018), `AbLang2` drops to **`+0.02–0.03`** on stickiness. `ThermoAb` holds **`+0.51–0.69`** across the four HIC stickiness transfers and **`+0.6203`** on 3D Jain 2017 clumping (`AC-SINS`). Strict `< 90%` NW sequence-only Jain 2024 clumping (`n = 37`) is lower (**`+0.2302`** best).

### GDPa1 Benchmark (5-Fold Cluster CV & Unfitted Zero-Shot)

| Model | Protocol | Stickiness (HIC) | Heat (Tm2) | Yield (Titer) | Off-target (PR_CHO) | Clumping (AC-SINS) | **5-Test Mean `ρ`** | 5-Test AUC |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| *Official `esm2_ridge` (Fv-only)* | Official 5-fold CV | 0.4187 | −0.0996 | 0.2080 | 0.4786 | 0.3724 | 0.2756 | — |
| *Official `ablang2_elastic_net` (Fv-only)* | Official 5-fold CV | 0.4420 | 0.0907 | 0.3269 | 0.3815 | 0.5344 | 0.3551 | — |
| *Official `moe_baseline` (Commercial 3D, Fv-only)* | Official 5-fold CV | 0.6446 | 0.0873 | 0.2237 | 0.3638 | 0.4656 | 0.3570 | — |
| Local `MultiLM_Ensemble` (3 AIs, Fv-only) | 5-fold nested CV | 0.5188 | −0.0040 | 0.3346 | 0.5440 | 0.6089 | 0.4004 | 0.7297 |
| **`ThermoAb_ZS_3D` (0 Training Labels)** | Unfitted zero-shot | 0.5345 | 0.0582 | −0.1304 | 0.4218 | **0.5518** | 0.2872 | 0.6597 |
| **`ThermoAb_Gate_Seq` (Fv-only Blended 1D, 0 PDBs)** | 5-fold nested CV | 0.6024 | 0.0145 | 0.3385 | **0.5865** | 0.6055 | 0.4295 | 0.7450 |
| **`ThermoAb_Gate_3D` (Fv-only Blended 3D)** | 5-fold nested CV | **0.6765** | 0.0230 | **0.3466** | 0.5847 | **0.6496** | **0.4561** | **0.7560** |
| *Official `#1` `esm2_tap_ridge` (Full-IgG)* | Official 5-fold CV | 0.4138 | 0.2455 | 0.2233 | 0.5220 | 0.4416 | 0.3693 | — |
| **`ThermoAb_Gate_3D_FullIgG` (Full-IgG Flagship)** | 5-fold nested CV | **0.6747** | **0.3112** | 0.2719 | **0.5614** | **0.6498** | **0.4938** | **0.7913** |

### Cross-Lab External Transfer (`< 90%` Global NW Match)

Trained models fit on the left cohort and predict on the right cohort; `ThermoAb-ZS` is unfitted zero-shot (0 training labels).

| External Transfer Test | Protocol / Notes | Test `n` | ESM2-650M | AbLang2 | MultiLM | **ThermoAb-ZS** *(0-label)* | **ThermoAb (Seq / Blended)** |
|---|---|---:|---:|---:|---:|---:|---:|
| GDPa1 $\to$ **Jain 2024 HIC** | `< 90%` NW external transfer (seq-only) | 37 | 0.4825 | **0.0319** | 0.1978 | 0.6081 | **0.6147** *(Sequence)* |
| GDPa1 $\to$ **Jetha 2018 HIC** | `< 90%` NW single-scaffold transfer (seq-only) | 97 | 0.3691 | **0.0204** | 0.2600 | 0.4475 | **0.5065** *(Blended 1D; Seq 0.5862)* |
| Jain 2017 $\to$ **GDPa1-disjoint HIC** | `< 90%` NW external transfer (3D) | 105 | 0.1642 | 0.2590 | 0.2569 | 0.3469 | **0.5054** *(Blended 3D)* |
| GDPa1-disjoint $\to$ **Jain 2017 HIC / AC-SINS** | `< 90%` NW external transfer (3D; train `< 90%` NW) | 137 | 0.4884 / 0.1971 | 0.3022 / 0.5223 | 0.4223 / 0.4497 | 0.6271 / 0.5795 | **0.6906** / **0.6203** *(Blended 3D)* |

*Separate cross-lab reassay (matched sequences, not `< 90%` NW):* On Jain 2017 (`n = 137`; `135/137` exact Fv matches to GDPa1), unfitted zero-shot `ThermoAb-ZS (3D)` averages `0.3950` across 9 assays (`n = 133` with 3D; `0.3930` on `n = 137` with 1D fallback), while 5-fold nested CV `ThermoAb-Gate-3D` reaches `0.5191`.

---

## Technical Details & Data Notes

<details>
<summary><strong>Lab assay guide (AC-SINS, HIC, PR-CHO, Tm2, Titer)</strong></summary>

- **AC-SINS (Self-clumping at pH 7.4):** Coats gold nanoparticles with the antibody and checks if they pull together in liquid (measured as plasmon color shift `Δλ_max`). High shift signals colloidal self-interaction risk in concentrated formulations.
- **HIC (Surface stickiness):** Times how long an antibody clings to an oily lab column. Exposed hydrophobic patches (`W`, `Y`, `F`, `I`, `L`) cause longer sticking.
- **PR-CHO (Off-target binding):** Measures unwanted binding to negatively charged cell membrane extracts. Excess positive charge on the binding loops drives this risk.
- **Tm2 (Heat stability):** The unfolding temperature (`°C`) of the antibody. In full IgG antibodies, this depends mainly on the constant `IgG1 / IgG2 / IgG4` (`CH3`) type rather than the tip.
- **Titer (Cell yield):** How much antibody mammalian lab cells secrete during production.

</details>

<details>
<summary><strong>Validation protocol, feature ablation &amp; cohort caveats</strong></summary>

- **Zero-leak cross-validation:** All GDPa1 supervised CV scores use the official 5-fold hierarchical cluster split (`hierarchical_cluster_IgG_isotype_stratified_fold`) with nested inner CV for every blend weight and Ridge penalty, plus exact 5,000-bootstrap 95% confidence intervals and paired two-sided bootstrap p-values. Full-IgG `ThermoAb-Gate-3D` achieves `0.4938` 5-test mean `ρ` (`0.4703` per-fold average, AUC `0.7913`); Fv-only `ThermoAb-Gate-3D` reaches `0.4561` (`+0.0556` over `MultiLM`, `p < 2 × 10⁻⁴`).
- **Official comparator count:** Ginkgo's `abdev-benchmark` logs `17` total baselines (`13` report `AC-SINS`, including `1` random baseline at `−0.0809`). `ThermoAb-ZS (3D)` (`+0.5518`) beats all `13`; the raw unfitted 3D axial dipole (`+0.5095`) beats `12/13` and trails trained `ablang2_elastic_net` (`+0.5344`).
- **Selective 3D feature ablation:** Removing the 3D Axial Dipole + `ESP3D` drops `AC-SINS_pH7.4` by **`−0.1488`** while leaving `HIC` flat (`−0.0021`). Removing 3D oily surface terms (`ASP` + `SAP3D`) drops `HIC` by **`−0.0523`** while leaving `AC-SINS` flat (`−0.0025`).
- **Jain 2017 cross-lab reassay:** Of `137` uniform-IgG1 antibodies in Jain 2017, `135/137` match GDPa1 Fv sequences identically and the `133` matched AntiBodyBuilder3 structures come from an exact Fv sequence join to GDPa1. Thus Jain 2017 tests cross-lab reassay on matched sequences (`ThermoAb-ZS (3D)` 9-test mean `0.3950` on `n = 133`, `0.3930` on `n = 137` with 1D fallback, beating trained 3-AI `MultiLM` CV `0.3828`; `ThermoAb-Gate-3D` reaches `0.5191`, AUC `0.7750`).
- **Strict `< 90%` Needleman–Wunsch transfer:** Global alignment uses `match +1, mismatch −1, gap −2` on concatenated `VH + VL`. All Jain 2017 ↔ GDPa1 transfers remove every GDPa1 antibody at `≥ 90%` identity (`n = 105` disjoint). Jain 2024 has `0/43` exact matches (`n = 37` strict `< 90%` NW; full `n = 43` `HIC` scores `+0.6445` for `ThermoAb-Seq` vs. `+0.0331` for `AbLang2`). Jetha 2018 (`n = 97`) tests variants of one parent scaffold (`max 87.45%` NW identity to GDPa1).
- **Additional zero-shot 1D checks (0 labels):** Jain 2024 `Fab_pI` `ρ = +0.9777` (`n = 43`), `FcRn` pH 6.0 `+0.4310`, Kraft 2020 & Jain 2023 Heparin RT `+0.7838` / `+0.7844`, GDPa1 `HAC` `+0.7687`.
- **Inter-lab experimental ceilings (`n = 135` shared mAbs):** `HIC 0.9679`, `SMAC 0.9116`, `AC-SINS 0.8901`, `PR_CHO vs. PSR 0.6508`, `Titer (CHO vs. HEK) 0.3255`, and `Tm2 vs. Fab_Tm −0.0608`.

</details>

<details>
<summary><strong>Honest limits (what ThermoAb does not do)</strong></summary>

- **Lab prep vs. clinical trials:** All scores measure *in vitro* lab developability assays. They do not predict whether a drug succeeds or stops in human clinical trials.
- **Cell yield (`Titer`) and heat stability (`Tm2`):** Surface clumping physics alone does not predict cell yield (`ZS-3D` `−0.1304` on GDPa1) or full-IgG `Tm2` (set mainly by constant `CH3` IgG type). That is why ThermoAb's blend leans on AI for `Titer` and constant IgG type for `Tm2`.
- **Pure 1D physics vs. blended 1D out-of-distribution:** On sequence-only Jain 2024 transfer (`< 90%` NW, `n = 37`), pure 1D `ThermoAb-Seq` beats `MultiLM` on `6/6` assays and `AbLang2` on `5/6` (`HIC 0.6147`, `Heparin 0.4285`, `AC-SINS 0.2302`, `CIC 0.2039`, `PSR 0.1187`). Blended 1D (`Gate-Seq`) is pulled down when `MultiLM` struggles out of distribution, and `AbLang2` keeps an edge on in vivo `tg32_clearance` (`0.2960` vs. `0.2135`).
- **3D mode needs an Fv PDB file:** Predicted Fv structures (such as AntiBodyBuilder3) unlock the full 3D axial dipole (`~220 ms/Ab` single-core). Without a PDB file, ThermoAb falls back cleanly to its zero-dependency 1D sequence engine.

</details>

---

## Quickstart (Python)

### Install

```bash
# Core 1D sequence engine (pure Python, zero external dependencies)
uv add thermoab

# Optional: 3D atomic surface physics (numpy + scipy) or nested-CV blending
uv add "thermoab[3d]"
uv add "thermoab[ml]"

# Or with pip
pip install thermoab
```

### 6-Line Example

```python
from thermoab import score_antibody_seq, score_antibody_3d

vh = "EVQLVESGGGLVQPGRSLRLSCAASGFTFDDYAMHWVRQAPGKGLEWVSAITWNSGHIDYADSVEGRFTISRDNAKNSLYLQMNSLRAEDTAVYYCAKVSYLSTASSLDYWGQGTLVTVSS"
vl = "DIQMTQSPSSLSASVGDRVTITCRASQGIRNYLAWYQQKPGKAPKLLIYAASTLQSGVPSRFSGSGSGTDFTLTISSLQPEDVATYYCQRYNRAPYTFGQGTKVEIK"
p = score_antibody_seq(vh, vl)
print(f"pI={p['pi_fv']:.2f}  q_CDR(7.4)={p['q_cdr_74']:+.2f}  ZS_HIC={p['zs_hic_seq']:+.3f}  ZS_AC-SINS={p['zs_acsins_74_seq']:+.3f}")

# With an Fv PDB file (optional [3d] extra):
# surf = score_antibody_3d("adalimumab.pdb")
# print(surf["dipole3d_fr_cdr_74"], surf["zs_acsins_74_3d"], surf["zs_hic_3d"])
```

### Verify & Reproduce

```bash
# 1. Pure-stdlib 1D engine & unit tests (no external data needed)
uv run --isolated --no-project --with-editable . --with pytest pytest -v tests/test_thermoab.py

# 2. Public clone verification (clinical sentinels, OOF CV/AUC/bootstrap parity, hygiene)
python verify_thermoab.py --ci
```

---

## Artifacts, Sister Projects & Citation

- **Machine-readable results:** [`results/benchmark_summary.json`](results/benchmark_summary.json), [`results/dataset_audit.json`](results/dataset_audit.json), and [`results/gdpa1_cv_oof_predictions.csv`](results/gdpa1_cv_oof_predictions.csv).
- **Code & web app:** [`src/thermoab/`](src/thermoab/) (`scales.py`, `numbering.py`, `physics_seq.py`, `physics_3d.py`, `fusion.py`), benchmark scripts [`scripts/`](scripts/), and interactive web app [`web/`](web/) powering **[thermoab.dev](https://thermoab.dev)**.
- **Preprint (19 pp, PDF + LaTeX & verification bundle):** [DOI: 10.5281/zenodo.24727880](https://doi.org/10.5281/zenodo.24727880).

### Sister Projects
- **[ThermoIDP](https://github.com/ChimdinduDenalexOrakwue/thermoidp)** ([thermoidp.com](https://thermoidp.com) · [DOI: 10.5281/zenodo.24708774](https://doi.org/10.5281/zenodo.24708774)) — Physics-guided scoring for disordered proteins paired with AlphaFold and protein AI.
- **[ThermoRNA](https://github.com/ChimdinduDenalexOrakwue/thermorna)** ([thermorna.com](https://thermorna.com)) — Fast Rust RNA folding and codon design for stable mRNA strands.
- **[OpenADMET-PhysNet](https://github.com/ChimdinduDenalexOrakwue/openadmet-physics)** — Physics-grounded safety and metabolism scoring for small-molecule drugs.

### Citation & License

> Chimdindu Denalex Orakwue (2026). *Signed 3D Axial Electrostatics and Physics-Weighted Language Model Fusion for Therapeutic Antibody Developability*. Zenodo. https://doi.org/10.5281/zenodo.24727880

**Author:** Chimdindu Denalex Orakwue ([ORCID: 0009-0003-9851-042X](https://orcid.org/0009-0003-9851-042X)) · **License:** [MIT](LICENSE)
