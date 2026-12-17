from fastapi import APIRouter, HTTPException

from app.schemas.segmentation import CustomerPredictRequest, CustomerPredictResponse
from app.services import segmentation_service

router = APIRouter(prefix="/api/segmentation", tags=["segmentation"])


@router.get("/summary")
def get_segmentation_summary():
    """Return actual K-Means model evaluation metrics and learned cluster profiles."""
    try:
        return segmentation_service.get_segmentation_summary()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/predict", response_model=CustomerPredictResponse)
def predict_customer_segment(payload: CustomerPredictRequest):
    """Predict the customer segment using the saved K-Means clustering model."""
    try:
        return segmentation_service.predict_customer_segment(
            age=payload.age,
            spending=payload.spending,
            purchase_frequency=payload.purchase_frequency,
            avg_order_value=payload.avg_order_value,
            recency_days=payload.recency_days,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
