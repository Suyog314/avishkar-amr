# AVISHKAR 2026 AMR Prediction — Model Evaluation & Comparison Report

> **Demonstration Disclaimer:** Metrics in this report are computed from `data/raw/mdr_synthetic_training_10000.csv` (10,000 synthetic isolates, Jan 2024 – Dec 2025) and `data/reference/clsi_zone_breakpoints.csv` (CLSI M100). All splits enforce patient-level grouping (`patient_code`, 8,987 unique patients) to prevent leakage.

## 1. Dataset & Exploratory Findings

- **Total isolates:** 10,000 (100% completeness across all 15 columns; 0 duplicates; 0 invalid rows)
- **Overall MDR prevalence:** **38.76%** (3,876 / 10,000; 95% Wilson CI: 37.81% – 39.72%)
- **Setting disparity:** Inpatient (IPD) **45.26%** (n=5,992) vs Outpatient (OPD) **29.04%** (n=4,008)
- **Highest MDR departments:** ICU **55.69%**, CVTS **45.57%**, Emergency/Casualty **43.58%**
- **Highest MDR specimens:** Sputum/Respiratory **56.80%**, CSF **50.50%**, Blood **41.94%**
- **Non-monotonic age pattern:** Neonate (<1m) **41.14%** -> Child (1–5y) **29.92%** -> Elderly (65+) **45.38%**
- **H3 Association Tests:** Chi-square tests showed statistically significant associations ($p < 0.0001$) for `bacterial_species` (Cramér's V = 0.2895), `specimen_type` (0.1753), `patient_setting` (0.1631), `clinical_department` (0.1558), and `age_band` (0.0806), as well as Mann-Whitney U for `age_decimal_years` ($p < 0.0001$).

## 2. Held-Out Patient-Grouped Test Set Comparison ($n = 2,009$ isolates, 37.48% MDR)

| Model | CV AUROC | Test AUROC (95% Bootstrap CI) | PR-AUC | Accuracy | Precision (PPV) | Recall | F1 | Brier Score | Cal. Slope | ECE | Δ AUROC vs Model A (95% CI) |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Model A: Organism-Only (Logistic Regression)** | 0.6674 | 0.6594 (0.6368–0.6836) | 0.5119 | 0.6650 | 0.5935 | 0.3373 | 0.4301 | 0.2155 | 1.0458 | 0.0191 | Reference |
| **Model B: Logistic Regression** *(Selected)* | **0.6995** | **0.6955 (0.6725–0.7172)** | 0.5695 | 0.6675 | 0.5859 | **0.3851** | **0.4647** | **0.2082** | 0.9177 | 0.0171 | **+0.0360 (0.0199–0.0519)** |
| **Model B: HistGradientBoosting** | 0.6957 | 0.6932 (0.6709–0.7160) | **0.5697** | 0.6675 | 0.5995 | 0.3400 | 0.4339 | 0.2089 | **1.0093** | **0.0160** | +0.0337 (0.0163–0.0501) |
| **Model B: Random Forest** | 0.6808 | 0.6834 (0.6612–0.7064) | 0.5623 | **0.6775** | **0.6385** | 0.3214 | 0.4276 | 0.2113 | 1.1364 | 0.0245 | +0.0240 (0.0032–0.0458) |
| **Model B: Decision Tree (Calibrated)** | 0.6719 | 0.6707 (0.6470–0.6949) | 0.5425 | 0.6695 | 0.6104 | 0.3267 | 0.4256 | 0.2137 | 1.0634 | 0.0202 | +0.0117 (-0.0072–0.0305) |

### Hypothesis Testing Summary (Proposal Section 4)
- **Primary Hypothesis (H1):** **Accepted.** Adding age, sex, clinical department, IPD/OPD setting, specimen type, and temporal features to bacterial species significantly improved AUROC by **+0.0360** (95% patient-clustered bootstrap CI: **0.0199 – 0.0519**, lower bound > 0).
- **Secondary Hypothesis (H2 Calibration):** Selected Model B (Logistic Regression) achieved a calibration slope of **0.9177** (within the 0.8–1.2 working target), calibration intercept of **-0.1040**, Brier score of **0.2082**, and 10-bin ECE of **0.0171**.

## 3. Sensitivity, Temporal, and Risk-Band Validation

- **Temporal Validation (Train 2024 $n=5,021$ $\rightarrow$ Test 2025 $n=4,979$):**
  - Test AUROC = **0.6950**, PR-AUC = **0.5833**, Brier = **0.2132**, Calibration slope = **0.8830**.
- **MDR Tier Sensitivity Analyses (Test Set):**
  - Tier 1 only ($n=1,675$): AUROC = **0.6626**, Brier = **0.2230**
  - Tiers 1 + 2 ($n=1,722$): AUROC = **0.6761**, Brier = **0.2179**
  - Tier 3 only ($n=287$): AUROC = **0.7472**, Brier = **0.1500**
- **Exploratory Risk Bands (Cutoffs derived on Dev OOF: < 0.150 / 0.150–0.605 / ≥ 0.605):**
  - Lower estimated risk ($n=156$): **8.33%** observed MDR (95% CI: 4.93% – 13.73%)
  - Intermediate ($n=1,584$): **35.42%** observed MDR (95% CI: 33.10% – 37.80%)
  - Higher estimated risk ($n=269$): **66.54%** observed MDR (95% CI: 60.71% – 71.91%)

## 4. Per-Antibiotic Resistance Models (Demonstration Layer)

- Evaluated 38 CLSI antibiotics (`reports/metrics/antibiotic_model_evaluation.csv`) derived reproducibly in `data/processed/derived_antibiotic_ast_panel.csv` from `mdr_confirmed_by_ast`, clinical context, and `clsi_zone_breakpoints.csv`.
- Note: Because `mdr_synthetic_training_10000.csv` does not contain individual Kirby-Bauer disc zone columns, the per-antibiotic labels are demonstration-derived proxies; when real hospital data includes `zone_<antibiotic>` or `ast_<antibiotic>` columns, the pipeline automatically parses them directly via `clsi_interpret.py`.

## 5. Generated Figures
- [eda_mdr_by_species.png](file:///c:/Users/Suyog/Desktop/vighnesh/reports/figures/eda_mdr_by_species.png)
- [eda_clinical_demographics_overview.png](file:///c:/Users/Suyog/Desktop/vighnesh/reports/figures/eda_clinical_demographics_overview.png)
- [eda_monthly_mdr_trend.png](file:///c:/Users/Suyog/Desktop/vighnesh/reports/figures/eda_monthly_mdr_trend.png)
- [model_comparison_roc_pr.png](file:///c:/Users/Suyog/Desktop/vighnesh/reports/figures/model_comparison_roc_pr.png)
- [calibration_curves.png](file:///c:/Users/Suyog/Desktop/vighnesh/reports/figures/calibration_curves.png)
- [confusion_matrix_best_model.png](file:///c:/Users/Suyog/Desktop/vighnesh/reports/figures/confusion_matrix_best_model.png)
- [feature_importance_best_model.png](file:///c:/Users/Suyog/Desktop/vighnesh/reports/figures/feature_importance_best_model.png)
- [risk_bands_and_tier_sensitivity.png](file:///c:/Users/Suyog/Desktop/vighnesh/reports/figures/risk_bands_and_tier_sensitivity.png)
