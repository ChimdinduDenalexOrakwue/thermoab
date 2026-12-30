# ThermoAb

[![Web App](https://img.shields.io/badge/web-thermoab.dev-C84B31)](https://thermoab.dev)
[![PyPI](https://img.shields.io/pypi/v/thermoab?color=2457C5)](https://pypi.org/project/thermoab/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24727880.svg)](https://doi.org/10.5281/zenodo.24727880)
[![CI](https://github.com/ChimdinduDenalexOrakwue/thermoab/actions/workflows/ci.yml/badge.svg)](https://github.com/ChimdinduDenalexOrakwue/thermoab/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-47505E)](LICENSE)

> **Try it live in your browser (zero install):** **[thermoab.dev](https://thermoab.dev)**.

## What ThermoAb Does

Antibody drugs are tiny Y-shaped proteins. In a dense liquid dose, they must stay spread apart. If an antibody has oily spots or uneven charge at its tip, copies can clump or stick to lab filters. That makes the drug hard to clean, store, and make in a lab.

**ThermoAb** checks these lab risks from sequence and 3D shape. It pairs simple surface physics with antibody AI models in one smooth blend. These scores track lab prep tests, not human trial outcomes.

![ThermoAb 3D Axial Electrostatics & Unseen-Antibody Generalization](docs/figures/thermoab_hero.svg)

---

## Why Pure AI Falls Short

Protein AI tools like **AbLang2**, **ESM-2 650M**, and **AntiBERTa2** learn what looks like a natural antibody. That helps check if a protein folds well. The catch is that most drug-stage antibodies already look natural. Across 480 clinical drugs, raw `AbLang2` scores reach at most `|ρ| ≤ 0.112` on the five core tests in Ginkgo's **GDPa1** panel.

Training AI on lab scores hits a second wall. Drug sets are small—only a few hundred drugs—and share close family traits. Pure AI learns those shortcuts inside one lab, then fails on new families in another lab. Below `90%` global sequence match (Needleman–Wunsch), `AbLang2` drops to **`ρ = +0.0319`** on **Jain 2024 HIC** (`n = 37`) and **`+0.0204`** on **Jetha 2018 HIC** (`n = 97`).

---

## How ThermoAb Works

Building on [**ThermoIDP**](https://github.com/ChimdinduDenalexOrakwue/thermoidp), **ThermoAb** scores 3D surface charge and oiliness before blending with frozen AI models.

1. **Signed 3D Tip-to-Base Charge Dipole:** Each antibody arm has a steady base and six binding loops (`CDRs`) at its tip. Older tools checked only dipole size (`|μ|`), which points the wrong way (`ρ = −0.2024`) on self-clumping (`AC-SINS pH 7.4`). Projecting the 3D charge arrow onto the signed **base → tip axis** captures a clear physical link: a strong positive tip over a neutral or negative base tracks higher clumping risk. That single raw 3D score hits **`ρ = +0.5095`** (`p = 2.17 × 10⁻¹⁷`, `n = 242`) with zero training labels. It beats `12` of `13` official baselines on `AC-SINS`.
2. **Exact Sequence and 3D Surface Physics:** A pure-Python 1D core needs zero extra packages. It splits all six loops (`246/246` exact vs. official AHo), finds exact `pI` (`+0.9777` zero-shot on Jain 2024 `Fab_pI`), and spots oily sites. The optional `numpy` + `scipy` 3D module adds surface area (`SASA`), oily patches (`ASP`, `SAP3D`), and 3D charge fields (`ESP3D`).
3. **Uncertainty-Aware Physics and AI Fusion:** A smooth weight ($g_{\text{phys}} \in [0, 1]$) blends 3D physics with frozen AI (`AbLang2`, `ESM-2 650M`, `AntiBERTa2`). Without being told any biology, it leans on 3D physics for stickiness `HIC` (`77%`) and clumping `AC-SINS` (`67%`). It leans on AI for cell yield `Titer` (`73%`), and uses constant `IgG1/2/4` type for heat stability `Tm2` (`68%`). On low-homology antibodies, Bayesian inverse-variance fusion ($w \propto \sigma^{-2}$) shifts trust per antibody using model uncertainty.

---

## Key Verified Results

Results below come from audited test suites across seven public cohorts ([`results/benchmark_summary.json`](results/benchmark_summary.json)). Each row states its exact setup: zero-shot physics (0 labels), official 5-fold cluster CV, cross-lab reassay, or strict `< 90%` sequence-match transfer. Scores track lab prep assays, not human clinical trials.

- **Zero-Shot 3D Physics Beats All 13 Official Baselines on Clumping:** With **0 training labels**, `ThermoAb-ZS (3D)` hits **`ρ = +0.5518`** (`95% CI [+0.458, +0.636]`, `p = 1.1 × 10⁻²⁰`, AUC `0.7868`) on GDPa1 `AC-SINS_pH7.4` (`n = 242`). That beats all **13** official baselines reporting `AC-SINS`, including trained `ablang2_elastic_net` (`+0.5344`) and commercial 3D `moe_baseline` (`+0.4656`).
- **Top Scores Across 5 Core Lab Tests:** In official 5-fold nested cluster CV on **Full-IgG** GDPa1, blended `ThermoAb-Gate-3D` hits **`0.4938`** 5-test mean `ρ` vs. **`0.3693`** for the top official baseline (`esm2_tap_ridge`). Its 5-test red-flag AUC is **`0.7913`**. On strict **Fv-only** GDPa1, it hits **`0.4561`** mean `ρ` (vs. `0.4004` for `MultiLM`). On **Jain 2017** (`n = 137`, cross-lab reassay), it hits **`0.5191`** across 9 lab tests.
- **Holds Up on Unseen `<90%` Match Drugs Across Labs:** On strict `< 90%` sequence-match transfers, `AbLang2` drops to **`+0.02–0.03`** on stickiness. `ThermoAb` holds **`+0.51–0.69`** across four HIC stickiness transfers and **`+0.6203`** on 3D Jain 2017 clumping. With 3D **ABodyBuilder3** structures and OOD-gating on Jain 2024 (`n = 37`, `< 90%` NW), `Gate3D-OODGate` lifts HIC rank correlation to **`+0.8190`** (vs. `0.1978` for `MultiLM`).
- **Bayesian Inverse-Variance OOD Fusion ($w \propto \sigma^{-2}$):** On low-homology out-of-distribution splits, weighting physics and ML by inverse predictive variance cuts test error beyond fixed-weight blending. It reduces **ThermoAb HIC** OOD RMSE by **`+7.29%`** (`0.2212 → 0.2050`) and **ThermoAb AC-SINS** OOD RMSE by **`+4.01%`** (`7.7463 → 7.4356`). This is part of a 5-benchmark scientific transfer suite averaging **`+15.72%`** OOD RMSE reduction across materials, brain entry, antibodies, and small molecules.

### GDPa1 Benchmark (5-Fold Cluster CV & Zero-Shot)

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
| **`ThermoAb_Gate_3D_FullIgG` (Full-IgG Main)** | 5-fold nested CV | **0.6747** | **0.3112** | 0.2719 | **0.5614** | **0.6498** | **0.4938** | **0.7913** |

### Cross-Lab External Transfer (`< 90%` Global NW Match) & Bayesian OOD Fusion

| External Transfer Test | Protocol / Notes | Test `n` | ESM2-650M | AbLang2 | MultiLM | **ThermoAb-ZS** *(0-label)* | **ThermoAb (Best)** |
|---|---|---:|---:|---:|---:|---:|---:|
| GDPa1 $\to$ **Jain 2024 HIC** | `< 90%` NW transfer (seq / 3D OOD-Gate) | 37 | 0.4825 | **0.0319** | 0.1978 | 0.6081 | **0.6147** *(1D)* / **0.8190** *(3D)* |
| GDPa1 $\to$ **Jetha 2018 HIC** | `< 90%` NW single-scaffold transfer | 97 | 0.3691 | **0.0204** | 0.2600 | 0.4475 | **0.5065** *(Blend 1D; Seq 0.5862)* |
| Jain 2017 $\to$ **GDPa1-disjoint HIC** | `< 90%` NW external transfer (3D) | 105 | 0.1642 | 0.2590 | 0.2569 | 0.3469 | **0.5054** *(Blended 3D)* |
| GDPa1-disjoint $\to$ **Jain 2017 HIC / AC-SINS** | `< 90%` NW external transfer (3D) | 137 | 0.4884 / 0.1971 | 0.3022 / 0.5223 | 0.4223 / 0.4497 | 0.6271 / 0.5795 | **0.6906** / **0.6203** *(Blended 3D)* |
| **Low-Homology OOD RMSE (Bayesian $w \propto \sigma^{-2}$)** | HIC / AC-SINS vs. fixed blend | 49 | — | — | — | 0.2297 / 7.8446 *(Prior)* | **0.2050 (`+7.29%`)** / **7.4356 (`+4.01%`)** |

---

## Technical Details & Honest Limits

<details>
<summary><strong>Lab assay guide (AC-SINS, HIC, PR-CHO, Tm2, Titer)</strong></summary>

- **AC-SINS (Self-clumping at pH 7.4):** Coats gold beads with the antibody and checks if they pull together in water (`Δλ_max`). High shift flags clumping risk in dense doses.
- **HIC (Surface stickiness):** Times how long an antibody clings to an oily lab column. Exposed oily spots (`W`, `Y`, `F`, `I`, `L`) cause longer sticking.
- **PR-CHO (Off-target binding):** Measures stray binding to negatively charged cell membrane bits. Excess positive charge on the binding loops drives this risk.
- **Tm2 (Heat stability):** The melting temperature (`°C`) of the antibody. In full IgG drugs, this depends mainly on the constant `IgG1 / IgG2 / IgG4` tail.
- **Titer (Cell yield):** How much antibody lab cells produce during growth.

</details>

<details>
<summary><strong>Validation details &amp; cohort notes</strong></summary>

- **Zero-leak splits:** All GDPa1 CV scores use the official 5-fold cluster split with nested inner CV for every blend weight and Ridge penalty. Full-IgG `ThermoAb-Gate-3D` hits `0.4938` 5-test mean `ρ` (AUC `0.7913`); Fv-only hits `0.4561` (`+0.0556` over `MultiLM`, `p < 2 × 10⁻⁴`).
- **Selective 3D ablations:** Dropping the 3D axial dipole and `ESP3D` cuts `AC-SINS` by **`−0.1488`** while leaving `HIC` flat (`−0.0021`). Dropping 3D oily surface terms (`ASP` + `SAP3D`) cuts `HIC` by **`−0.0523`** while leaving `AC-SINS` flat (`−0.0025`).
- **Jain 2017 reassay:** Of `137` IgG1 drugs in Jain 2017, `135/137` match GDPa1 Fv chains. Unfitted zero-shot `ThermoAb-ZS (3D)` averages `0.3950` across 9 tests (`n = 133` with 3D; `0.3930` on `n = 137`), while 5-fold CV `ThermoAb-Gate-3D` reaches `0.5191`.
- **Extra zero-shot 1D checks (0 labels):** Jain 2024 `Fab_pI` `ρ = +0.9777` (`n = 43`), `FcRn` pH 6.0 `+0.4310`, Heparin RT `+0.7838` / `+0.7844`, and GDPa1 `HAC` `+0.7687`.

</details>

<details>
<summary><strong>Honest limits (what ThermoAb does not do)</strong></summary>

- **Lab prep vs. clinical trials:** All scores measure lab tests in a dish. They do not predict if a drug passes human clinical trials.
- **Yield (`Titer`) and heat (`Tm2`):** Surface clumping physics alone cannot predict cell yield (`ZS-3D` `−0.1304`) or full-IgG `Tm2`. That is why ThermoAb blends with AI for `Titer` and IgG type for `Tm2`.
- **3D mode needs an Fv PDB file:** Predicted 3D models (such as ABodyBuilder3) unlock the full 3D axial dipole (`~220 ms/Ab`). Without a PDB file, ThermoAb falls back cleanly to its zero-dependency 1D sequence engine.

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

- **Data & receipts:** [`results/benchmark_summary.json`](results/benchmark_summary.json), [`results/dataset_audit.json`](results/dataset_audit.json), and [`results/gdpa1_cv_oof_predictions.csv`](results/gdpa1_cv_oof_predictions.csv).
- **Code & web app:** [`src/thermoab/`](src/thermoab/), [`scripts/`](scripts/), and the interactive web app [`web/`](web/) at **[thermoab.dev](https://thermoab.dev)**.
- **Preprint (PDF + LaTeX bundle):** [DOI: 10.5281/zenodo.24727880](https://doi.org/10.5281/zenodo.24727880).

### Sister Projects
- **[ThermoIDP](https://github.com/ChimdinduDenalexOrakwue/thermoidp)** ([thermoidp.com](https://thermoidp.com) · [DOI: 10.5281/zenodo.24708774](https://doi.org/10.5281/zenodo.24708774)) — Physics-guided scoring for disordered proteins paired with AlphaFold and protein AI.
- **[ThermoRNA](https://github.com/ChimdinduDenalexOrakwue/thermorna)** ([thermorna.com](https://thermorna.com)) — Fast Rust RNA folding and codon design for stable mRNA strands.
- **[OpenADMET-PhysNet](https://github.com/ChimdinduDenalexOrakwue/openadmet-physics)** — Physics-grounded safety and metabolism scoring for small-molecule drugs.

### Citation & License

> Chimdindu Denalex Orakwue (2026). *Signed 3D Axial Electrostatics and Physics-Weighted Language Model Fusion for Therapeutic Antibody Developability*. Zenodo. https://doi.org/10.5281/zenodo.24727880

**Author:** Chimdindu Denalex Orakwue ([ORCID: 0009-0003-9851-042X](https://orcid.org/0009-0003-9851-042X)) · **License:** [MIT](LICENSE).
