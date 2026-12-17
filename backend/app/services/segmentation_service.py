"""Service loading the trained K-Means customer segmentation artifact for inference."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
from scipy.spatial.distance import cdist

MODEL_PATH = (
    Path(__file__).resolve().parents[3]
    / "ai-engine"
    / "models"
    / "customer_segmentation_kmeans.joblib"
)


@lru_cache(maxsize=1)
def _load_artifact() -> dict:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Trained K-Means model not found at {MODEL_PATH}. Run train_customer_segmentation.py first."
        )
    return joblib.load(MODEL_PATH)


def get_segmentation_summary() -> dict:
    """Return actual model evaluation metrics and learned cluster profiles."""
    artifact = _load_artifact()
    return {
        "model_type": artifact["model_type"],
        "version": artifact["version"],
        "n_clusters": artifact["n_clusters"],
        "feature_columns": artifact["feature_columns"],
        "evaluation": artifact["evaluation"],
        "k_evaluations": artifact["k_evaluations"],
        "cleaning_report": artifact["cleaning_report"],
        "cluster_profiles": artifact["cluster_profiles"],
    }


def predict_customer_segment(
    age: int,
    spending: float,
    purchase_frequency: int,
    avg_order_value: float | None = None,
    recency_days: float | None = None,
) -> dict:
    """Scale features with saved StandardScaler params and predict nearest K-Means centroid."""
    artifact = _load_artifact()

    resolved_aov = (
        float(avg_order_value)
        if avg_order_value is not None
        else round(float(spending) / float(purchase_frequency), 2)
    )
    resolved_recency = (
        float(recency_days)
        if recency_days is not None
        else float(artifact["default_recency_days"])
    )

    features_map = {
        "age": float(age),
        "spending": float(spending),
        "purchase_frequency": float(purchase_frequency),
        "avg_order_value": resolved_aov,
        "recency_days": resolved_recency,
    }
    vector = np.array(
        [[features_map[col] for col in artifact["feature_columns"]]],
        dtype=np.float64,
    )

    scaled = (vector - artifact["scaler_mean"]) / artifact["scaler_scale"]
    distances = cdist(scaled, artifact["cluster_centers"], metric="euclidean")[0]
    predicted_cluster_id = int(np.argmin(distances))

    profiles_by_id = {
        p["cluster_id"]: p for p in artifact["cluster_profiles"]
    }
    matched_profile = profiles_by_id[predicted_cluster_id]

    cluster_distances = {
        profiles_by_id[idx]["segment_name"]: round(float(dist), 4)
        for idx, dist in enumerate(distances)
    }

    return {
        "cluster_id": predicted_cluster_id,
        "segment_name": matched_profile["segment_name"],
        "recommended_mechanic": matched_profile["recommended_mechanic"],
        "elasticity_label": matched_profile["elasticity_label"],
        "distance_to_centroid": round(float(distances[predicted_cluster_id]), 4),
        "cluster_distances": cluster_distances,
        "features_used": features_map,
        "cluster_benchmark": matched_profile,
    }
