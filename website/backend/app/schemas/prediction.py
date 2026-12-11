"""Pydantic schemas for AVISHKAR 2026 AMR prediction API."""

from datetime import date
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class PredictionRequest(BaseModel):
    bacterial_species: List[str] = Field(..., min_length=1, description="Selected bacterial species from Proposal Section 5.5 + 'Other'")
    other_species_name: Optional[str] = Field(default=None, max_length=120, description="Required when 'Other' is included in bacterial_species")
    age_years: int = Field(..., ge=0, le=120)
    age_months: int = Field(default=0, ge=0, le=11)
    age_days: int = Field(default=0, ge=0, le=30)
    sex: str = Field(..., min_length=1)
    date_of_admission: date = Field(..., description="Admission date (YYYY-MM-DD)")
    address_locality_district: str = Field(..., min_length=2, max_length=200)
    clinical_department: str = Field(..., min_length=1)
    specimen_type: str = Field(..., min_length=1)
    patient_setting: str = Field(..., min_length=1)

    @field_validator("bacterial_species")
    @classmethod
    def deduplicate_species(cls, v: List[str]) -> List[str]:
        cleaned = []
        seen = set()
        for item in v:
            s = item.strip()
            if s and s not in seen:
                seen.add(s)
                cleaned.append(s)
        if not cleaned:
            raise ValueError("At least one bacterial species must be selected.")
        return cleaned

    @field_validator("address_locality_district")
    @classmethod
    def strip_address(cls, v: str) -> str:
        s = v.strip()
        if len(s) < 2:
            raise ValueError("Please enter a valid address, locality, or district.")
        return s

    @model_validator(mode="after")
    def validate_other_species_and_age(self) -> "PredictionRequest":
        if "Other" in self.bacterial_species:
            if not self.other_species_name or not self.other_species_name.strip():
                raise ValueError("Please specify the bacterial species name when 'Other' is selected.")
            self.other_species_name = self.other_species_name.strip()
        return self


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_name: Optional[str] = None
    model_version: Optional[str] = None


class PredictionResponse(BaseModel):
    model_info: Dict[str, Any]
    patient_inputs: Dict[str, Any]
    predictions_by_species: List[Dict[str, Any]]
