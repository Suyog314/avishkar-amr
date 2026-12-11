# AVISHKAR 2026 — Antimicrobial Resistance (AMR) Prediction ML Pipeline

A modular, reproducible Machine Learning pipeline for predicting Multidrug Resistance (MDR) and CLSI-aligned antibiotic resistance patterns from routinely available clinical and preliminary microbiological data, aligned with **AVISHKAR 2026 Research Synopsis** and **TRIPOD+AI / PROBAST** best practices.

> **Disclaimer:** Current trained artifacts are built on the synthetic demonstration dataset (`mdr_synthetic_training_10000.csv`) and `clsi_zone_breakpoints.csv`. Estimates are for demonstration only and must not be used clinically until retrained and prospectively validated on IEC-approved hospital records.

---

## Project Structure

```text
vighnesh/
├── configs/
│   └── config.yaml                     # Centralized pipeline, schema, CV, and model hyperparameters
├── data/
│   ├── raw/                            # Raw input CSV (mdr_synthetic_training_10000.csv)
│   ├── processed/                      # Frozen cleaned isolates + derived demonstration AST panel
│   └── reference/                      # CLSI zone breakpoints, species taxonomy, antibiotic classes
├── notebooks/
│   └── 01_avishkar_amr_pipeline.ipynb  # Interactive walkthrough notebook
├── src/
│   ├── data/
│   │   ├── clsi_interpret.py           # CLSI Kirby-Bauer zone S/I/R interpreter
│   │   ├── clsi_reference.py           # Exact Proposal Sec. 5.5 species + 38 CLSI antibiotics & classes
│   │   ├── derived_ast.py              # Reproducible AST panel derivation & real-AST column parser
│   │   ├── eda.py                      # Wilson CIs, Chi-square/Fisher/Mann-Whitney tests, EDA plots
│   │   └── loader.py                   # Data loading, deduplication, plausibility checks, freezing
│   ├── features/
│   │   └── engineering.py              # Leak-free ClinicalFeatureEngineer & ColumnTransformer
│   ├── models/
│   │   └── trainer.py                  # Patient-grouped CV tuning, calibration, comparison, saving
│   ├── evaluation/
│   │   └── metrics.py                  # AUROC, PR-AUC, Brier, cal. slope/ECE, bootstrap CIs, plots
│   ├── inference/
│   │   └── predictor.py                # Artifact-backed multi-species MDR & antibiotic predictor
│   └── utils/
│       ├── config.py                   # YAML config & path resolution
│       └── io.py                       # Logging, JSON I/O, SHA-256 hashing
├── artifacts/                          # Serialized models, schemas, target definitions, metadata
├── reports/
│   ├── figures/                        # EDA, ROC/PR, calibration, CM, feature importance, risk bands
│   ├── metrics/                        # CSV & JSON reports, model comparison, demo predictions
│   └── model_comparison_report.md      # Summary evaluation report
├── scripts/
│   ├── train_pipeline.py               # End-to-end training & evaluation CLI
│   └── run_demo_predictions.py         # Multi-select species inference demonstration
├── tests/
│   └── test_pipeline.py                # Automated pytest suite
├── requirements.txt
└── .gitignore
```

---

## Quickstart

### 1. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 2. Run Full Training, Validation, EDA, and Evaluation
```powershell
python scripts/train_pipeline.py
```
This executes:
1. Reference table export (`data/reference/species_taxonomy.csv`, `data/reference/antibiotic_classes.csv`).
2. Data validation & cleaning (`data/processed/cleaned_isolates.csv`, `reports/metrics/data_validation_report.json`).
3. EDA tables, statistical association tests, and figures (`reports/figures/eda_*.png`).
4. Patient-grouped 80:20 split and 5-fold `StratifiedGroupKFold` tuning for **Model A (Organism-Only)** and **Model B (Logistic Regression, Decision Tree, Random Forest, HistGradientBoosting)**.
5. Paired patient-clustered bootstrap test (1,000 resamples) for **Hypothesis H1**, calibration slope/intercept (**H2**), exploratory risk bands, Tier 1/2/3 sensitivity analysis, and 2024→2025 temporal validation.
6. Per-antibiotic resistance model training and evaluation across all 38 CLSI antibiotics.
7. Serialization of all artifacts into `artifacts/`.

### 3. Run Demonstration Inference (No Retraining)
```powershell
python scripts/run_demo_predictions.py
```

### 4. Run Automated Tests
```powershell
python -m pytest -v
```

---

## Using the Inference API (`AMRPredictor`)

The inference pipeline loads artifacts directly from `artifacts/` and generates separate predictions for each species in a multi-select website input:

```python
from src.inference.predictor import AMRPredictor

predictor = AMRPredictor()
result = predictor.predict(
    bacterial_species=["Klebsiella pneumoniae", "Pseudomonas aeruginosa"],
    age_years=68,
    age_months=0,
    age_days=0,
    sex="Male",
    date_of_admission="2025-09-14",
    address_locality_district="Solapur, Maharashtra",
    clinical_department="Intensive Care Unit (ICU)",
    specimen_type="Sputum / Respiratory",
    patient_setting="Inpatient (IPD)",
)
```

For each selected bacterial species, `result["predictions_by_species"]` returns:
- **A. MDR Prediction:** `mdr_probability`, `mdr_percentage`, `predicted_mdr_status` (`Yes`/`No`), `exploratory_risk_band`, plus `organism_metadata` (`modeled_as`, `limited_data` fallback flag when training $n < 30$, and `training_isolate_count`).
- **B. Antibiotic Resistance Prediction:**
  - `antibiotics_predicted_resistant`
  - `antibiotics_predicted_susceptible`
  - `antibiotics_predicted_not_useful` (ML-predicted resistant + CLSI intrinsic resistance / out-of-spectrum / urinary-only on non-urine specimens)
  - `antibiotics_grouped_by_class` with generic antibiotic names
- **C. Antibiotic Class-wise Resistance Percentage:** Mean/max predicted resistance percentage and resistant agent counts per antimicrobial class.

---

## How to Retrain with Future Real-World Hospital Data

1. **Prepare the new CSV dataset** matching the schema in `artifacts/feature_schema.json` (using anonymous `patient_code` and `admission_code`—never patient names or hospital numbers).
   - Mark any synthetic/practice records with `practice_record = "Yes"` and set `schema.include_practice_records: false` in `configs/config.yaml` so they are automatically excluded.
   - If your real-world dataset includes per-antibiotic disc diffusion zone diameters (`zone_<antibiotic>`) or S/I/R columns (`ast_<antibiotic>`), the pipeline will automatically detect and train directly on those observed AST columns instead of deriving demonstration proxy labels.
2. **Update `configs/config.yaml`** if your study period (`validation_rules.study_start_date` / `study_end_date`) or version (`project.version`) changes.
3. **Run the training pipeline** pointing to your new dataset:
   ```powershell
   python scripts/train_pipeline.py --data-path data/raw/your_real_hospital_data.csv
   ```
4. **Review updated reports** in `reports/metrics/model_comparison.csv`, `reports/metrics/evaluation_report.json`, and `reports/figures/` before promoting the new `artifacts/` to the web application (per Proposal Section 7.4).
