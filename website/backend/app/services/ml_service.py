"""Singleton ML service wrapping the existing src.inference.predictor.AMRPredictor."""

import sys
from pathlib import Path
from typing import Any, Dict, List

# Locate repository root containing src/ and artifacts/
REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.data.clsi_reference import SPECIES_CATALOG
from src.inference.predictor import AMRPredictor
from app.schemas.prediction import PredictionRequest
from app.utils.logger import get_logger

logger = get_logger(__name__)


class MLInferenceService:
    """Loads existing ML artifacts once at startup and serves predictions."""

    def __init__(self) -> None:
        self._predictor: AMRPredictor | None = None
        self._feature_schema: Dict[str, Any] | None = None

    def load(self) -> None:
        if self._predictor is None:
            artifacts_dir = REPO_ROOT / "artifacts"
            logger.info("Loading existing ML artifacts from %s", artifacts_dir)
            self._predictor = AMRPredictor(artifacts_dir=artifacts_dir)
            from src.utils.io import load_json
            self._feature_schema = load_json(artifacts_dir / "feature_schema.json")
            logger.info(
                "Loaded model '%s' (v%s)",
                self._predictor.metadata.get("selected_model_name"),
                self._predictor.metadata.get("model_version"),
            )

    @property
    def is_loaded(self) -> bool:
        return self._predictor is not None

    @property
    def predictor(self) -> AMRPredictor:
        if self._predictor is None:
            self.load()
        assert self._predictor is not None
        return self._predictor

    def get_metadata(self) -> Dict[str, Any]:
        pred = self.predictor
        fields = (self._feature_schema or {}).get("website_input_fields", {})
        grouped_species: Dict[str, List[str]] = {}
        for row in SPECIES_CATALOG:
            grouped_species.setdefault(row["broad_group"], []).append(row["species"])

        return {
            "model_name": pred.metadata.get("selected_model_name"),
            "model_version": pred.metadata.get("model_version"),
            "data_period": pred.metadata.get("data_period"),
            "clsi_edition": pred.metadata.get("clsi_edition"),
            "total_clean_isolates": pred.metadata.get("dataset_summary", {}).get("total_clean_isolates"),
            "test_metrics": pred.metadata.get("selected_model_test_metrics"),
            "disclaimer": pred.metadata.get("demonstration_disclaimer"),
            "species_grouped": grouped_species,
            "species_options": pred.get_supported_species_options(),
            "form_options": {
                "sex": fields.get("sex", {}).get("options", ["Female", "Male", "Other"]),
                "clinical_department": fields.get("clinical_department", {}).get("options", []),
                "specimen_type": fields.get("specimen_type", {}).get("options", []),
                "patient_setting": fields.get("patient_setting", {}).get("options", ["Inpatient (IPD)", "Outpatient (OPD)"]),
            },
        }

    def validate_options(self, req: PredictionRequest) -> None:
        meta = self.get_metadata()
        valid_species = set(meta["species_options"])
        invalid_sp = [s for s in req.bacterial_species if s not in valid_species]
        if invalid_sp:
            raise ValueError(f"Unsupported bacterial species selection: {invalid_sp}")

        opts = meta["form_options"]
        if req.sex not in opts["sex"]:
            raise ValueError(f"Invalid sex '{req.sex}'. Allowed: {opts['sex']}")
        if req.clinical_department not in opts["clinical_department"]:
            raise ValueError(f"Invalid clinical_department '{req.clinical_department}'.")
        if req.specimen_type not in opts["specimen_type"]:
            raise ValueError(f"Invalid specimen_type '{req.specimen_type}'.")
        if req.patient_setting not in opts["patient_setting"]:
            raise ValueError(f"Invalid patient_setting '{req.patient_setting}'.")

    def predict(self, req: PredictionRequest) -> Dict[str, Any]:
        self.validate_options(req)
        result = self.predictor.predict(
            bacterial_species=req.bacterial_species,
            age_years=req.age_years,
            age_months=req.age_months,
            age_days=req.age_days,
            sex=req.sex,
            date_of_admission=req.date_of_admission.isoformat(),
            address_locality_district=req.address_locality_district,
            clinical_department=req.clinical_department,
            specimen_type=req.specimen_type,
            patient_setting=req.patient_setting,
        )

        # Annotate 'Other' entry with user-provided species label & explicit CLSI note
        for pred in result["predictions_by_species"]:
            if pred["bacterial_species"] == "Other":
                custom_name = req.other_species_name or "Unspecified"
                pred["display_species_name"] = f"Other ({custom_name})"
                pred["custom_other_species_name"] = custom_name
                pred["clsi_panel_note"] = (
                    "No organism-specific CLSI disc-diffusion breakpoint table exists for unspeciated "
                    "'Other' isolates (per CLSI M100 / clsi_interpret.py). MDR probability is estimated "
                    "using fallback group modeling."
                )
            else:
                pred["display_species_name"] = pred["bacterial_species"]
                pred["custom_other_species_name"] = None
                pred["clsi_panel_note"] = None

        result["patient_inputs"]["other_species_name"] = req.other_species_name
        return result


ml_service = MLInferenceService()
