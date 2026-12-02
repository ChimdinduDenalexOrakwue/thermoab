# ThermoAb

[![Web App](https://img.shields.io/badge/web-thermoab.dev-C84B31)](https://thermoab.dev)
[![PyPI](https://img.shields.io/pypi/v/thermoab?color=2457C5)](https://pypi.org/project/thermoab/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24727881.svg)](https://doi.org/10.5281/zenodo.24727881)
[![CI](https://github.com/ChimdinduDenalexOrakwue/thermoab/actions/workflows/ci.yml/badge.svg)](https://github.com/ChimdinduDenalexOrakwue/thermoab/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-47505E)](LICENSE)

> **Try it live in your browser (zero install):** **[thermoab.dev](https://thermoab.dev)**

## The Problem in Plain English

Modern antibody medicines treat everything from cancer to autoimmune disease—but turning a promising lab antibody into a real drug faces a brutal physical bottleneck. To give a patient an effective dose in a single small injection, drugmakers have to pack hundreds of milligrams of antibody into a tiny syringe. If the molecules stick to each other like microscopic Velcro instead of gliding cleanly through water, the liquid turns syrupy, clogs needles, clumps on the shelf, or clears prematurely from the bloodstream. **ThermoAb** predicts whether a candidate antibody will behave cleanly in a syringe or stick to itself—directly from 1D and 3D surface physics, paired with antibody language models through out-of-fold-validated **physics-guided blending**.

![ThermoAb 3D Axial Electrostatics & Unseen-Antibody Generalization](docs/figures/thermoab_hero.svg)

---

## Why This Is Hard (And Where Standard AI Breaks)

Protein and antibody language models—such as **AbLang2**, **ESM-2 650M**, and **AntiBERTa2**—learn what makes an antibody look "evolutionarily natural." That works well for checking whether a sequence folds properly, yet **almost every clinical antibody candidate is already evolutionarily natural**. Tested directly across all 480 unique clinical antibodies, unsupervised `AbLang2-paired` pseudo-log-likelihood scores only `|ρ| ≤ 0.112` across all five core assays in Ginkgo's **GDPa1** clinical antibody panel: hydrophobicity (`HIC −0.030`), polyreactivity (`PR_CHO +0.010`), self-association (`AC-SINS +0.112`), thermal unfolding (`Tm2 +0.022`), and cellular expression (`Titer −0.031`).

Supervised machine learning on top of AI embeddings runs into a second wall: clinical antibody datasets are small (a few hundred molecules), and antibodies share recurring germline families. Pure language models easily memorize family quirks inside a single dataset, then collapse when tested on genuinely unfamiliar antibodies (`< 90%` global variable-domain `Fv` sequence identity) from an independent lab—for example, `AbLang2` drops to **`ρ = −0.0129`** on strict `< 90%` **Jain 2024 HIC** and **`+0.0204`** on **Jetha 2018 HIC**.

---

## How It Works (The Core Breakthrough)

Generalizing the physics-guided paradigm of [**ThermoIDP**](https://github.com/ChimdinduDenalexOrakwue/thermoidp) to folded therapeutic immunoglobulins, **ThermoAb** computes exact surface electrostatics and solvation thermodynamics—and pairs them cleanly with frozen foundation LMs:

1. **The Signed 3D Framework-to-Paratope Axial Fv Dipole ($\vec{\mu}_{7.4} \cdot \hat{u}_{\mathrm{FR}\to\mathrm{CDR}}$, 0 Fitted Parameters):** Every antibody variable region (`Fv`) has a stable framework base and six target-binding loops (`CDRs`, complementarity-determining regions) at the tip. Previous tools measured only the *unsigned magnitude* of an antibody's electric dipole (`|μ|`), which actually correlates in the *wrong direction* (`ρ = −0.2024`) with colloidal self-association (`AC-SINS pH 7.4`)! Projecting the exact atomic-charge 3D dipole onto the **signed Framework → CDR axis** reveals the true physical mechanism: when positive charge builds at the CDR tip relative to the framework base, neighboring antibodies align head-to-tail and stick. That single zero-parameter physical observable alone yields **`ρ = +0.5095`** (`p = 2.17 × 10⁻¹⁷`, `n = 242`).
2. **Exact 1D Sequence + 3D Shrake–Rupley Atomic Surface Biophysics:** A pure-Python zero-dependency 1D engine handles AHo/IMGT CDR segmentation (`246/246` exact vs. official AHo), Henderson–Hasselbalch isoelectric point (`pI`; `ρ = +0.9777` zero-shot on Jain 2024 `Fab_pI`), and sequence patches; the optional `numpy` + `scipy` 3D engine computes Shrake–Rupley solvent-accessible surface area (`SASA`), Eisenberg–McLachlan Atomic Solvation Parameters (ASP), Spatial Aggregation Propensity (`SAP3D`), and Debye–Hückel surface potentials (`ESP3D`).
3. **Nested-CV Physics-Guided Blending ($g_{\text{phys}} \in [0, 1]$):** Rather than a hard pass/fail triage filter, an inner-CV continuous blend weight automatically learns how much weight to give physical chemistry versus frozen foundation LMs (`AbLang2-paired`, `ESM-2 650M`, `AntiBERTa2`). Without being told any biology, the learned blend discovers the exact textbook split between extrinsic surface chemistry and intrinsic cellular biology: on **Fv-only** GDPa1 evaluation, $g_{\text{phys}}$ ranks `HIC` (`0.77`) $>$ `AC-SINS` (`0.67`) $>$ `PR_CHO` (`0.39`) $>$ `Titer` (`0.27`) $>$ `Tm2` (`0.21`), while **Full-IgG** evaluation autonomously routes `Tm2` to constant-domain (`CH3`) isotype physics ($g_{\text{const}} = 0.68$).

---

## Real-World Impact & Key Results

All benchmarks below use strict nested cluster-grouped 5-fold CV, exact 5,000-bootstrap 95% confidence intervals, and `< 90%` global Fv sequence-identity deduplication across seven public clinical cohorts ([`results/benchmark_summary.json`](results/benchmark_summary.json)):

- **Zero-Shot 3D Physics Beats All 17 Official Supervised Baselines on Self-Association:** With **zero developability training labels**, `ThermoAb-ZS-3D` reaches **`ρ = +0.5518`** (`95% CI [+0.458, +0.636]`, `p = 1.1 × 10⁻²⁰`, red-flag ROC-AUC `0.7868`) on GDPa1 `AC-SINS_pH7.4` (`n = 242`)—surpassing every one of the 17 supervised baselines in Ginkgo's official `abdev-benchmark` (`ablang2_elastic_net` `0.5344`, commercial 3D `moe_baseline` `0.4656`, `esm2_tap_ridge` `0.4416`, `esm2_ridge` `0.3724`). On **Jain 2017**, the exact same zero-shot potential achieves **9-assay mean `ρ = 0.3950`** on the matched-PDB cohort (`n = 133`; `0.3930` across all `n = 137` with 1D fallback)—beating supervised 3-LM `MultiLM` CV (`0.3828`) with zero labels!
- **Flagship Accuracy Across GDPa1 & Jain 2017:** Physics-guided blending (`ThermoAb-Gate-3D`) achieves **5-assay mean `ρ = 0.4561`** (`AUC 0.7560`, `+0.0556` over `MultiLM`, `p < 2 × 10⁻⁴`) on strict **Fv-only** GDPa1 evaluation, **5-assay mean `ρ = 0.4938`** (`per-fold avg 0.4703`, `AUC 0.7913`, vs. official `#1` `esm2_tap_ridge` `0.3693`) on **Full-IgG** evaluation, and **9-assay mean `ρ = 0.5191`** (`AUC 0.7750`) on Jain 2017 (`n = 137`).
- **Selective Mechanistic Ablation (Double Dissociation):** Dropping 3D Axial Dipole + `ESP3D` collapses `AC-SINS_pH7.4` by **`−0.1488`** while leaving `HIC` untouched (`−0.0021`), whereas dropping 3D Hydrophobic ASP + `SAP3D` selectively drops `HIC` by **`−0.0523`** while leaving `AC-SINS` untouched (`−0.0025`).

### GDPa1 Official 5-Fold Cluster CV (Fv-Only & Full-IgG)

| Model | HIC | Tm2 | Titer | PR_CHO | AC-SINS pH 7.4 | **5-Assay Mean `ρ`** | 5-Assay AUC |
|---|---:|---:|---:|---:|---:|---:|---:|
| *Official `esm2_ridge` (Fv-only)* | 0.4187 | −0.0996 | 0.2080 | 0.4786 | 0.3724 | 0.2756 | — |
| *Official `ablang2_elastic_net` (Fv-only)* | 0.4420 | 0.0907 | 0.3269 | 0.3815 | 0.5344 | 0.3551 | — |
| *Official `moe_baseline` (Commercial 3D, Fv-only)* | 0.6446 | 0.0873 | 0.2237 | 0.3638 | 0.4656 | 0.3570 | — |
| Local `MultiLM_Ensemble` (3 LMs, Fv-only) | 0.5188 | −0.0040 | 0.3346 | 0.5440 | 0.6089 | 0.4005 | 0.7297 |
| **`ThermoAb_ZS_3D` (0 Training Labels)** | 0.5345 | 0.0582 | −0.1304 | 0.4218 | **0.5518** | 0.2872 | 0.6597 |
| **`ThermoAb_Gate_Seq` (Fv-only Blended 1D, 0 PDBs)** | 0.6024 | 0.0145 | 0.3385 | **0.5865** | 0.6055 | 0.4295 | 0.7450 |
| **`ThermoAb_Gate_3D` (Fv-only Blended 3D Flagship)** | **0.6765** | 0.0230 | **0.3466** | 0.5847 | **0.6496** | **0.4561** | **0.7560** |
| *Official `#1` `esm2_tap_ridge` (Full-IgG)* | 0.4138 | 0.2455 | 0.2233 | 0.5220 | 0.4416 | 0.3693 | — |
| **`ThermoAb_Gate_3D_FullIgG` (Full-IgG Flagship)** | **0.6747** | **0.3112** | 0.2719 | **0.5614** | **0.6498** | **0.4938** | **0.7913** |

### Strict Unseen-Antibody Transfer (`< 90%` Global Fv Sequence Identity)

| External Transfer Benchmark (Zero Same-Family Overlap) | Test `n` | ESM2-650M | AbLang2 | MultiLM | **ThermoAb-ZS** | **ThermoAb (Seq / Blended)** |
|---|---:|---:|---:|---:|---:|---:|
| GDPa1 $\to$ **Jain 2024 HIC** (`< 90%`, Sequence) | 33 | 0.4800 | **−0.0129** | 0.1854 | 0.5141 | **0.5650** *(Sequence)* |
| GDPa1 $\to$ **Jetha 2018 HIC** (`< 90%`, Sequence) | 97 | 0.3691 | **0.0204** | 0.2600 | 0.4475 | **0.5065** *(Blended 1D)* |
| Jain 2017 $\to$ **GDPa1-disjoint HIC** (`< 90%`) | 103 | 0.1418 | 0.2377 | 0.2327 | 0.3377 | **0.4945** *(Blended 3D)* |
| GDPa1-disjoint (`< 90%`) $\to$ **Jain 2017 HIC / AC-SINS** | 137 | 0.4647 / 0.1875 | 0.3067 / 0.5145 | 0.3852 / 0.4318 | **0.6271** / 0.5795 | 0.6110 / **0.6161** *(Blended 3D)* |

> ### What It Does Not Do (Honest Limitations)
> - **Intrinsic cellular expression (`Titer`) and Fab thermal unfolding (`Tm2`):** Pure colloidal surface physics does not predict cellular expression titer (`ZS-3D` `−0.1304` on GDPa1; `+0.0370` on Jain HEK) or full-IgG `Tm2` (dominated by CH3 constant-domain isotype, where inter-lab `Tm2 vs. Fab_Tm` correlation is `−0.0608`). That is why physics-guided blending (`ThermoAb-Gate`) relies on frozen LMs and constant-domain features for `Titer` and `Tm2` while handing surface chemistry to physics.
> - **Structure-free OOD blending vs. pure physics:** On Jain 2024 sequence-only transfer (`n = 33`), pure 1D `ThermoAb-Seq` outperforms `MultiLM` on **6/6** assays (`HIC 0.5650`, `Heparin 0.3925`, `CIC 0.1911`), whereas Blended 1D (`Gate-Seq`) can be slightly diluted when `MultiLM` struggles out of distribution, and `AbLang2` retains an edge on in vivo `tg32_clearance` (`0.3150` vs. `0.2569`).
> - **3D scores require an Fv structure (PDB):** Predicted Fv structures (e.g., AntiBodyBuilder3) unlock the full 3D axial dipole (`~220 ms/Ab` single-core); when a PDB is unavailable, ThermoAb falls back cleanly to its zero-dependency 1D sequence engine.

---

## Try It Yourself (Quickstart)

### Install

```bash
# Recommended: pure-stdlib 1D core with uv (zero external dependencies)
uv add thermoab

# Optional: 3D Shrake-Rupley atomic surface physics (numpy + scipy) or nested-CV ML
uv add "thermoab[3d]"
uv add "thermoab[ml]"

# Or with pip
pip install thermoab
```

### 6-Line Python Example

```python
from thermoab import score_antibody_seq, score_antibody_3d

vh = "EVQLVESGGGLVQPGRSLRLSCAASGFTFDDYAMHWVRQAPGKGLEWVSAITWNSGHIDYADSVEGRFTISRDNAKNSLYLQMNSLRAEDTAVYYCAKVSYLSTASSLDYWGQGTLVTVSS"
vl = "DIQMTQSPSSLSASVGDRVTITCRASQGIRNYLAWYQQKPGKAPKLLIYAASTLQSGVPSRFSGSGSGTDFTLTISSLQPEDVATYYCQRYNRAPYTFGQGTKVEIK"
p = score_antibody_seq(vh, vl)
print(f"pI={p['pi_fv']:.2f}  q_CDR(7.4)={p['q_cdr_74']:+.2f}  ZS_HIC={p['zs_hic_seq']:+.3f}  ZS_AC-SINS={p['zs_acsins_74_seq']:+.3f}")

# With an Fv PDB (optional [3d] extra):
# surf = score_antibody_3d("adalimumab.pdb")
# print(surf["dipole3d_fr_cdr_74"], surf["zs_acsins_74_3d"], surf["zs_hic_3d"])
```

### Verification & Full Reproduction

```bash
# Verify zero-dependency pure-stdlib 1D engine & invariant tests (no external datasets required)
uv run --isolated --no-project --with-editable . --with pytest pytest -v tests/test_thermoab.py
```

---

## Technical Artifacts, Benchmarks & Sister Projects

- **Full machine-readable benchmark artifacts:** [`results/benchmark_summary.json`](results/benchmark_summary.json), [`results/dataset_audit.json`](results/dataset_audit.json), and [`results/gdpa1_cv_oof_predictions.csv`](results/gdpa1_cv_oof_predictions.csv) (including all 9 Jain 2017 assays, all 6 Jain 2024 assays on both `n = 43` and `< 90%` `n = 33`, Kraft 2020 / Jain 2023 Heparin `ρ = +0.784`, and `verify_thermoab.py --ci`).
- **Source modules:** [`src/thermoab/`](src/thermoab/) (`scales.py`, `numbering.py`, `physics_seq.py`, `physics_3d.py`, `fusion.py`), reproducible pipeline [`scripts/`](scripts/), and interactive web app [`web/`](web/) powering **[thermoab.dev](https://thermoab.dev)**.
- **Preprint (17 pp, PDF + LaTeX & verification bundle):** [DOI: 10.5281/zenodo.24727881](https://doi.org/10.5281/zenodo.24727881).

### Sister Projects
- **[ThermoIDP](https://github.com/ChimdinduDenalexOrakwue/thermoidp)** ([thermoidp.com](https://thermoidp.com) · [DOI: 10.5281/zenodo.24708775](https://doi.org/10.5281/zenodo.24708775)) — First-principles disordered-protein clumping & AlphaFold-gated protein AI fusion.
- **[ThermoRNA](https://github.com/ChimdinduDenalexOrakwue/thermorna)** ([thermorna.com](https://thermorna.com)) — Pure-Rust multi-temperature Turner-2004 RNA partition function & synonymous mRNA shelf-life design.
- **[OpenADMET-PhysNet](https://github.com/ChimdinduDenalexOrakwue/openadmet-physics)** — Physics-grounded small-molecule drug safety and metabolism on tautomer-deduplicated benchmarks.

### Citation & License

> Chimdindu Denalex Orakwue (2026). *Signed 3D Axial Electrostatics and Physics-Gated Language Model Fusion for Therapeutic Antibody Developability*. Zenodo. https://doi.org/10.5281/zenodo.24727881

**Author:** Chimdindu Denalex Orakwue ([ORCID: 0009-0003-9851-042X](https://orcid.org/0009-0003-9851-042X)) · **License:** [MIT](LICENSE)
