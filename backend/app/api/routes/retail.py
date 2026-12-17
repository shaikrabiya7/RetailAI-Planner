from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Query

from app.repositories import store
from app.schemas.promotion import (
    Promotion,
    PromotionCreate,
    PromotionUpdate,
)

router = APIRouter(prefix="/api", tags=["retailai"])


@router.get("/health")
def health_check():
    """Verify backend availability and return active planning cycle metadata."""
    return {
        "status": "connected",
        "service": "RetailAI-Planner Backend",
        "cycle": "Q4 2026",
        "stores": 248,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/dashboard")
def get_dashboard():
    """Return live dashboard KPIs, charts, ML insights, and campaigns from CSVs & models."""
    return store.get_dashboard_payload()


@router.get("/promotions", response_model=list[Promotion])
def list_promotions(
    status: str | None = Query(default=None),
    q: str | None = Query(default=None),
):
    """List promotions with optional status and search filtering."""
    items = store.list_promotions()
    if status and status != "All":
        items = [item for item in items if item["status"] == status]
    if q:
        needle = q.strip().lower()
        items = [
            item
            for item in items
            if needle in item["name"].lower()
            or needle in item["category"].lower()
            or needle in item["mechanic"].lower()
        ]
    return items


@router.post("/promotions", response_model=Promotion, status_code=201)
def create_promotion(payload: PromotionCreate):
    """Create and persist a new promotional campaign."""
    return store.add_promotion(payload.model_dump())


@router.patch("/promotions/{promo_id}", response_model=Promotion)
def patch_promotion_status(promo_id: str, payload: PromotionUpdate):
    """Update a promotion's lifecycle status."""
    updated = store.update_promotion_status(promo_id, payload.status)
    if updated is None:
        raise HTTPException(status_code=404, detail="Promotion not found")
    return updated


@router.delete("/promotions/{promo_id}", status_code=204)
def remove_promotion(promo_id: str):
    """Delete a promotion by ID."""
    if not store.delete_promotion(promo_id):
        raise HTTPException(status_code=404, detail="Promotion not found")


@router.get("/sections/{section_id}")
def get_section_data(section_id: str):
    """Return live CSV-backed metrics, columns, and rows for a sidebar section."""
    data = store.get_section_payload(section_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Section not found")
    return data
