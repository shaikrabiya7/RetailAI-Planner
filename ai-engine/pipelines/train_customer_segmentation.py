"""Data cleaning, feature engineering, K-Means training, evaluation, and model export."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "ai-engine"))

from models.kmeans_segmentation import (  # noqa: E402
    KMeansModel,
    StandardScaler,
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)

RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
MODEL_PATH = PROJECT_ROOT / "ai-engine" / "models" / "customer_segmentation_kmeans.joblib"
METRICS_PATH = PROJECT_ROOT / "ai-engine" / "evaluation" / "segmentation_metrics.json"
CLEAN_CUSTOMERS_PATH = PROCESSED_DIR / "customers_clean.csv"
SEGMENTED_CUSTOMERS_PATH = PROCESSED_DIR / "customer_segments.csv"

FEATURE_COLUMNS = [
    "age",
    "spending",
    "purchase_frequency",
    "avg_order_value",
    "recency_days",
]

REFERENCE_DATE = pd.Timestamp("2026-12-14")


def load_and_clean_data() -> tuple[pd.DataFrame, dict]:
    """Load customers.csv and transactions.csv, clean nulls/duplicates/outliers, and engineer RFM features."""
    customers_raw = pd.read_csv(RAW_DIR / "customers.csv")
    transactions_raw = pd.read_csv(RAW_DIR / "transactions.csv")

    initial_customers = len(customers_raw)
    initial_txns = len(transactions_raw)

    # Clean customers
    customers = customers_raw.copy()
    customers["customer_id"] = customers["customer_id"].astype(str).str.strip()
    customers["location"] = customers["location"].astype(str).str.strip()
    customers["preferred_category"] = customers["preferred_category"].astype(str).str.strip()
    customers = customers.drop_duplicates(subset=["customer_id"])

    for col in ("age", "spending", "purchase_frequency"):
        customers[col] = pd.to_numeric(customers[col], errors="coerce")
        customers[col] = customers[col].fillna(customers[col].median())

    customers["age"] = customers["age"].clip(lower=18, upper=90)
    customers["spending"] = customers["spending"].clip(lower=0.0)
    customers["purchase_frequency"] = customers["purchase_frequency"].clip(lower=1)

    # Clean transactions
    txns = transactions_raw.copy()
    txns["customer_id"] = txns["customer_id"].astype(str).str.strip()
    txns["product_id"] = txns["product_id"].astype(str).str.strip()
    txns = txns.drop_duplicates(subset=["transaction_id"])
    txns["date"] = pd.to_datetime(txns["date"], errors="coerce")
    txns["quantity"] = pd.to_numeric(txns["quantity"], errors="coerce").fillna(1).clip(lower=1)
    txns["purchase_amount"] = pd.to_numeric(txns["purchase_amount"], errors="coerce").fillna(0.0).clip(lower=0.0)
    txns = txns.dropna(subset=["date"])

    # Aggregate customer transaction behavior
    txn_agg = (
        txns.groupby("customer_id", as_index=False)
        .agg(
            txn_count=("transaction_id", "count"),
            txn_units=("quantity", "sum"),
            txn_spend=("purchase_amount", "sum"),
            last_txn_date=("date", "max"),
        )
    )
    txn_agg["recency_days"] = (REFERENCE_DATE - txn_agg["last_txn_date"]).dt.days.clip(lower=0)

    merged = customers.merge(txn_agg, on="customer_id", how="left")
    merged["txn_count"] = merged["txn_count"].fillna(0).astype(int)
    merged["txn_units"] = merged["txn_units"].fillna(0).astype(int)
    merged["txn_spend"] = merged["txn_spend"].fillna(0.0)
    merged["recency_days"] = merged["recency_days"].fillna(merged["recency_days"].median())

    # Derive avg_order_value preferring observed transactions where available
    merged["avg_order_value"] = np.where(
        merged["txn_count"] > 0,
        merged["txn_spend"] / merged["txn_count"],
        merged["spending"] / merged["purchase_frequency"],
    )

    # Winsorize 1st-99th percentiles on monetary/frequency features to protect centroids from extreme leverage
    clipped_outliers = 0
    for col in ("spending", "avg_order_value"):
        low, high = merged[col].quantile([0.01, 0.99])
        outliers_mask = (merged[col] < low) | (merged[col] > high)
        clipped_outliers += int(outliers_mask.sum())
        merged[col] = merged[col].clip(lower=low, upper=high)

    merged["spending"] = merged["spending"].round(2)
    merged["avg_order_value"] = merged["avg_order_value"].round(2)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    merged.to_csv(CLEAN_CUSTOMERS_PATH, index=False)

    cleaning_report = {
        "raw_customers": initial_customers,
        "cleaned_customers": len(merged),
        "raw_transactions": initial_txns,
        "cleaned_transactions": len(txns),
        "outliers_winsorized": clipped_outliers,
        "features": FEATURE_COLUMNS,
    }
    return merged, cleaning_report


def label_clusters(df: pd.DataFrame) -> list[dict]:
    """Assign descriptive retail segment labels dynamically from learned cluster centroids."""
    grouped = (
        df.groupby("cluster_id", as_index=False)
        .agg(
            customer_count=("customer_id", "count"),
            avg_age=("age", "mean"),
            avg_spending=("spending", "mean"),
            avg_frequency=("purchase_frequency", "mean"),
            avg_order_value=("avg_order_value", "mean"),
            avg_recency_days=("recency_days", "mean"),
            top_category=("preferred_category", lambda s: s.mode().iloc[0] if not s.mode().empty else "Beverages"),
        )
    )

    # Rank clusters from highest to lowest mean spending so naming reflects real cluster behavior
    grouped = grouped.sort_values(
        by=["avg_spending", "avg_frequency"], ascending=[False, False]
    ).reset_index(drop=True)

    preset_names = [
        ("High-Value Loyalists", "Loyalty Points 2x", "Low (0.8)", "emerald"),
        ("Deal-Seeking Families", "Multi-Buy Bundles", "High (2.1)", "indigo"),
        ("Weekend Stock-Up", "$5 Off $25+", "Medium (1.4)", "indigo"),
        ("Occasional / Churn-Risk", "20% Win-Back Coupon", "Very High (2.5)", "amber"),
        ("Emerging Value Shoppers", "15% Category Intro", "High (1.9)", "indigo"),
        ("Low-Engagement Browsers", "Flash Bundle Offer", "Very High (2.3)", "amber"),
    ]

    profiles = []
    for rank, row in grouped.iterrows():
        avg_recency = float(row["avg_recency_days"])
        if rank == 0:
            name, mechanic, elasticity, tone = preset_names[0]
        elif avg_recency >= 60.0 or rank == len(grouped) - 1:
            name, mechanic, elasticity, tone = preset_names[3]
        else:
            name, mechanic, elasticity, tone = preset_names[min(rank, len(preset_names) - 1)]
        profiles.append(
            {
                "cluster_id": int(row["cluster_id"]),
                "segment_name": name,
                "recommended_mechanic": mechanic,
                "elasticity_label": elasticity,
                "tone": tone,
                "customer_count": int(row["customer_count"]),
                "share_pct": round((int(row["customer_count"]) / len(df)) * 100.0, 1),
                "avg_age": round(float(row["avg_age"]), 1),
                "avg_spending": round(float(row["avg_spending"]), 2),
                "avg_frequency": round(float(row["avg_frequency"]), 1),
                "avg_order_value": round(float(row["avg_order_value"]), 2),
                "avg_recency_days": round(float(row["avg_recency_days"]), 1),
                "top_category": str(row["top_category"]),
            }
        )
    return profiles


def train_and_evaluate() -> dict:
    """Run preprocessing, evaluate k=2..6, train final K-Means model, and save artifacts."""
    df, cleaning_report = load_and_clean_data()
    X_raw = df[FEATURE_COLUMNS].to_numpy(dtype=np.float64)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_raw)

    k_candidates = [2, 3, 4, 5, 6]
    k_evaluations = []
    fitted_models: dict[int, KMeansModel] = {}

    for k in k_candidates:
        model = KMeansModel(n_clusters=k, n_init=25, max_iter=300, random_state=42)
        model.fit(X_scaled)
        sil = silhouette_score(X_scaled, model.labels_)
        dbi = davies_bouldin_score(X_scaled, model.labels_, model.cluster_centers_)
        chi = calinski_harabasz_score(X_scaled, model.labels_, model.cluster_centers_)
        k_evaluations.append(
            {
                "k": k,
                "inertia": round(model.inertia_, 2),
                "silhouette_score": round(sil, 4),
                "davies_bouldin_index": round(dbi, 4),
                "calinski_harabasz_index": round(chi, 2),
            }
        )
        fitted_models[k] = model

    # Choose optimal k >= 3 with highest silhouette score for actionable retail segments
    actionable = [item for item in k_evaluations if item["k"] >= 3]
    best_eval = max(actionable, key=lambda item: item["silhouette_score"])
    best_k = best_eval["k"]
    best_model = fitted_models[best_k]

    df["cluster_id"] = best_model.labels_
    cluster_profiles = label_clusters(df)
    profile_by_id = {p["cluster_id"]: p["segment_name"] for p in cluster_profiles}
    df["segment_name"] = df["cluster_id"].map(profile_by_id)
    df.to_csv(SEGMENTED_CUSTOMERS_PATH, index=False)

    artifact = {
        "model_type": "KMeans++",
        "version": "1.0.0",
        "n_clusters": best_k,
        "feature_columns": FEATURE_COLUMNS,
        "scaler_mean": scaler.mean_,
        "scaler_scale": scaler.scale_,
        "cluster_centers": best_model.cluster_centers_,
        "inertia": best_eval["inertia"],
        "evaluation": best_eval,
        "k_evaluations": k_evaluations,
        "cleaning_report": cleaning_report,
        "cluster_profiles": cluster_profiles,
        "default_avg_order_value": round(float(df["avg_order_value"].median()), 2),
        "default_recency_days": round(float(df["recency_days"].median()), 1),
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, MODEL_PATH)

    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    summary_json = {
        "model_type": artifact["model_type"],
        "best_k": best_k,
        "evaluation": best_eval,
        "k_evaluations": k_evaluations,
        "cleaning_report": cleaning_report,
        "cluster_profiles": cluster_profiles,
        "model_path": str(MODEL_PATH),
    }
    METRICS_PATH.write_text(json.dumps(summary_json, indent=2), encoding="utf-8")
    return summary_json


if __name__ == "__main__":
    results = train_and_evaluate()
    print(json.dumps(results, indent=2))
