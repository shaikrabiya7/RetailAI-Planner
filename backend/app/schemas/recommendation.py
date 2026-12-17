from typing import Literal
from pydantic import BaseModel, Field


class RecommendationPredictRequest(BaseModel):
    mode: Literal["customer", "product"] = "customer"
    customer_id: str | None = None
    product_id: str | None = None
    top_n: int = Field(default=5, ge=1, le=20)


class RecommendedProductItem(BaseModel):
    product_id: str
    name: str
    category: str
    price: float
    profit_margin: float
    stock_level: int
    stock_status: str
    score: float
    reason: str


class RecommendationPredictResponse(BaseModel):
    mode: Literal["customer", "product"]
    target_id: str
    target_label: str
    purchased_history: list[str]
    recommendations: list[RecommendedProductItem]
    model_type: str
