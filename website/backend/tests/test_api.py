"""Integration tests for AVISHKAR 2026 FastAPI backend using real ML artifacts."""

import sys
from pathlib import Path
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.main import app


def test_health_and_metadata():
    with TestClient(app) as client:
        h = client.get("/api/health")
        assert h.status_code == 200
        h_json = h.json()
        assert h_json["status"] == "ok"
        assert h_json["model_loaded"] is True

        m = client.get("/api/metadata")
        assert m.status_code == 200
        m_json = m.json()
        assert len(m_json["species_options"]) == 39
        assert "Other" in m_json["species_options"]
        assert len(m_json["form_options"]["clinical_department"]) == 13
        assert len(m_json["form_options"]["specimen_type"]) == 12


def test_predict_multi_species_and_other_validation():
    with TestClient(app) as client:
        # 1. Valid multi-species request including 'Other' with custom name
        payload = {
            "bacterial_species": ["Klebsiella pneumoniae", "Escherichia coli", "Other"],
            "other_species_name": "Elizabethkingia meningoseptica",
            "age_years": 64,
            "age_months": 0,
            "age_days": 0,
            "sex": "Male",
            "date_of_admission": "2025-09-10",
            "address_locality_district": "Solapur, Maharashtra",
            "clinical_department": "Intensive Care Unit (ICU)",
            "specimen_type": "Blood",
            "patient_setting": "Inpatient (IPD)",
        }
        res = client.post("/api/predict", json=payload)
        assert res.status_code == 200
        body = res.json()
        assert len(body["predictions_by_species"]) == 3
        kp = body["predictions_by_species"][0]
        assert kp["display_species_name"] == "Klebsiella pneumoniae"
        assert 0 <= kp["mdr_prediction"]["mdr_percentage"] <= 100
        assert len(kp["class_wise_resistance_percentage"]) > 0

        other = body["predictions_by_species"][2]
        assert other["display_species_name"] == "Other (Elizabethkingia meningoseptica)"
        assert other["organism_metadata"]["limited_data"] is True

        # 2. Missing other_species_name when 'Other' selected -> 422
        bad_payload = dict(payload)
        bad_payload["other_species_name"] = ""
        res_bad = client.post("/api/predict", json=bad_payload)
        assert res_bad.status_code == 422

        # 3. Unsupported species outside proposal -> 422
        bad_sp = dict(payload)
        bad_sp["bacterial_species"] = ["Imaginary bacteria"]
        bad_sp["other_species_name"] = None
        res_bad_sp = client.post("/api/predict", json=bad_sp)
        assert res_bad_sp.status_code == 422
