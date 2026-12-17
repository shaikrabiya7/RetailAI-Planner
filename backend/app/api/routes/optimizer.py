from fastapi import APIRouter, HTTPException

from app.schemas.optimizer import OptimizeRequest
from app.services import optimizer_service

router = APIRouter(prefix="/api/optimizer", tags=["optimizer"])


@router.get("/summary")
def get_optimizer_summary():
    """Return calibrated category elasticities, evaluation comparison, and sensitivity curve."""
    try:
        return optimizer_service.get_optimizer_summary()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/optimize")
def optimize_promotions(payload: OptimizeRequest):
    """Solve MILP optimization for optimal SKU discount allocation under constraints."""
    try:
        return optimizer_service.run_optimization(
            budget=payload.budget,
            max_campaigns=payload.max_campaigns,
            min_margin_pct=payload.min_margin_pct,
            category=payload.category,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
