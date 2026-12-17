from fastapi import APIRouter, HTTPException

from app.schemas.inventory import InventoryPredictRequest
from app.services import inventory_service

router = APIRouter(prefix="/api/inventory", tags=["inventory"])


@router.get("/summary")
def get_inventory_summary():
    """Return rule-based inventory thresholds, evaluation metrics, and 100-SKU analysis."""
    try:
        return inventory_service.get_inventory_summary()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/predict")
def predict_inventory(payload: InventoryPredictRequest):
    """Evaluate rule-based inventory risk and replenishment action for a SKU or custom scenario."""
    try:
        return inventory_service.predict_inventory_rule(
            product_id=payload.product_id,
            stock_level=payload.stock_level,
            reorder_point=payload.reorder_point,
            avg_daily_demand=payload.avg_daily_demand,
            promo_discount_pct=payload.promo_discount_pct,
            unit_cost=payload.unit_cost,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
