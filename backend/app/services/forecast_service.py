"""Service loading the trained XGBoost demand model for live inference."""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import xgboost as xgb

MODELS_DIR = Path(__file__).resolve().parents[3] / "ai-engine" / "models"
MODEL_UBJ_PATH = MODELS_DIR / "demand_xgboost.ubj"
MODEL_META_PATH = MODELS_DIR / "demand_xgboost_meta.joblib"


@lru_cache(maxsize=1)
def _load_bundle() -> tuple[xgb.Booster, dict]:
    if not MODEL_UBJ_PATH.exists() or not MODEL_META_PATH.exists():
        raise FileNotFoundError(
            "Trained XGBoost demand model not found. Run train_demand_forecasting.py first."
        )
    booster = xgb.Booster()
    booster.load_model(str(MODEL_UBJ_PATH))
    meta = joblib.load(MODEL_META_PATH)
    return booster, meta


def get_forecast_summary() -> dict:
    """Return actual XGBoost evaluation metrics, feature importances, and valid input options."""
    _, meta = _load_bundle()
    lookups = meta["lookups"]
    products = sorted(
        [
            {
                "product_id": p["product_id"],
                "name": p["name"],
                "category": p["category"],
                "price": p["price"],
            }
            for p in lookups["product_lookup"].values()
        ],
        key=lambda item: item["product_id"],
    )
    return {
        "model_type": meta["model_type"],
        "evaluation": meta["evaluation"],
        "feature_importances": meta["feature_importances"],
        "category_evaluation": meta["category_evaluation"],
        "cleaning_report": meta["cleaning_report"],
        "regions": lookups["regions"],
        "products": products,
    }


def _build_feature_row(
    meta: dict,
    product_info: dict,
    region: str,
    month: int,
    promo_discount_pct: float,
) -> np.ndarray:
    lookups = meta["lookups"]
    feature_cols = meta["feature_columns"]
    quarter = (month - 1) // 3 + 1
    angle = 2.0 * math.pi * month / 12.0
    txn_units = lookups["txn_lookup"].get((product_info["product_id"], month), 0.0)

    values = {
        "month": float(month),
        "quarter": float(quarter),
        "month_sin": math.sin(angle),
        "month_cos": math.cos(angle),
        "price": product_info["price"],
        "cost_price": product_info["cost_price"],
        "profit_margin": product_info["profit_margin"],
        "stock_level": product_info["stock_level"],
        "reorder_point": product_info["reorder_point"],
        "stock_ratio": product_info["stock_ratio"],
        "txn_month_units": txn_units,
        "promo_discount_pct": float(promo_discount_pct),
        "sku_avg_monthly_units": product_info["sku_avg_monthly_units"],
        "region_code": float(lookups["region_map"][region]),
        "category_code": float(lookups["category_map"][product_info["category"]]),
    }
    for r in lookups["regions"]:
        values[f"region_{r}"] = 1.0 if r == region else 0.0
    for c in lookups["categories"]:
        values[f"category_{c}"] = 1.0 if c == product_info["category"] else 0.0

    return np.array([[values[col] for col in feature_cols]], dtype=np.float32)


def predict_demand(
    product_id: str,
    region: str,
    month: int,
    promo_discount_pct: float = 0.0,
) -> dict:
    """Run live XGBoost Booster inference for the requested product, region, and month."""
    booster, meta = _load_bundle()
    lookups = meta["lookups"]
    feature_cols = meta["feature_columns"]

    pid = product_id.strip().upper()
    product_info = lookups["product_lookup"].get(pid)
    if product_info is None:
        raise ValueError(f"Unknown product_id '{product_id}'.")

    region_clean = region.strip()
    if region_clean not in lookups["region_map"]:
        raise ValueError(f"Unknown region '{region}'. Valid options: {lookups['regions']}")

    X_scenario = _build_feature_row(meta, product_info, region_clean, month, promo_discount_pct)
    X_baseline = _build_feature_row(meta, product_info, region_clean, month, 0.0)

    d_scenario = xgb.DMatrix(X_scenario, feature_names=feature_cols)
    d_baseline = xgb.DMatrix(X_baseline, feature_names=feature_cols)

    pred_units = max(0.0, float(booster.predict(d_scenario)[0]))
    base_units = max(0.0, float(booster.predict(d_baseline)[0]))

    effective_price = round(product_info["price"] * (1.0 - promo_discount_pct / 100.0), 2)
    pred_revenue = round(pred_units * effective_price, 2)

    return {
        "product_id": pid,
        "product_name": product_info["name"],
        "category": product_info["category"],
        "region": region_clean,
        "month": month,
        "promo_discount_pct": float(promo_discount_pct),
        "unit_price": round(product_info["price"], 2),
        "effective_price": effective_price,
        "predicted_units": round(pred_units, 1),
        "predicted_revenue": pred_revenue,
        "baseline_units": round(base_units, 1),
        "promo_delta_units": round(pred_units - base_units, 1),
        "stock_level": round(product_info["stock_level"], 0),
        "stock_coverage_ok": product_info["stock_level"] >= pred_units,
        "model_type": meta["model_type"],
    }
