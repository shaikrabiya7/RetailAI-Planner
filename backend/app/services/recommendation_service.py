"""Service loading the trained Item-Based Collaborative Filtering model for live inference."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np

MODEL_PATH = (
    Path(__file__).resolve().parents[3]
    / "ai-engine"
    / "models"
    / "product_cf_model.joblib"
)


@lru_cache(maxsize=1)
def _load_artifact() -> dict:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Trained CF model not found at {MODEL_PATH}. Run train_recommendations.py first."
        )
    return joblib.load(MODEL_PATH)


def get_recommendation_summary() -> dict:
    """Return CF evaluation metrics, learned product affinity pairs, and valid IDs."""
    artifact = _load_artifact()
    products = sorted(
        [
            {
                "product_id": p["product_id"],
                "name": p["name"],
                "category": p["category"],
                "price": p["price"],
            }
            for p in artifact["product_catalog"].values()
        ],
        key=lambda item: item["product_id"],
    )
    customers = sorted(
        [
            {
                "customer_id": c["customer_id"],
                "location": c["location"],
                "preferred_category": c["preferred_category"],
            }
            for c in artifact["customer_catalog"].values()
        ],
        key=lambda item: item["customer_id"],
    )[:100]  # Expose first 100 for UI dropdown while accepting all 1,000 in /predict

    return {
        "model_type": artifact["model_type"],
        "evaluation": artifact["evaluation"],
        "cleaning_report": artifact["cleaning_report"],
        "top_pairs": artifact["top_pairs"],
        "products": products,
        "customers": customers,
    }


def predict_recommendations(
    mode: str = "customer",
    customer_id: str | None = None,
    product_id: str | None = None,
    top_n: int = 5,
) -> dict:
    """Compute live Top-N recommendations from the saved item-similarity and interaction matrices."""
    artifact = _load_artifact()
    R = artifact["user_item_matrix"]
    sim = artifact["item_similarity_matrix"]
    product_ids = artifact["product_ids"]
    product_catalog = artifact["product_catalog"]
    customer_catalog = artifact["customer_catalog"]

    if mode == "product":
        if not product_id:
            raise ValueError("product_id is required when mode='product'.")
        pid = product_id.strip().upper()
        p_idx = artifact["prod_idx_map"].get(pid)
        if p_idx is None:
            raise ValueError(f"Unknown product_id '{product_id}'.")

        anchor = product_catalog[pid]
        sim_scores = sim[p_idx].copy()
        sim_scores[p_idx] = -1.0
        top_indices = np.argsort(sim_scores)[::-1][:top_n]
        co_counts = ((R > 0).astype(np.int64).T @ (R > 0).astype(np.int64))[p_idx]

        recs = []
        for idx in top_indices:
            rec_pid = product_ids[int(idx)]
            item = product_catalog[rec_pid]
            score = max(0.0, float(sim_scores[int(idx)]))
            co_buyers = int(co_counts[int(idx)])
            recs.append(
                {
                    "product_id": item["product_id"],
                    "name": item["name"],
                    "category": item["category"],
                    "price": item["price"],
                    "profit_margin": item["profit_margin"],
                    "stock_level": item["stock_level"],
                    "stock_status": item["stock_status"],
                    "score": round(score, 4),
                    "reason": f"Co-purchased by {co_buyers} customers with {anchor['name']}",
                }
            )

        return {
            "mode": "product",
            "target_id": pid,
            "target_label": f"{anchor['name']} ({anchor['category']})",
            "purchased_history": [f"{pid} — {anchor['name']}"],
            "recommendations": recs,
            "model_type": artifact["model_type"],
        }

    # Personalized customer mode
    if not customer_id:
        raise ValueError("customer_id is required when mode='customer'.")
    cid = customer_id.strip().upper()
    u_idx = artifact["user_idx_map"].get(cid)
    if u_idx is None:
        raise ValueError(f"Unknown customer_id '{customer_id}'.")

    user_vec = R[u_idx]
    purchased_indices = np.where(user_vec > 0)[0]
    customer_info = customer_catalog[cid]
    purchased_history = [
        f"{product_ids[int(i)]} — {product_catalog[product_ids[int(i)]]['name']}"
        for i in purchased_indices[:8]
    ]

    if len(purchased_indices) == 0:
        # Cold-start customer fallback: rank by global buyer count
        pop_scores = np.array([product_catalog[pid]["buyer_count"] for pid in product_ids], dtype=np.float64)
        top_indices = np.argsort(pop_scores)[::-1][:top_n]
        recs = [
            {
                **product_catalog[product_ids[int(idx)]],
                "score": round(float(pop_scores[int(idx)]), 1),
                "reason": "Popular item fallback (no prior customer purchases)",
            }
            for idx in top_indices
        ]
    else:
        raw_scores = user_vec @ sim
        denom = (user_vec > 0).astype(np.float64) @ np.abs(sim)
        scores = np.divide(
            raw_scores,
            denom,
            out=np.zeros_like(raw_scores),
            where=denom > 1e-9,
        )
        scores = np.where(user_vec > 0, -1.0, scores)
        top_indices = np.argsort(scores)[::-1][:top_n]

        recs = []
        for idx in top_indices:
            rec_pid = product_ids[int(idx)]
            item = product_catalog[rec_pid]
            # Find the strongest anchor item from this customer's history
            contrib = user_vec[purchased_indices] * sim[purchased_indices, int(idx)]
            best_anchor_pos = int(purchased_indices[int(np.argmax(contrib))])
            anchor_name = product_catalog[product_ids[best_anchor_pos]]["name"]
            recs.append(
                {
                    "product_id": item["product_id"],
                    "name": item["name"],
                    "category": item["category"],
                    "price": item["price"],
                    "profit_margin": item["profit_margin"],
                    "stock_level": item["stock_level"],
                    "stock_status": item["stock_status"],
                    "score": round(max(0.0, float(scores[int(idx)])), 4),
                    "reason": f"Matches affinity with {anchor_name}",
                }
            )

    return {
        "mode": "customer",
        "target_id": cid,
        "target_label": f"{cid} ({customer_info['location']}, Prefers {customer_info['preferred_category']})",
        "purchased_history": purchased_history,
        "recommendations": recs,
        "model_type": artifact["model_type"],
    }
