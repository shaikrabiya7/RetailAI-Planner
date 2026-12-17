from pydantic import BaseModel, Field


class DemandPredictRequest(BaseModel):
    product_id: str = Field(..., min_length=4, max_length=20)
    region: str = Field(..., min_length=2, max_length=40)
    month: int = Field(..., ge=1, le=12)
    promo_discount_pct: float = Field(default=0.0, ge=0.0, le=50.0)


class DemandPredictResponse(BaseModel):
    product_id: str
    product_name: str
    category: str
    region: str
    month: int
    promo_discount_pct: float
    unit_price: float
    effective_price: float
    predicted_units: float
    predicted_revenue: float
    baseline_units: float
    promo_delta_units: float
    stock_level: float
    stock_coverage_ok: bool
    model_type: str
