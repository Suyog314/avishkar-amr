"""Demonstration prediction script exercising multi-select species website inputs."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.inference.predictor import AMRPredictor
from src.utils.io import save_json


def main() -> None:
    predictor = AMRPredictor()

    demo_cases = [
        {
            "case_name": "High-risk ICU Respiratory Multi-Organism Case",
            "inputs": {
                "bacterial_species": [
                    "Acinetobacter baumannii complex",
                    "Klebsiella pneumoniae",
                    "Pseudomonas aeruginosa",
                ],
                "age_years": 68,
                "age_months": 0,
                "age_days": 0,
                "sex": "Male",
                "date_of_admission": "2025-09-14",
                "address_locality_district": "Solapur, Maharashtra",
                "clinical_department": "Intensive Care Unit (ICU)",
                "specimen_type": "Sputum / Respiratory",
                "patient_setting": "Inpatient (IPD)",
            },
        },
        {
            "case_name": "Outpatient Urinary Case + Rare Fallback Species",
            "inputs": {
                "bacterial_species": [
                    "Escherichia coli",
                    "Enterococcus faecalis",
                    "Other",
                ],
                "age_years": 32,
                "age_months": 4,
                "age_days": 0,
                "sex": "Female",
                "date_of_admission": "2025-06-02",
                "address_locality_district": "Kumbhari, Solapur",
                "clinical_department": "Obstetrics and Gynaecology (OBGY)",
                "specimen_type": "Urine",
                "patient_setting": "Outpatient (OPD)",
            },
        },
    ]

    outputs = []
    for case in demo_cases:
        res = predictor.predict(**case["inputs"])
        outputs.append({"case_name": case["case_name"], "result": res})
        print(f"\n=== {case['case_name']} ===")
        for sp_pred in res["predictions_by_species"]:
            mdr = sp_pred["mdr_prediction"]
            meta = sp_pred["organism_metadata"]
            res_abx = [a["generic_name"] for a in sp_pred["antibiotic_resistance_prediction"]["antibiotics_predicted_resistant"]]
            top_classes = sp_pred["class_wise_resistance_percentage"][:4]
            print(
                f"  - {sp_pred['bacterial_species']} (modeled as: {meta['modeled_as']}, limited_data={meta['limited_data']}, n={meta['training_isolate_count']}): "
                f"MDR={mdr['mdr_percentage']}% (Status={mdr['predicted_mdr_status']}, Band={mdr['exploratory_risk_band']})"
            )
            print(f"    Predicted Resistant ({len(res_abx)}): {res_abx}")
            print(f"    Top Class Resistance %: {[(c['antibiotic_class'], c['resistance_percentage']) for c in top_classes]}")

    out_path = PROJECT_ROOT / "reports" / "metrics" / "demo_predictions.json"
    save_json(outputs, out_path)
    print(f"\nSaved full demonstration outputs to {out_path}")


if __name__ == "__main__":
    main()
