from typing import Literal
from pydantic import BaseModel, Field

PromotionStatus = Literal["Active", "Scheduled", "Draft"]


class PromotionBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    category: str = Field(..., min_length=1, max_length=60)
    mechanic: str = Field(..., min_length=1, max_length=80)
    window: str = Field(..., min_length=1, max_length=60)
    lift: str = "+12.4%"
    margin: str = "30.5%"
    status: PromotionStatus = "Draft"


class PromotionCreate(PromotionBase):
    pass


class PromotionUpdate(BaseModel):
    status: PromotionStatus


class Promotion(PromotionBase):
    id: str


class SimulationRequest(BaseModel):
    category: str
    discount_pct: int = Field(..., ge=5, le=35)


class SimulationResponse(BaseModel):
    category: str
    discount_pct: int
    projected_lift: float
    projected_margin: float
    margin_floor: float
    passes_guardrail: bool
