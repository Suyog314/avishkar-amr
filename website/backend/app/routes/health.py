"""Health and metadata endpoints."""

from fastapi import APIRouter
from app.schemas.prediction import HealthResponse
from app.services.ml_service import ml_service

router = APIRouter(prefix="/api", tags=["System & Metadata"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    meta = ml_service.predictor.metadata if ml_service.is_loaded else {}
    return HealthResponse(
        status="ok",
        model_loaded=ml_service.is_loaded,
        model_name=meta.get("selected_model_name"),
        model_version=meta.get("model_version"),
    )


@router.get("/metadata")
def get_metadata():
    """Return model metadata, supported species grouped by Proposal Section 5.5, and dropdown options."""
    return ml_service.get_metadata()
