from fastapi import APIRouter, HTTPException

from app.schemas.forecast import DemandPredictRequest, DemandPredictResponse
from app.services import forecast_service

router = APIRouter(prefix="/api/forecast", tags=["forecast"])


@router.get("/summary")
def get_forecast_summary():
    """Return actual XGBoost evaluation metrics, feature importances, and category breakdown."""
    try:
        return forecast_service.get_forecast_summary()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/predict", response_model=DemandPredictResponse)
def predict_demand(payload: DemandPredictRequest):
    """Predict monthly unit demand and revenue using the trained XGBoost model."""
    try:
        return forecast_service.predict_demand(
            product_id=payload.product_id,
            region=payload.region,
            month=payload.month,
            promo_discount_pct=payload.promo_discount_pct,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
