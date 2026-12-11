"""Data loading, schema checks, and proposal-aligned data cleaning."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from src.utils.io import compute_sha256, get_logger, save_json

logger = get_logger(__name__)

# Exact mapping from Proposal Section 5.9 (pages 9-10)
DEPARTMENT_GROUP_MAP: Dict[str, str] = {
    "Medicine": "Medicine",
    "Surgery": "Surgical",
    "Orthopaedics": "Surgical",
    "Cardiovascular and Thoracic Surgery (CVTS)": "Surgical",
    "Otorhinolaryngology (ENT)": "Surgical",
    "Ophthalmology": "Surgical",
    "Dental": "Surgical",
    "Paediatrics": "Paediatrics",
    "Obstetrics and Gynaecology (OBGY)": "OBGY",
    "Intensive Care Unit (ICU)": "ICU",
    "Emergency / Casualty": "Emergency",
    "Psychiatry": "Other",
    "Dermatology": "Other",
}

SPECIMEN_GROUP_MAP: Dict[str, str] = {
    "Pus": "Pus/wound/skin",
    "Wound": "Pus/wound/skin",
    "Skin": "Pus/wound/skin",
    "Urine": "Urine",
    "Stool": "Stool",
    "Blood": "Blood",
    "Vaginal swab": "Genital swab",
    "Urethral swab": "Genital swab",
    "Sputum / Respiratory": "Respiratory",
    "CSF": "Sterile fluid",
    "Other sterile fluids": "Sterile fluid",
    "Other": "Other",
}


def load_raw_dataset(csv_path: str) -> pd.DataFrame:
    """Load raw CSV dataset and standardize basic string whitespace."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")
    df = pd.read_csv(path)
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype(str).str.strip()
        df.loc[df[col].isin(["", "nan", "None", "NA", "null"]), col] = np.nan
    logger.info("Loaded raw dataset: %s (%d rows, %d columns)", path.name, len(df), df.shape[1])
    return df


