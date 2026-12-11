"""Artifact-backed inference pipeline for MDR and per-antibiotic resistance prediction."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union
import joblib
import numpy as np
import pandas as pd

from src.data.clsi_reference import (
    SPECIES_OPTIONS_WITH_OTHER,
    get_antibiotic_info,
    get_clsi_applicable_and_not_useful,
    get_species_fallback_group,
    get_species_mdr_tier,
    get_species_taxonomy_group,
)
from src.utils.config import get_project_root
from src.utils.io import load_json


class AMRPredictor:
    """Loads serialized ML artifacts and predicts MDR + antibiotic resistance without retraining."""

    def __init__(self, artifacts_dir: Optional[Union[str, Path]] = None) -> None:
        root = get_project_root()
        self.artifacts_dir = Path(artifacts_dir) if artifacts_dir else root / "artifacts"
        if not self.artifacts_dir.is_absolute():
            self.artifacts_dir = root / self.artifacts_dir

        self.mdr_model = joblib.load(self.artifacts_dir / "mdr_best_model.joblib")
        self.abx_models: Dict[str, Any] = joblib.load(self.artifacts_dir / "antibiotic_models.joblib")
        self.metadata: Dict[str, Any] = load_json(self.artifacts_dir / "model_metadata.json")
        self.config: Dict[str, Any] = load_json(self.artifacts_dir / "model_config.json")

        clsi_path = Path(self.config["paths"]["clsi_breakpoints"])
        if not clsi_path.exists():
            clsi_path = root / "data" / "reference" / "clsi_zone_breakpoints.csv"
        self.clsi_df = pd.read_csv(clsi_path)
        self.resistance_threshold = float(
            self.config.get("antibiotic_prediction", {}).get("resistance_threshold", 0.50)
        )

    @staticmethod
    def get_supported_species_options() -> List[str]:
        """Return exact Proposal Section 5.5 species options plus 'Other'."""
        return list(SPECIES_OPTIONS_WITH_OTHER)

    def _compute_age_decimal(
        self,
        age_years: Optional[float] = None,
        age_months: Optional[float] = None,
        age_days: Optional[float] = None,
        age_decimal_years: Optional[float] = None,
    ) -> float:
        if age_decimal_years is not None:
            return float(age_decimal_years)
        yr = float(age_years or 0.0)
        mo = float(age_months or 0.0)
        dy = float(age_days or 0.0)
        return round(yr + mo / 12.0 + dy / 365.25, 4)

    def _classify_risk_band(self, prob: float) -> str:
        rb = self.metadata.get("risk_band_thresholds", {})
        low_c = float(rb.get("low_risk_max_prob", 0.25))
        high_c = float(rb.get("high_risk_min_prob", 0.60))
        if prob < low_c:
            return "Lower estimated risk"
        if prob >= high_c:
            return "Higher estimated risk"
        return "Intermediate"

    def _resolve_species_fallback_info(self, species: str) -> Dict[str, Any]:
        sp_counts: Dict[str, int] = self.metadata.get("species_training_counts", {})
        grp_counts: Dict[str, int] = self.metadata.get("model_group_training_counts", {})
        min_sp = int(self.metadata.get("min_species_isolates_threshold", 30))

        direct_count = int(sp_counts.get(species, 0))
        if direct_count >= min_sp:
            return {
                "selected_species": species,
                "modeled_as": species,
                "limited_data": False,
                "training_isolate_count": direct_count,
                "mdr_tier": get_species_mdr_tier(species),
                "broad_group": get_species_taxonomy_group(species),
            }

        fb = get_species_fallback_group(species)
        fb_count = int(grp_counts.get(fb, direct_count))
        return {
            "selected_species": species,
            "modeled_as": fb,
            "limited_data": True,
            "training_isolate_count": fb_count if fb_count > 0 else direct_count,
            "mdr_tier": get_species_mdr_tier(species),
            "broad_group": get_species_taxonomy_group(species),
        }

    def _predict_single_species(
        self,
        species: str,
        age_decimal: float,
        sex: str,
        clinical_department: str,
        specimen_type: str,
        patient_setting: str,
        date_of_admission: Optional[str] = None,
        address_locality_district: Optional[str] = None,
    ) -> Dict[str, Any]:
        row_df = pd.DataFrame(
            [
                {
                    "bacterial_species": species,
                    "age_decimal_years": age_decimal,
                    "sex": sex,
                    "clinical_department": clinical_department,
                    "specimen_type": specimen_type,
                    "patient_setting": patient_setting,
                    "sample_date": date_of_admission if date_of_admission else None,
                }
            ]
        )

        # A. MDR Prediction
        mdr_prob = float(self.mdr_model.predict_proba(row_df)[0, 1])
        mdr_pct = round(mdr_prob * 100.0, 2)
        mdr_status = "Yes" if mdr_prob >= 0.50 else "No"
        species_info = self._resolve_species_fallback_info(species)

        # B. Antibiotic Resistance Prediction using CLSI applicability + trained antibiotic models
        applicable_abx, rule_not_useful = get_clsi_applicable_and_not_useful(
            species=species,
            specimen_type=specimen_type,
            clsi_df=self.clsi_df,
        )

        predicted_resistant: List[Dict[str, Any]] = []
        predicted_susceptible: List[Dict[str, Any]] = []
        not_useful_list: List[Dict[str, Any]] = list(rule_not_useful)
        by_class_map: Dict[str, List[Dict[str, Any]]] = {}

        for abx in applicable_abx:
            info = get_antibiotic_info(abx)
            model_entry = self.abx_models.get(abx)
            if model_entry is None:
                # Fallback to MDR probability calibrated lightly by baseline resistance if unseen
                p_res = mdr_prob
            elif model_entry["type"] == "constant":
                p_res = float(model_entry["prob"])
            else:
                p_res = float(model_entry["pipeline"].predict_proba(row_df)[0, 1])

            p_res_pct = round(p_res * 100.0, 2)
            is_res = p_res >= self.resistance_threshold

            entry = {
                "antibiotic": abx,
                "generic_name": info["generic_name"],
                "antibiotic_class": info["antibiotic_class"],
                "resistance_probability": round(p_res, 4),
                "resistance_percentage": p_res_pct,
                "predicted_status": "Resistant" if is_res else "Susceptible",
            }
            by_class_map.setdefault(info["antibiotic_class"], []).append(entry)

            if is_res:
                predicted_resistant.append(entry)
                not_useful_list.append(
                    {
                        "antibiotic": abx,
                        "generic_name": info["generic_name"],
                        "antibiotic_class": info["antibiotic_class"],
                        "reason": f"Predicted resistant by ML pipeline ({p_res_pct:.1f}% >= {self.resistance_threshold*100:.0f}%)",
                    }
                )
            else:
                predicted_susceptible.append(entry)

        # C. Antibiotic Class-wise Resistance Percentage
        class_summary: List[Dict[str, Any]] = []
        for cls_name, items in by_class_map.items():
            probs = [x["resistance_percentage"] for x in items]
            res_cnt = sum(1 for x in items if x["predicted_status"] == "Resistant")
            class_summary.append(
                {
                    "antibiotic_class": cls_name,
                    "mean_resistance_percentage": round(float(np.mean(probs)), 2),
                    "max_resistance_percentage": round(float(np.max(probs)), 2),
                    "predicted_resistant_count": int(res_cnt),
                    "applicable_antibiotics_count": int(len(items)),
                    "antibiotics": sorted(items, key=lambda d: d["resistance_percentage"], reverse=True),
                }
            )
        class_summary.sort(key=lambda d: d["mean_resistance_percentage"], reverse=True)

        return {
            "bacterial_species": species,
            "organism_metadata": species_info,
            "mdr_prediction": {
                "mdr_probability": round(mdr_prob, 4),
                "mdr_percentage": mdr_pct,
                "predicted_mdr_status": mdr_status,
                "exploratory_risk_band": self._classify_risk_band(mdr_prob),
            },
            "antibiotic_resistance_prediction": {
                "antibiotics_predicted_resistant": sorted(
                    predicted_resistant, key=lambda d: d["resistance_percentage"], reverse=True
                ),
                "antibiotics_predicted_susceptible": sorted(
                    predicted_susceptible, key=lambda d: d["resistance_percentage"]
                ),
                "antibiotics_predicted_not_useful": not_useful_list,
                "antibiotics_grouped_by_class": class_summary,
            },
            "class_wise_resistance_percentage": [
                {
                    "antibiotic_class": c["antibiotic_class"],
                    "resistance_percentage": c["mean_resistance_percentage"],
                    "predicted_resistant_count": c["predicted_resistant_count"],
                    "applicable_antibiotics_count": c["applicable_antibiotics_count"],
                }
                for c in class_summary
            ],
            "context": {
                "address_locality_district": address_locality_district,
                "date_of_admission": date_of_admission,
            },
        }

    def predict(
        self,
        bacterial_species: Union[str, Sequence[str]],
        sex: str,
        clinical_department: str,
        specimen_type: str,
        patient_setting: str,
        age_years: Optional[float] = None,
        age_months: Optional[float] = None,
        age_days: Optional[float] = None,
        age_decimal_years: Optional[float] = None,
        date_of_admission: Optional[str] = None,
        address_locality_district: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate separate predictions for every selected bacterial species."""
        if isinstance(bacterial_species, str):
            species_list = [bacterial_species]
        else:
            species_list = list(bacterial_species)

        if not species_list:
            raise ValueError("At least one bacterial species must be selected.")

        age_dec = self._compute_age_decimal(
            age_years=age_years,
            age_months=age_months,
            age_days=age_days,
            age_decimal_years=age_decimal_years,
        )

        predictions = [
            self._predict_single_species(
                species=sp,
                age_decimal=age_dec,
                sex=sex,
                clinical_department=clinical_department,
                specimen_type=specimen_type,
                patient_setting=patient_setting,
                date_of_admission=date_of_admission,
                address_locality_district=address_locality_district,
            )
            for sp in species_list
        ]

        return {
            "model_info": {
                "model_name": self.metadata.get("selected_model_name"),
                "model_version": self.metadata.get("model_version"),
                "data_period": self.metadata.get("data_period"),
                "clsi_edition": self.metadata.get("clsi_edition"),
                "total_training_isolates": self.metadata.get("dataset_summary", {}).get("total_clean_isolates"),
                "disclaimer": self.metadata.get("demonstration_disclaimer"),
            },
            "patient_inputs": {
                "selected_bacterial_species": species_list,
                "age_decimal_years": age_dec,
                "sex": sex,
                "date_of_admission": date_of_admission,
                "address_locality_district": address_locality_district,
                "clinical_department": clinical_department,
                "specimen_type": specimen_type,
                "patient_setting": patient_setting,
            },
            "predictions_by_species": predictions,
        }
