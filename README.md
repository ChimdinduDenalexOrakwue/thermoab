# ThermoAb: First-Principles Biophysical + Physics-Gated Antibody Developability Engine

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24727881.svg)](https://doi.org/10.5281/zenodo.24727881)
[![CI](https://github.com/ChimdinduDenalexOrakwue/thermoab/actions/workflows/ci.yml/badge.svg)](https://github.com/ChimdinduDenalexOrakwue/thermoab/actions/workflows/ci.yml)
[![Web](https://img.shields.io/badge/web-thermoab.dev-C84B31)](https://thermoab.dev)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-2457C5)](#installation)
[![License: MIT](https://img.shields.io/badge/license-MIT-47505E)](LICENSE)

Interactive browser scorer and benchmark explorer: **[thermoab.dev](https://thermoab.dev)** (source in [`web/`](web/)).

**ThermoAb** generalizes the physics-gated paradigm of [**ThermoIDP**](https://github.com/ChimdinduDenalexOrakwue/thermoidp) ([DOI: 10.5281/zenodo.24708775](https://doi.org/10.5281/zenodo.24708775); see also sibling RNA engine [**ThermoRNA**](https://github.com/ChimdinduDenalexOrakwue/thermorna)) to clinical therapeutic antibodies. It combines exact first-principles biophysical chemistry (1D sequence + CDR-topology physics with zero runtime dependencies, plus exact 3D Shrake-Rupley atomic surface solvation, Spatial Aggregation Propensity, Debye-Hückel electrostatic surface potentials, and **signed 3D Framework-to-Paratope Axial Fv Dipole Moments**) with frozen antibody/protein language models (`AbLang2-paired`, `ESM-2 650M`, `AntiBERTa2`) through a strictly nested-CV **Physics Gate** ($g_{\text{phys}} \in [0, 1]$).

---

## Core Scientific Discoveries

1. **Zero-Shot 3D Axial Fv Dipole Physics Breaks Supervised Deep Learning on Colloidal Self-Association:**
   With **zero developability training labels**, the raw zero-parameter physical observable `dipole3d_fr_cdr_74` — projecting the exact atomic-charge 3D Fv electrostatic dipole $\vec{\mu}(\text{pH }7.4) = \sum_i q_i(\text{pH }7.4)(\vec{r}_i - \vec{r}_{\text{COM}})$ onto the signed **Framework $\to$ CDR paratope axis** ($\hat{u}_{\text{FR}\to\text{CDR}}$) — yields $\rho = +0.5095$ alone, and the zero-shot biophysical potential `ThermoAb-ZS-3D` (0 training labels; fixed *a priori* physical weights) achieves **$\rho = +0.5518$** ($95\%\text{ CI } [+0.458, +0.636]$, $p = 1.1\times 10^{-20}$, red-flag ROC-AUC $= 0.7868$) on **GDPa1 `AC-SINS_pH7.4`** ($n=242$) — surpassing every one of the 17 supervised baselines in the official `abdev-benchmark` (including `ablang2_elastic_net` $0.5344$, commercial `moe_baseline` $0.4656$, `esm2_tap_ridge` $0.4416$, and `esm2_ridge` $0.3724$). On **Jain et al. (2017)**, the exact same zero-shot `ThermoAb-ZS-3D` achieves on the strict matched-PDB cohort ($n=133$) **$\rho = +0.6294$** (AUC $0.8339$) on `HIC`, **$+0.6079$** (AUC $0.8506$) on `SMAC`, **$+0.6004$** (AUC $0.8275$) on `AC-SINS`, **$+0.4742$** on `CSI-BLI`, and **Mean9 $\rho = 0.3950$** (and **Mean9 $\rho = 0.3930$** across all $n=137$ antibodies with unsupervised 1D fallback for the 4 unmatched mAbs — beating supervised 3-LM `MultiLM` CV $0.3828$ with zero developability labels).
2. **Unsupervised Evolutionary Log-Likelihood Fails Zero-Shot on Clinical Developability:**
   Exact single-site masked `AbLang2-paired` pseudo-log-likelihood (`PLL`, computed across all 480 unique clinical antibodies) achieves only $|\rho| \le 0.112$ across all 5 core GDPa1 assays (`HIC` $-0.030$, `PR_CHO` $+0.010$, `AC-SINS_pH7.4` $+0.112$, `Tm2` $+0.022$, `Titer` $-0.031$). Clinical antibodies are already evolutionarily "natural," so extrinsic colloidal bottlenecks require physical surface electrostatics and solvation thermodynamics.
3. **Autonomous Discovery of the Extrinsic vs. Intrinsic Physics Gate ($g_{\text{phys}}$):**
   Strictly inside nested cluster-grouped CV (zero test leakage), the learned gate $g_{\text{phys}}$ autonomously partitions antibody developability into physical regimes:
   - **GDPa1 Track A (Fv-only):** `HIC` ($g_{\text{phys}} = 0.77$) $>$ `AC-SINS_pH7.4` ($0.67$) $>$ `PR_CHO` ($0.39$) $>$ `Titer` ($0.27$) $>$ `Tm2` ($0.21$).
   - **Jain 2017 (uniform IgG1):** `HIC` ($0.95$) $\approx$ `SMAC` ($0.90$) $\approx$ `AC-SINS` ($0.88$) $\approx$ `CSI-BLI` ($0.88$) $\approx$ `BVP_ELISA` ($0.87$) $>$ `CIC` ($0.81$) $>$ `PSR` ($0.76$) $\gg$ `HEK_Titer` ($0.14$) $>$ `Fab_Tm` ($0.07$).
   - **GDPa1 Track B (Full-IgG with official `hc_subtype`/`lc_subtype`):** A 3-way block gate autonomously assigns `Tm2` to **Constant-Domain CH3 isotype physics** ($g_{\text{const}} = 0.68$, explaining why Fv-only models fail on full-IgG `Tm2` while the logged `Isotype_Only_Ridge` constant-domain baseline alone achieves $\rho = +0.3284$ on `Tm2` [raw `is_igg1` indicator $+0.4433$], and uniform-IgG1 Jain `Fab_Tm` reaches $\rho = +0.4176$).
4. **Massive Out-of-Distribution Generalization Under Strict Cross-Dataset Transfer:**
   When transferring across independent labs with strict `< 90%` global Fv sequence-identity deduplication (`Jain 2017 -> GDPa1-disjoint`, `GDPa1-disjoint -> Jain 2017`, `GDPa1 -> Jain 2024`, `GDPa1 -> Jetha 2019`), pure antibody LMs suffer severe OOD collapse on hydrophobicity and surface assays (e.g., `AbLang2` drops to $\rho = +0.0204$ on Jetha 2019 HIC and $-0.0129$ on strict `< 90%` Jain 2024 HIC), while `ThermoAb` maintains $+0.49\text{--}0.64$ across unseen clinical germlines.

---

## Benchmarks & Verified Results

All results below are strictly zero-leakage (5-fold official `hierarchical_cluster_IgG_isotype_stratified_fold` CV with nested inner CV for all hyperparameters and gate weights; exact 5,000-bootstrap 95% CIs and paired two-sided bootstrap p-values). Full machine-readable artifacts live in [results/benchmark_summary.json](results/benchmark_summary.json), [results/dataset_audit.json](results/dataset_audit.json), and [results/gdpa1_cv_oof_predictions.csv](results/gdpa1_cv_oof_predictions.csv).

### 1. GDPa1 Official 5-Fold Hierarchical-Cluster CV — Track A (Strict Fv-Only, Zero Isotype Metadata)

| Model (Strict Fv-Only) | HIC | Tm2 | Titer | PR_CHO | AC-SINS pH 7.4 | **Mean5 $\rho$** | Mean5 AUC | Paired $\Delta\text{Mean5}$ vs Gate-3D ($p$) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| *Official `tap_linear`* | 0.2314 | -0.1454 | 0.0267 | 0.0700 | 0.2743 | 0.0914 | — | — |
| *Official `onehot_ridge`* | 0.2201 | 0.0328 | 0.1930 | 0.2548 | 0.2074 | 0.1816 | — | — |
| *Official `deepsp_ridge`* | 0.5322 | 0.0289 | 0.0950 | 0.3388 | 0.3524 | 0.2695 | — | — |
| *Official `esm2_ridge`* | 0.4187 | -0.0996 | 0.2080 | 0.4786 | 0.3724 | 0.2756 | — | — |
| *Official `saprot_vh_vl`* | 0.3640 | -0.0985 | 0.2852 | 0.5031 | 0.3609 | 0.2829 | — | — |
| *Official `ablang2_elastic_net`* | 0.4420 | 0.0907 | 0.3269 | 0.3815 | 0.5344 | 0.3551 | — | — |
| *Official `moe_baseline` (commercial 3D)* | 0.6446 | 0.0873 | 0.2237 | 0.3638 | 0.4656 | 0.3570 | — | — |
| Local `OneHot_Ridge` | 0.1598 | 0.0301 | 0.1544 | 0.3414 | 0.2642 | 0.1900 | — | +0.2661 ($p < 2\times 10^{-4}$) |
| Local `TAP5_Ridge` | 0.4952 | -0.0758 | -0.1104 | 0.2962 | 0.3317 | 0.1874 | — | +0.2687 ($p < 2\times 10^{-4}$) |
| Local `AntiBERTa2_Ridge` | 0.2414 | -0.0009 | 0.2073 | 0.3076 | 0.5327 | 0.2576 | 0.6440 | +0.1984 ($p < 2\times 10^{-4}$) |
| Local `ESM2_650M_Ridge` | 0.4452 | -0.1670 | **0.3546** | 0.5001 | 0.3365 | 0.2939 | 0.6689 | +0.1622 ($p < 2\times 10^{-4}$) |
| Local `AbLang2_Ridge` | 0.4799 | 0.0419 | 0.2550 | 0.4758 | 0.5634 | 0.3632 | 0.7008 | +0.0928 ($p < 2\times 10^{-4}$) |
| Local `MultiLM_Ensemble` (3 LMs) | 0.5188 | -0.0040 | 0.3346 | 0.5440 | 0.6089 | 0.4005 | 0.7297 | +0.0556 ($p < 2\times 10^{-4}$) |
| **`ThermoAb_ZS_3D` (0 labels)** | 0.5345 | **0.0582** | -0.1304 | 0.4218 | 0.5518 | 0.2872 | 0.6597 | — |
| **`ThermoAb_3D_Ridge` (0 LMs)** | 0.6614 | 0.0310 | 0.2153 | 0.4132 | 0.5512 | 0.3744 | 0.7067 | +0.0817 ($p = 0.0004$) |
| **`ThermoAb_Gate_Seq` (0 PDBs)** | 0.6024 | 0.0145 | 0.3385 | **0.5865** | 0.6055 | 0.4295 | 0.7450 | — |
| **`ThermoAb_Gate_3D` (Flagship)** | **0.6765** | 0.0230 | 0.3466 | 0.5847 | **0.6496** | **0.4561** | **0.7560** | — |

`ThermoAb_Gate_3D` 5,000-bootstrap 95% CIs & Clinical Red-Flag ROC-AUCs on GDPa1 (Track A):
- **HIC**: $\rho = +0.6765\ [+0.595, +0.744]$, Pearson $r = +0.6465$, Red-Flag ROC-AUC $= \mathbf{0.8868}$ (vs `MultiLM` $\Delta\rho = +0.158, p < 2\times 10^{-4}$).
- **AC-SINS pH 7.4**: $\rho = +0.6496\ [+0.562, +0.721]$, Pearson $r = +0.6189$, Red-Flag ROC-AUC ($>10\text{ nm}$) $= \mathbf{0.8569}$.
- **PR_CHO**: $\rho = +0.5847\ [+0.484, +0.670]$, Pearson $r = +0.5683$, Red-Flag ROC-AUC $= \mathbf{0.8121}$.
- **Titer**: $\rho = +0.3466\ [+0.222, +0.463]$, Pearson $r = +0.3841$, Red-Flag ROC-AUC $= 0.7176$ (above inter-lab CHO-vs-HEK experimental correlation $+0.3255$).

### 2. GDPa1 Official 5-Fold CV — Track B (Full-IgG with Official `hc_subtype`/`lc_subtype`, Exact Contract of Official #1 `esm2_tap_ridge`)

| Model (Full-IgG + Isotype Physics) | HIC | Tm2 | Titer | PR_CHO | AC-SINS pH 7.4 | **Mean5 $\rho$** | FoldAvg | Mean5 AUC | Paired $\Delta\text{Mean5}$ vs Gate-3D-IgG ($p$) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| *Official #1 `esm2_tap_ridge`* | 0.4138 | 0.2455 | 0.2233 | 0.5220 | 0.4416 | 0.3693 | — | — | — |
| `Isotype_Only_Ridge` (9 constant features) | 0.2270 | 0.3284 | 0.2158 | 0.2956 | 0.4225 | 0.2979 | 0.3165 | — | — |
| `ESM2_650M_FullIgG` (block isotype) | 0.4421 | 0.3224 | **0.3186** | 0.5398 | 0.4560 | 0.4158 | 0.3872 | — | +0.0780 ($p < 2\times 10^{-4}$) |
| `AbLang2_FullIgG` (block isotype) | 0.4700 | 0.3248 | 0.2836 | 0.5221 | 0.5771 | 0.4355 | 0.4289 | — | +0.0583 ($p = 0.0028$) |
| `MultiLM_FullIgG` (block isotype) | 0.5128 | 0.3217 | 0.2614 | 0.5394 | 0.5977 | 0.4466 | 0.4325 | 0.7615 | +0.0472 ($p = 0.0004$) |
| **`ThermoAb_3D_FullIgG` (0 LMs)** | 0.6722 | **0.3418** | 0.2267 | 0.4685 | 0.6241 | 0.4667 | 0.4362 | 0.7767 | +0.0271 ($p = 0.0612$) |
| **`ThermoAb_Gate_3D_FullIgG`** | **0.6747** | 0.3112 | 0.2719 | **0.5614** | **0.6498** | **0.4938** | **0.4703** | **0.7913** | — |

### 3. Jain et al. (2017) Uniform-IgG1 9-Assay 5-Fold Cluster CV ($n=137$)

| Assay (Jain 2017) | ESM2-650M | AbLang2 | MultiLM | **ZS-3D (0 labels)** | **Gate-Seq (0 PDBs)** | **Gate-3D** | Gate-3D AUC | Learned $g_{\text{phys}}$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| HIC | 0.2816 | 0.3276 | 0.3542 | 0.6271 | 0.4700 | **0.6653** | 0.8443 | 0.95 |
| SMAC | 0.2918 | 0.3028 | 0.3293 | 0.6058 | 0.4861 | **0.6868** | 0.8339 | 0.90 |
| AC-SINS | 0.2740 | 0.4077 | 0.4615 | 0.5795 | 0.4633 | **0.5944** | 0.8018 | 0.88 |
| CSI-BLI | 0.0133 | 0.0888 | 0.1602 | **0.4567** | 0.2901 | 0.4088 | 0.7093 | 0.88 |
| PSR | 0.2354 | 0.2896 | 0.3953 | **0.4190** | 0.4063 | 0.3800 | 0.7826 | 0.76 |
| CIC | 0.3777 | 0.4534 | 0.5366 | 0.3681 | 0.5779 | **0.6783** | 0.8278 | 0.81 |
| BVP_ELISA | 0.1873 | 0.3168 | 0.3197 | 0.2905 | 0.3513 | **0.3680** | 0.7213 | 0.87 |
| Fab_Tm | 0.2767 | 0.4133 | 0.4169 | 0.1531 | **0.4176** | 0.4106 | 0.7159 | 0.07 |
| HEK_Titer | 0.3755 | 0.4343 | 0.4717 | 0.0370 | 0.4604 | **0.4794** | 0.7382 | 0.14 |
| **Mean9 $\rho$** | 0.2570 | 0.3371 | 0.3828 | 0.3930 | 0.4359 | **0.5191** | **0.7750** | — |

*(Note: `ZS-3D` column in Table 3 uses unsupervised 1D fallback for the 4/137 Jain 2017 mAbs lacking ABB3 PDBs, giving Mean9 $0.3930$; on the strict matched-PDB $n=133$ subset, Mean9 is $0.3950$.)*

### 4. Cross-Dataset External Transfer (Strict `< 90%` Fv Identity & Full Zero-Exact-Overlap Cohorts)

Dataset audit ([results/dataset_audit.json](results/dataset_audit.json)) established that 135/137 Jain 2017 clinical antibodies overlap GDPa1; all Jain 2017 $\leftrightarrow$ GDPa1 transfers strictly exclude every antibody with $\ge 90\%$ global Fv sequence identity (`n=103` disjoint GDPa1). For Jain 2024 (`n=43`, `0/43` exact and `< 95%` Fv id to GDPa1; `10/43` between `90.0%` and `94.8%`), we report **all 6 evaluated assays** transparently on BOTH the full cohort (`n=43`) and the strict `< 90%` Fv-identity subset (`n=33`). Jetha 2019 (`n=97`) has `0/97` antibodies $\ge 90\%$ Fv identity to GDPa1.

#### 4A. Jain 2017 $\leftrightarrow$ GDPa1-Disjoint (`< 90%` Global Fv Identity) & Jetha 2019 HIC

| Transfer Direction & Assay Pair | Test $n$ | ESM2-650M | AbLang2 | MultiLM | **ThermoAb-ZS** | **Gate-Seq** | **Gate-3D** |
|---|---:|---:|---:|---:|---:|---:|---:|
| Jain 2017 $\to$ GDPa1-disjoint (`<90%`): `HIC -> HIC` | 103 | 0.1418 | 0.2377 | 0.2327 | 0.3377 | 0.4104 | **0.4945** |
| Jain 2017 $\to$ GDPa1-disjoint (`<90%`): `ACSINS -> AC-SINS_pH7.4` | 103 | 0.3337 | 0.5794 | 0.5459 | 0.5037 | **0.6160** | 0.5982 |
| Jain 2017 $\to$ GDPa1-disjoint (`<90%`): `PSR -> PR_CHO` | 83 | 0.4224 | 0.3955 | 0.4646 | 0.4160 | 0.4675 | **0.5129** |
| Jain 2017 $\to$ GDPa1-disjoint (`<90%`): `HEK_Titer -> Titer` | 102 | **0.4121** | 0.2801 | 0.3789 | -0.1941 | 0.4013 | 0.3791 |
| GDPa1-disjoint (`<90%`) $\to$ Jain 2017: `HIC -> HIC` | 137 | 0.4647 | 0.3067 | 0.3852 | **0.6271** | 0.5214 | 0.6110 |
| GDPa1-disjoint (`<90%`) $\to$ Jain 2017: `HIC -> SMAC` | 137 | 0.4636 | 0.3261 | 0.3969 | 0.6058 | 0.5215 | **0.6224** |
| GDPa1-disjoint (`<90%`) $\to$ Jain 2017: `AC-SINS -> ACSINS` | 137 | 0.1875 | 0.5145 | 0.4318 | 0.5795 | 0.4743 | **0.6161** |
| GDPa1-disjoint (`<90%`) $\to$ Jain 2017: `AC-SINS -> CSI_BLI` | 137 | 0.2049 | 0.4326 | 0.3889 | 0.4567 | 0.4095 | **0.5062** |
| GDPa1-disjoint (`<90%`) $\to$ Jain 2017: `PR_CHO -> PSR` | 137 | 0.1460 | 0.3022 | 0.1859 | **0.4190** | 0.3066 | 0.3337 |
| GDPa1-disjoint (`<90%`) $\to$ Jain 2017: `PR_CHO -> CIC` | 137 | 0.0997 | 0.2597 | 0.1381 | **0.3681** | 0.2328 | 0.2209 |
| GDPa1-disjoint (`<90%`) $\to$ Jain 2017: `PR_CHO -> BVP_ELISA` | 137 | 0.1462 | 0.2029 | 0.2015 | 0.2905 | 0.2943 | **0.3062** |
| GDPa1-disjoint (`<90%`) $\to$ Jain 2017: `PR_CHO -> ELISA` | 137 | 0.0333 | 0.1883 | 0.0929 | **0.3009** | 0.2118 | 0.2179 |
| GDPa1-disjoint (`<90%`) $\to$ Jain 2017: `Titer -> HEK_Titer` | 137 | 0.0658 | **0.2134** | 0.1626 | 0.0370 | 0.2004 | 0.2024 |
| GDPa1 $\to$ Jetha 2019 (`<90%`, Seq-Only): `HIC -> HIC` | 97 | 0.3691 | 0.0204 | 0.2600 | 0.4475 | **0.5065** | — |

#### 4B. GDPa1 $\to$ Jain 2024 (All 6 Evaluated Assays, Sequence-Only — Both Full `n=43` [0% Exact, `<95%`] and Strict `<90%` `n=33`)

| Jain 2024 Transfer (Seq-Only) | Cohort ($n$) | ESM2-650M | AbLang2 | MultiLM | **ZS-Seq** | **ThermoAb-Seq** | **Gate-Seq** |
|---|---:|---:|---:|---:|---:|---:|---:|
| `HIC -> HIC` | Full (`0%` exact, 43) | 0.4484 | 0.0331 | 0.2013 | 0.5791 | **0.6445** | 0.4911 |
| `HIC -> HIC` | Strict `<90%` (33) | 0.4800 | -0.0129 | 0.1854 | 0.5141 | **0.5650** | 0.4597 |
| `AC-SINS_pH7.4 -> ACSINS` | Full (`0%` exact, 43) | 0.1343 | 0.3140 | 0.2070 | 0.2959 | **0.3544** | 0.2216 |
| `AC-SINS_pH7.4 -> ACSINS` | Strict `<90%` (33) | -0.0163 | **0.2198** | 0.1139 | 0.1455 | 0.2104 | 0.1489 |
| `PR_CHO -> PSR` | Full (`0%` exact, 43) | 0.0467 | 0.2345 | 0.0916 | 0.1788 | **0.2420** | 0.1324 |
| `PR_CHO -> PSR` | Strict `<90%` (33) | -0.0163 | **0.1361** | 0.0132 | 0.0597 | 0.1202 | 0.0411 |
| `PR_CHO -> Heparin_RT` | Full (`0%` exact, 43) | 0.1417 | 0.2740 | 0.1791 | 0.3466 | **0.4120** | 0.2386 |
| `PR_CHO -> Heparin_RT` | Strict `<90%` (33) | 0.1990 | 0.3090 | 0.2319 | 0.2491 | **0.3925** | 0.2787 |
| `PR_CHO -> CIC` | Full (`0%` exact, 43) | 0.0079 | 0.1135 | 0.0413 | **0.2931** | 0.2897 | 0.0837 |
| `PR_CHO -> CIC` | Strict `<90%` (33) | -0.0062 | 0.1701 | 0.0569 | 0.1753 | **0.1911** | 0.0856 |
| `PR_CHO -> tg32_clearance` | Full (`0%` exact, 43) | 0.1265 | **0.3944** | 0.2304 | 0.1982 | 0.3026 | 0.2718 |
| `PR_CHO -> tg32_clearance` | Strict `<90%` (33) | 0.0554 | **0.3150** | 0.1787 | 0.1561 | 0.2569 | 0.2190 |

*(Notice that on out-of-distribution Jain 2024 sequence-only transfer, pure 1D `ThermoAb-Seq` outperforms `MultiLM` and `ESM2-650M` on **6/6** assays across both `n=43` and `n=33`, wins **5/6** over `AbLang2` on `n=43`, and wins **3/6** on strict `<90%` `n=33`, whereas `Gate-Seq` is slightly diluted by `MultiLM`'s weaker OOD polyreactivity/HIC predictions.)*

Additional pure zero-shot 1D physical validations (0 training labels):
- **Jain 2024 `Fab_pI`** ($n=43$): raw zero-parameter Henderson-Hasselbalch `pi_fv` $\rho = \mathbf{+0.9777}\ [+0.945, +0.990]$.
- **Jain 2024 `FcRn` (endosomal pH 6.0)** ($n=43$): `q_fv_60` $\rho = \mathbf{+0.4310}\ [+0.143, +0.666]$.
- **Kraft 2019 `Heparin RT`** ($n=128$) & **Jain 2023 `Heparin RT`** ($n=130$): `q_fv_74` $\rho = \mathbf{+0.7838}$ and $\mathbf{+0.7844}$; **GDPa1 `HAC`** ($n=94$): `zs_pr_3d` $\rho = \mathbf{+0.7687}$.

### 5. Mechanistic 3D Biophysical Ablation on GDPa1 (Pure Physics Expert, 0 LMs)

| Ablation Variant (GDPa1 5-Fold CV) | Features | HIC | PR_CHO | AC-SINS pH 7.4 | Mean3 Colloidal |
|---|---:|---:|---:|---:|---:|
| Full `ThermoAb-3D` | 232 | **0.6614** | 0.4132 | **0.5512** | 0.5419 |
| Drop 3D Axial Dipole & ESP3D (`No_3D_Axial_Dipole_and_ESP3D`) | 186 | 0.6593 | 0.3941 | **0.4024 (-0.1488)** | 0.4853 |
| Drop 3D Hydrophobic ASP & SAP3D (`No_3D_Hydro_ASP_and_SAP3D`) | 182 | **0.6091 (-0.0523)** | 0.4448 | 0.5487 | 0.5342 |
| Drop All 3D Geometry (`No_3D_Geometry`, 1D Seq Only) | 117 | **0.5599 (-0.1015)** | 0.3935 | **0.3625 (-0.1887)** | **0.4386 (-0.1033)** |
| Drop CALVADOS-2 Stickiness (`No_CALVADOS2_Stickiness`) | 217 | 0.6596 | 0.4241 | 0.5554 | 0.5464 |

Removing the 3D Axial Fv Dipole & Debye-Hückel surface electrostatics collapses `AC-SINS_pH7.4` by **$-0.1488$** while leaving `HIC` unchanged ($-0.0021$), whereas removing 3D Eisenberg-McLachlan ASP & SAP3D selectively drops `HIC` by **$-0.0523$** while leaving `AC-SINS` unchanged ($-0.0025$). Note that in the supervised 3D Ridge model, CALVADOS-2 is largely spanned by Wimley-White + Black-Mould + Arg/aromatic 3D surface areas, whereas it provides strong zero-shot Arg-vs-Lys asymmetry in 1D.

---

## Architecture & Repository Layout

```text
thermoab/
├── pyproject.toml                     # Zero-dep 1D core + optional [3d], [ml], [lm], [dev] extras
├── verify_thermoab.py                 # Standalone zero-trust independent verification script
├── src/thermoab/
│   ├── scales.py                      # Published 1964-2023 constants (Bondi, E&M86 ASP, WW, BM, CALVADOS-2, Tien, pKa)
│   ├── numbering.py                   # Pure-Python AHo/IMGT CDR segmenter (246/246 exact vs official AHo, 0 deps)
│   ├── physics_seq.py                 # 1D Henderson-Hasselbalch, pI, SCD/kappa, CALVADOS/WW/BM patches, zero-shot potentials
│   ├── physics_3d.py                  # Vectorized Shrake-Rupley SASA, E&M86 ASP, SAP3D, ESP3D, SCM3D, Axial 3D Fv Dipole
│   └── fusion.py                      # Strict nested-CV dual-SVD ThermoAb-Gate + vectorized 5,000-bootstrap CIs & p-values
├── scripts/
│   ├── audit_datasets.py              # Dataset counts, inter-lab experimental ceilings, & sequence-identity overlap audit
│   ├── compute_physics_features.py    # Batch 1D & 3D physical feature extraction across all public cohorts
│   ├── extract_lm_embeddings.py       # Local MPS/CUDA extraction for ESM-2 650M, AbLang2, exact masked AbLang2 PLL, AntiBERTa2
│   └── run_benchmarks.py              # Full reproducible zero-shot, 5-fold CV, Jain 2017 CV, ablation, & transfer runner
├── tests/
│   └── test_thermoab.py               # Physical-invariant, numbering, 3D SASA, and zero-leakage unit tests
└── results/
    ├── dataset_audit.json             # Exact dataset counts, overlap matrices, and inter-lab ceilings
    ├── benchmark_summary.json         # Complete metrics, 5,000-bootstrap 95% CIs, paired p-values, gates, ablations
    └── gdpa1_cv_oof_predictions.csv   # Exact out-of-fold predictions for independent re-verification
```

---

## Quickstart & Reproducibility

### Installation

```bash
# Pure-stdlib 1D biophysical engine (zero external runtime dependencies, Python >= 3.9)
uv pip install "git+https://github.com/ChimdinduDenalexOrakwue/thermoab"

# Optional extras for 3D Shrake-Rupley surface physics, nested-CV fusion, or LM extraction
uv pip install "thermoab[3d] @ git+https://github.com/ChimdinduDenalexOrakwue/thermoab"
uv pip install "thermoab[ml] @ git+https://github.com/ChimdinduDenalexOrakwue/thermoab"
```

### Pure-Stdlib 1D Biophysical Scoring (Zero External Dependencies)

```python
from thermoab import score_antibody_seq

vh = "EVQLVESGGGLVQPGRSLRLSCAASGFTFDDYAMHWVRQAPGKGLEWVSAITWNSGHIDYADSVEGRFTISRDNAKNSLYLQMNSLRAEDTAVYYCAKVSYLSTASSLDYWGQGTLVTVSS"
vl = "DIQMTQSPSSLSASVGDRVTITCRASQGIRNYLAWYQQKPGKAPKLLIYAASTLQSGVPSRFSGSGSGTDFTLTISSLQPEDVATYYCQRYNRAPYTFGQGTKVEIK"
profile = score_antibody_seq(vh, vl)
print(profile["pi_fv"], profile["q_cdr_74"], profile["zs_hic_seq"], profile["zs_acsins_74_seq"])
```

### 3D Atomic Surface Physics (`numpy` + `scipy` only, `~220 ms/Ab` single-core / `~31 ms/Ab` 8-core batch)

```python
from thermoab import score_antibody_3d

surf = score_antibody_3d("data/structures/abb3_gdpa1/adalimumab.pdb")
print(surf["dipole3d_fr_cdr_74"], surf["asp_em86_cdr_3d"], surf["zs_acsins_74_3d"], surf["zs_hic_3d"])
```

### Independent Zero-Trust Verification & Raw Dataset Reproduction

Lightweight verified benchmark outputs live directly in `results/` (`dataset_audit.json`, `benchmark_summary.json`, `gdpa1_cv_oof_predictions.csv`). To keep the repository fast and lean, large raw public CSVs, AntiBodyBuilder3 PDB archives, and frozen LM `.npz` embedding caches are excluded from Git.

```bash
# 1. Verify zero-dependency pure-stdlib 1D engine + unit test suite (runs without external datasets)
uv run --isolated --no-project --with-editable . --with pytest pytest -v tests/test_thermoab.py

# 2. (Optional) To run verify_thermoab.py or regenerate all benchmarks end-to-end,
#    place the public raw datasets from:
#      - GDPa1 CSV, official evals, & 244 ABB3 PDBs: https://github.com/ginkgobioworks/abdev-benchmark
#        -> data/raw/GDPa1_v1.2_20250814.csv, data/raw/abdev_official_eval/, data/structures/abb3_gdpa1/*.pdb
#      - FLAb clinical cohorts (Jain 2017/2023/2024, Kraft 2019, Jetha 2019, Garbinski 2023): https://github.com/Graylab/FLAb
#        -> data/raw/flab/
#    Then run the full pipeline & standalone zero-trust verifier:
python scripts/audit_datasets.py
python scripts/compute_physics_features.py
python scripts/extract_lm_embeddings.py --models esm2_650m ablang2 ablang2_pll antiberta2
python scripts/run_benchmarks.py
python verify_thermoab.py
```

---

## Citation & Sibling Projects

If you use ThermoAb, the signed 3D axial Fv dipole engine, or the benchmark artifacts, please cite the Zenodo preprint:

> Chimdindu Denalex Orakwue (2026). *Signed 3D Axial Electrostatics and Physics-Gated Language Model Fusion for Therapeutic Antibody Developability*. Zenodo. https://doi.org/10.5281/zenodo.24727881

- **Preprint (17 pp, PDF + LaTeX source & ancillary verification bundle):** [`https://doi.org/10.5281/zenodo.24727881`](https://doi.org/10.5281/zenodo.24727881) ([Zenodo Record 24727881](https://zenodo.org/records/24727881))
- **GitHub:** https://github.com/ChimdinduDenalexOrakwue/thermoab

```bibtex
@misc{orakwue_2026_24727881,
  author       = {Orakwue, Chimdindu Denalex},
  title        = {Signed 3D Axial Electrostatics and Physics-Gated
                  Language Model Fusion for Therapeutic Antibody
                  Developability},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  version      = {1.0},
  doi          = {10.5281/zenodo.24727881},
  url          = {https://doi.org/10.5281/zenodo.24727881}
}
```

### Sibling Projects
- **ThermoIDP** (Intrinsically Disordered Proteins & Amyloid Nucleation): [github.com/ChimdinduDenalexOrakwue/thermoidp](https://github.com/ChimdinduDenalexOrakwue/thermoidp) | [DOI: 10.5281/zenodo.24708775](https://doi.org/10.5281/zenodo.24708775)
- **ThermoRNA** (Pure-Rust Turner-2004 RNA Partition-Function & mRNA Codon Designer): [github.com/ChimdinduDenalexOrakwue/thermorna](https://github.com/ChimdinduDenalexOrakwue/thermorna)
- **License:** [MIT](LICENSE)

---

## Data Provenance & Scientific Transparency

- **GDPa1** (`246` clinical antibodies, `244` AntiBodyBuilder3 Fv PDBs, official `hierarchical_cluster_IgG_isotype_stratified_fold` splits, and 17 official baseline CV evaluations): sourced from public `ginkgobioworks/abdev-benchmark` (`GDPa1_v1.2_20250814.csv`). Two missing ABB3 PDBs (`infliximab`, `pembrolizumab`) fall back cleanly to unsupervised standardized 1D physics in `ThermoAb-3D` (strict 244-PDB-only metrics are also logged in `results/benchmark_summary.json` and differ by $< 0.002$).
- **Jain et al. (2017, PNAS)** (`137` clinical-stage antibodies, 12 assays), **Jain et al. (2024)** (`43` antibodies, 12 assays including in vivo tg32 PK), **Kraft et al. (2019)** (`128` Heparin RT), **Jain et al. (2023)** (`130` Heparin RT), **Jetha et al. (2019)** (`97` HIC RT), and **Garbinski et al. (2023)** (`86` Tm1 / `94` Exp): sourced from public `Graylab/FLAb`.
- **Inter-lab experimental ceilings** measured across the `135` exact clinical antibodies shared by GDPa1 and Jain 2017: `HIC` $\rho = 0.9679$, `SMAC` $\rho = 0.9116$, `AC-SINS_pH7.4` $\rho = 0.8901$, `PR_CHO vs PSR` $\rho = 0.6508$, `Titer (CHO vs HEK)` $\rho = 0.3255$, and `Tm2 vs Fab_Tm` $\rho = -0.0608$ (reflecting native IgG1/2/4 CH3 transition vs. uniform-IgG1 Fab transition).
- **Compute:** Executed 100% locally (`0` external cloud/Colab GPU sessions used).
