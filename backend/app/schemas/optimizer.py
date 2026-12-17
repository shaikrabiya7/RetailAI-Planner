from pydantic import BaseModel, Field


class OptimizeRequest(BaseModel):
    budget: float = Field(default=1200.0, ge=100.0, le=50000.0)
    max_campaigns: int = Field(default=15, ge=1, le=100)
    min_margin_pct: float = Field(default=28.0, ge=5.0, le=60.0)
    category: str = Field(default="All", max_length=60)
