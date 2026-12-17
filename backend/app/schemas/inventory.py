from pydantic import BaseModel, Field


class InventoryPredictRequest(BaseModel):
    product_id: str | None = None
    stock_level: float | None = Field(default=None, ge=0.0, le=100000.0)
    reorder_point: float | None = Field(default=None, ge=1.0, le=50000.0)
    avg_daily_demand: float | None = Field(default=None, gt=0.0, le=5000.0)
    promo_discount_pct: float | None = Field(default=None, ge=0.0, le=50.0)
    unit_cost: float | None = Field(default=None, gt=0.0, le=5000.0)
