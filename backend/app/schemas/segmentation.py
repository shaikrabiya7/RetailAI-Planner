from pydantic import BaseModel, Field


class CustomerPredictRequest(BaseModel):
    age: int = Field(..., ge=18, le=90)
    spending: float = Field(..., ge=0.0, le=100000.0)
    purchase_frequency: int = Field(..., ge=1, le=500)
    avg_order_value: float | None = Field(default=None, gt=0.0, le=10000.0)
    recency_days: float | None = Field(default=None, ge=0.0, le=3650.0)


class CustomerPredictResponse(BaseModel):
    cluster_id: int
    segment_name: str
    recommended_mechanic: str
    elasticity_label: str
    distance_to_centroid: float
    cluster_distances: dict[str, float]
    features_used: dict[str, float]
    cluster_benchmark: dict
