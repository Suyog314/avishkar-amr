"""Prediction endpoint connected to the serialized ML pipeline."""

from fastapi import APIRouter, HTTPException
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services.ml_service import ml_service
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api", tags=["Predictions"])


@router.post("/predict", response_model=PredictionResponse)
def predict_amr(request: PredictionRequest) -> PredictionResponse:
    """Run MDR and CLSI-aligned antibiotic resistance inference for each selected species."""
    try:
        output = ml_service.predict(request)
        return PredictionResponse(**output)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected error during AMR prediction")
        raise HTTPException(status_code=500, detail="Internal inference error.") from exc