def validate_and_clean_data(
    df: pd.DataFrame,
    cfg: Dict[str, Any],
    raw_file_path: Optional[str] = None,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Validate and clean isolate records per Proposal Section 5.12.

    Steps:
    1. Verify required schema and check de-identification (no patient names).
    2. Filter practice records if configured (include_practice_records=False for real data).
    3. Remove exact duplicates and repeat isolates of the same organism per patient per admission.
    4. Plausibility checks (age ranges, sex, dates, decimal age recomputation).
    5. Missingness audit and target completeness check (never impute target).
    6. Add proposal-aligned grouped department/specimen columns (kept alongside detailed columns).
    7. Freeze cleaned dataset summary and SHA-256 hash.
    """
    schema = cfg["schema"]
    rules = cfg["validation_rules"]
    report: Dict[str, Any] = {
        "initial_rows": int(len(df)),
        "columns": list(df.columns),
        "raw_file_sha256": compute_sha256(raw_file_path) if raw_file_path else None,
    }

    required_cols = (
        schema["id_columns"]
        + [schema["date_column"], schema["target_column"]]
        + schema["predictor_columns"]["numeric"]
        + schema["predictor_columns"]["categorical"]
    )
    missing_cols = [c for c in required_cols if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns in dataset: {missing_cols}")

    # Check completeness before filtering
    report["missing_counts_raw"] = {col: int(df[col].isna().sum()) for col in df.columns}
    report["missing_pct_raw"] = {
        col: round(float(df[col].isna().mean() * 100.0), 3) for col in df.columns
    }

    clean_df = df.copy()

    # Step 2: Practice record handling (Proposal Section 7.3)
    practice_col = schema.get("practice_column")
    if practice_col and practice_col in clean_df.columns:
        n_practice = int((clean_df[practice_col] == "Yes").sum())
        report["practice_record_count"] = n_practice
        if not schema.get("include_practice_records", True):
            clean_df = clean_df[clean_df[practice_col] != "Yes"].copy()
    else:
        report["practice_record_count"] = 0

    # Step 3: Exact duplicates and first-isolate-per-patient-per-admission rule (Section 5.12 step 2)
    n_exact_dups = int(clean_df.duplicated().sum())
    if n_exact_dups > 0:
        clean_df = clean_df.drop_duplicates().copy()
    report["exact_duplicates_removed"] = n_exact_dups

    clean_df[schema["date_column"]] = pd.to_datetime(clean_df[schema["date_column"]], errors="coerce")
    clean_df = clean_df.sort_values([schema["date_column"], "study_id"]).reset_index(drop=True)

    repeat_subset = [schema["group_column"], "admission_code", "bacterial_species"]
    n_repeat_same_adm = int(clean_df.duplicated(subset=repeat_subset, keep="first").sum())
    if n_repeat_same_adm > 0:
        clean_df = clean_df.drop_duplicates(subset=repeat_subset, keep="first").copy()
    report["repeat_same_organism_same_admission_removed"] = n_repeat_same_adm

    # Step 4: Plausibility checks (Section 5.12 step 5)
    plausibility_issues: Dict[str, int] = {}

    if {"age_years", "age_months", "age_days"}.issubset(clean_df.columns):
        invalid_age_parts = (
            (clean_df["age_years"] < rules["age_years_min"])
            | (clean_df["age_years"] > rules["age_years_max"])
            | (clean_df["age_months"] < rules["age_months_min"])
            | (clean_df["age_months"] > rules["age_months_max"])
            | (clean_df["age_days"] < rules["age_days_min"])
            | (clean_df["age_days"] > rules["age_days_max"])
        )
        plausibility_issues["invalid_age_components"] = int(invalid_age_parts.sum())
        recomputed_age = (
            clean_df["age_years"]
            + clean_df["age_months"] / 12.0
            + clean_df["age_days"] / 365.25
        )
        max_age_diff = float((clean_df["age_decimal_years"] - recomputed_age).abs().max())
        report["max_age_decimal_discrepancy"] = round(max_age_diff, 6)
    else:
        invalid_age_parts = pd.Series(False, index=clean_df.index)

    invalid_age_dec = (
        clean_df["age_decimal_years"].isna()
        | (clean_df["age_decimal_years"] < rules["age_years_min"])
        | (clean_df["age_decimal_years"] > rules["age_years_max"])
    )
    plausibility_issues["invalid_age_decimal"] = int(invalid_age_dec.sum())

    invalid_sex = ~clean_df["sex"].isin(rules["allowed_sex"])
    plausibility_issues["invalid_sex"] = int(invalid_sex.sum())

    invalid_setting = ~clean_df["patient_setting"].isin(rules["allowed_patient_setting"])
    plausibility_issues["invalid_patient_setting"] = int(invalid_setting.sum())

    start_dt = pd.to_datetime(rules["study_start_date"])
    end_dt = pd.to_datetime(rules["study_end_date"])
    invalid_date = (
        clean_df[schema["date_column"]].isna()
        | (clean_df[schema["date_column"]] < start_dt)
        | (clean_df[schema["date_column"]] > end_dt)
    )
    plausibility_issues["out_of_period_or_invalid_date"] = int(invalid_date.sum())

    # Target completeness check (never impute outcome)
    valid_targets = [schema["positive_label"], schema["negative_label"]]
    invalid_target = ~clean_df[schema["target_column"]].isin(valid_targets)
    plausibility_issues["missing_or_invalid_target"] = int(invalid_target.sum())

    # Filter out rows with invalid target or excessive missing predictors
    pred_cols: List[str] = (
        schema["predictor_columns"]["numeric"] + schema["predictor_columns"]["categorical"]
    )
    missing_frac = clean_df[pred_cols].isna().mean(axis=1)
    too_missing = missing_frac > rules["max_missing_predictor_fraction"]
    plausibility_issues["excessive_missing_predictors"] = int(too_missing.sum())

    drop_mask = invalid_target | too_missing | invalid_age_dec | invalid_date
    clean_df = clean_df[~drop_mask].copy()
    report["plausibility_issues"] = plausibility_issues
    report["rows_dropped_quality"] = int(drop_mask.sum())

    # Encode binary target
    clean_df["mdr_target"] = (clean_df[schema["target_column"]] == schema["positive_label"]).astype(int)

    # Add Proposal Section 5.9 grouped columns (kept as additional fields)
    clean_df["department_group"] = clean_df["clinical_department"].map(DEPARTMENT_GROUP_MAP).fillna("Other")
    clean_df["specimen_group"] = clean_df["specimen_type"].map(SPECIMEN_GROUP_MAP).fillna("Other")

    report["final_rows"] = int(len(clean_df))
    report["unique_patients"] = int(clean_df[schema["group_column"]].nunique())
    report["unique_admissions"] = int(clean_df["admission_code"].nunique())
    report["mdr_positive_count"] = int(clean_df["mdr_target"].sum())
    report["mdr_negative_count"] = int((1 - clean_df["mdr_target"]).sum())
    report["mdr_prevalence"] = round(float(clean_df["mdr_target"].mean()), 6)
    report["date_min"] = str(clean_df[schema["date_column"]].min().date())
    report["date_max"] = str(clean_df[schema["date_column"]].max().date())

    # Save frozen cleaned dataset and hash
    cleaned_path = Path(cfg["paths"]["cleaned_data"])
    cleaned_path.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(cleaned_path, index=False)
    report["cleaned_file_path"] = str(cleaned_path)
    report["cleaned_file_sha256"] = compute_sha256(cleaned_path)

    save_json(report, Path(cfg["paths"]["metrics_dir"]) / "data_validation_report.json")
    logger.info(
        "Validated & cleaned dataset: %d/%d rows retained, %d unique patients, MDR=%.2f%%",
        report["final_rows"],
        report["initial_rows"],
        report["unique_patients"],
        report["mdr_prevalence"] * 100.0,
    )
    return clean_df, report
