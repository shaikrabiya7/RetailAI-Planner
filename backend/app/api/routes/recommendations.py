from fastapi import APIRouter, HTTPException

from app.schemas.recommendation import (
    RecommendationPredictRequest,
    RecommendationPredictResponse,
)
from app.services import recommendation_service

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.get("/summary")
def get_recommendation_summary():
    """Return collaborative filtering holdout metrics and learned affinity pairs."""
    try:
        return recommendation_service.get_recommendation_summary()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/predict", response_model=RecommendationPredictResponse)
def predict_recommendations(payload: RecommendationPredictRequest):
    """Generate live Top-N collaborative filtering recommendations for a customer or anchor product."""
    try:
        return recommendation_service.predict_recommendations(
            mode=payload.mode,
            customer_id=payload.customer_id,
            product_id=payload.product_id,
            top_n=payload.top_n,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
