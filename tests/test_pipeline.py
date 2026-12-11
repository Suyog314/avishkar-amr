"""Automated unit and integration tests for AVISHKAR 2026 AMR ML Pipeline."""

import sys
from pathlib import Path
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data.clsi_reference import (
    ANTIBIOTIC_CATALOG,
    SPECIES_CATALOG,
    SPECIES_OPTIONS_WITH_OTHER,
    get_clsi_applicable_and_not_useful,
)
from src.data.loader import load_raw_dataset, validate_and_clean_data
from src.features.engineering import ClinicalFeatureEngineer
from src.inference.predictor import AMRPredictor
from src.models.trainer import make_patient_grouped_split
from src.utils.config import load_config


def test_species_and_antibiotic_catalog_strict_scope():
    assert len(SPECIES_CATALOG) == 38
    assert "Other" in SPECIES_OPTIONS_WITH_OTHER
    assert len(SPECIES_OPTIONS_WITH_OTHER) == 39

    cfg = load_config()
    clsi_df = pd.read_csv(cfg["paths"]["clsi_breakpoints"])
    catalog_abx = {r["antibiotic"] for r in ANTIBIOTIC_CATALOG}
    clsi_abx = set(clsi_df["antibiotic"].unique())
    assert catalog_abx == clsi_abx


def test_data_validation_and_patient_grouped_split():
    cfg = load_config()
    raw_df = load_raw_dataset(cfg["paths"]["raw_data"])
    clean_df, report = validate_and_clean_data(raw_df, cfg, raw_file_path=cfg["paths"]["raw_data"])
    assert report["final_rows"] == 10000
    assert report["plausibility_issues"]["missing_or_invalid_target"] == 0

    dev_df, test_df = make_patient_grouped_split(clean_df, group_col="patient_code", target_col="mdr_target", n_splits=5, seed=42)
    overlap = set(dev_df["patient_code"]).intersection(set(test_df["patient_code"]))
    assert len(overlap) == 0
    assert len(dev_df) + len(test_df) == len(clean_df)


def test_rare_species_fallback_and_no_leakage():
    cfg = load_config()
    clean_df = pd.read_csv(cfg["paths"]["cleaned_data"])
    eng = ClinicalFeatureEngineer(mode="combined", min_species_isolates=30)
    eng.fit(clean_df)
    # Burkholderia cepacia complex has 23 isolates (<30), so it must fall back
    sample = clean_df.iloc[[0]].copy()
    sample["bacterial_species"] = "Burkholderia cepacia complex"
    transformed = eng.transform(sample)
    assert transformed["species_model_group"].iloc[0] == "Other non-fermenting Gram-negative bacilli"


def test_clsi_site_and_intrinsic_not_useful_rules():
    cfg = load_config()
    clsi_df = pd.read_csv(cfg["paths"]["clsi_breakpoints"])
    app_blood, not_useful_blood = get_clsi_applicable_and_not_useful("Escherichia coli", "Blood", clsi_df)
    not_useful_names = {x["antibiotic"] for x in not_useful_blood}
    # Nitrofurantoin and Fosfomycin are urinary-only per CLSI
    assert "Nitrofurantoin" in not_useful_names
    assert "Fosfomycin" in not_useful_names
    assert "Vancomycin" in not_useful_names  # Gram-positive only

    app_urine, _ = get_clsi_applicable_and_not_useful("Escherichia coli", "Urine", clsi_df)
    assert "Nitrofurantoin" in app_urine
    assert "Fosfomycin" in app_urine


def test_inference_multi_select_and_artifacts():
    predictor = AMRPredictor()
    res = predictor.predict(
        bacterial_species=["Klebsiella pneumoniae", "Burkholderia cepacia complex", "Other"],
        age_years=65,
        age_months=0,
        age_days=0,
        sex="Male",
        date_of_admission="2025-08-10",
        address_locality_district="Solapur",
        clinical_department="Intensive Care Unit (ICU)",
        specimen_type="Blood",
        patient_setting="Inpatient (IPD)",
    )
    preds = res["predictions_by_species"]
    assert len(preds) == 3

    # Check Klebsiella pneumoniae output completeness
    kp = preds[0]
    assert 0.0 <= kp["mdr_prediction"]["mdr_probability"] <= 1.0
    assert kp["mdr_prediction"]["predicted_mdr_status"] in ("Yes", "No")
    assert kp["organism_metadata"]["limited_data"] is False
    assert len(kp["class_wise_resistance_percentage"]) > 0
    assert len(kp["antibiotic_resistance_prediction"]["antibiotics_predicted_not_useful"]) > 0

    # Check rare species fallback (<30 isolates)
    bcc = preds[1]
    assert bcc["organism_metadata"]["limited_data"] is True
    assert bcc["organism_metadata"]["modeled_as"] == "Other non-fermenting Gram-negative bacilli"
    assert bcc["organism_metadata"]["training_isolate_count"] > 0

    # Check Other option
    other = preds[2]
    assert other["organism_metadata"]["limited_data"] is True
