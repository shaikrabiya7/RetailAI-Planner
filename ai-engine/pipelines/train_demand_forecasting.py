"""Clean, preprocess, train, evaluate, and save an XGBoost demand prediction model."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
MODEL_UBJ_PATH = PROJECT_ROOT / "ai-engine" / "models" / "demand_xgboost.ubj"
MODEL_META_PATH = PROJECT_ROOT / "ai-engine" / "models" / "demand_xgboost_meta.joblib"
METRICS_PATH = PROJECT_ROOT / "ai-engine" / "evaluation" / "demand_metrics.json"
CLEAN_FEATURES_PATH = PROCESSED_DIR / "demand_features_clean.csv"


def load_and_preprocess() -> tuple[pd.DataFrame, dict, dict]:
    """Load regional_sales, products, inventory, campaigns, and transactions CSVs and engineer features."""
    regional = pd.read_csv(RAW_DIR / "regional_sales.csv")
    products = pd.read_csv(RAW_DIR / "products.csv")
    inventory = pd.read_csv(RAW_DIR / "inventory.csv")
    campaigns = pd.read_csv(RAW_DIR / "campaigns.csv")
    transactions = pd.read_csv(RAW_DIR / "transactions.csv")

    raw_rows = len(regional)

    # Clean regional_sales
    regional = regional.copy()
    regional["region"] = regional["region"].astype(str).str.strip()
    regional["city"] = regional["city"].astype(str).str.strip()
    regional["product_id"] = regional["product_id"].astype(str).str.strip()
    regional["date"] = pd.to_datetime(regional["date"], errors="coerce")
    regional["sales_quantity"] = pd.to_numeric(regional["sales_quantity"], errors="coerce")
    regional["revenue"] = pd.to_numeric(regional["revenue"], errors="coerce")
    regional = regional.dropna(subset=["date", "sales_quantity", "revenue"])
    regional = regional.drop_duplicates(subset=["region", "city", "product_id", "date"])
    regional["sales_quantity"] = regional["sales_quantity"].clip(lower=1)
    regional["month"] = regional["date"].dt.month
    regional["quarter"] = regional["date"].dt.quarter

    # Clean products & inventory
    products = products.drop_duplicates(subset=["product_id"]).copy()
    for col in ("price", "cost_price", "profit_margin"):
        products[col] = pd.to_numeric(products[col], errors="coerce").fillna(products[col].median())

    inventory = inventory.drop_duplicates(subset=["product_id"]).copy()
    for col in ("stock_level", "reorder_point"):
        inventory[col] = pd.to_numeric(inventory[col], errors="coerce").fillna(inventory[col].median())

    # Aggregate observed monthly transaction units per product
    txns = transactions.copy()
    txns["date"] = pd.to_datetime(txns["date"], errors="coerce")
    txns = txns.dropna(subset=["date"])
    txns["month"] = txns["date"].dt.month
    txns["quantity"] = pd.to_numeric(txns["quantity"], errors="coerce").fillna(1)
    txn_monthly = (
        txns.groupby(["product_id", "month"], as_index=False)
        .agg(txn_month_units=("quantity", "sum"))
    )

    # Expand active/completed campaign discounts per product-month
    cmp_df = campaigns[campaigns["status"].isin(["Completed", "Active"])].copy()
    cmp_df["start_date"] = pd.to_datetime(cmp_df["start_date"], errors="coerce")
    cmp_df["end_date"] = pd.to_datetime(cmp_df["end_date"], errors="coerce")
    cmp_df["discount_pct"] = pd.to_numeric(cmp_df["discount_pct"], errors="coerce").fillna(0)
    cmp_records = []
    for _, row in cmp_df.iterrows():
        if pd.isna(row["start_date"]) or pd.isna(row["end_date"]):
            continue
        for m in range(row["start_date"].month, row["end_date"].month + 1):
            cmp_records.append(
                {
                    "product_id": row["product_id"],
                    "month": m,
                    "promo_discount_pct": float(row["discount_pct"]),
                }
            )
    cmp_monthly = (
        pd.DataFrame(cmp_records)
        .groupby(["product_id", "month"], as_index=False)
        .agg(promo_discount_pct=("promo_discount_pct", "max"))
        if cmp_records
        else pd.DataFrame(columns=["product_id", "month", "promo_discount_pct"])
    )

    # Merge datasets
    df = (
        regional.merge(
            products[["product_id", "name", "category", "price", "cost_price", "profit_margin"]],
            on="product_id",
            how="left",
        )
        .merge(
            inventory[["product_id", "stock_level", "reorder_point"]],
            on="product_id",
            how="left",
        )
        .merge(txn_monthly, on=["product_id", "month"], how="left")
        .merge(cmp_monthly, on=["product_id", "month"], how="left")
    )

    df["txn_month_units"] = df["txn_month_units"].fillna(0.0)
    df["promo_discount_pct"] = df["promo_discount_pct"].fillna(0.0)
    df["stock_ratio"] = (df["stock_level"] / df["reorder_point"].replace(0, 1)).round(4)

    # Cyclical seasonality features
    df["month_sin"] = np.sin(2.0 * np.pi * df["month"] / 12.0)
    df["month_cos"] = np.cos(2.0 * np.pi * df["month"] / 12.0)

    # Encode categorical variables deterministically
    regions = sorted(df["region"].unique().tolist())
    categories = sorted(df["category"].unique().tolist())
    region_map = {r: idx for idx, r in enumerate(regions)}
    category_map = {c: idx for idx, c in enumerate(categories)}

    df["region_code"] = df["region"].map(region_map)
    df["category_code"] = df["category"].map(category_map)

    # One-hot columns for region and category to maximize linear/tree expressiveness
    for r in regions:
        df[f"region_{r}"] = (df["region"] == r).astype(float)
    for c in categories:
        df[f"category_{c}"] = (df["category"] == c).astype(float)

    # Product average historical monthly volume as a clean SKU scale anchor
    sku_avg = df.groupby("product_id")["sales_quantity"].transform("mean")
    df["sku_avg_monthly_units"] = sku_avg.round(2)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_FEATURES_PATH, index=False)

    # Build lookup dictionaries for inference
    product_lookup = {}
    for pid, grp in df.groupby("product_id"):
        first = grp.iloc[0]
        product_lookup[str(pid)] = {
            "product_id": str(pid),
            "name": str(first["name"]),
            "category": str(first["category"]),
            "price": float(first["price"]),
            "cost_price": float(first["cost_price"]),
            "profit_margin": float(first["profit_margin"]),
            "stock_level": float(first["stock_level"]),
            "reorder_point": float(first["reorder_point"]),
            "stock_ratio": float(first["stock_ratio"]),
            "sku_avg_monthly_units": float(first["sku_avg_monthly_units"]),
        }

    txn_lookup = {
        (str(row["product_id"]), int(row["month"])): float(row["txn_month_units"])
        for _, row in txn_monthly.iterrows()
    }

    cleaning_report = {
        "raw_regional_rows": raw_rows,
        "cleaned_rows": len(df),
        "unique_products": len(product_lookup),
        "regions": regions,
        "categories": categories,
        "transactions_rows": len(txns),
        "campaigns_linked": len(cmp_df),
    }

    lookups = {
        "regions": regions,
        "categories": categories,
        "region_map": region_map,
        "category_map": category_map,
        "product_lookup": product_lookup,
        "txn_lookup": txn_lookup,
    }
    return df, cleaning_report, lookups


def train_and_evaluate() -> dict:
    """Split train/test, train XGBoost regressor, evaluate metrics, and save model artifacts."""
    df, cleaning_report, lookups = load_and_preprocess()

    feature_cols = (
        [
            "month",
            "quarter",
            "month_sin",
            "month_cos",
            "price",
            "cost_price",
            "profit_margin",
            "stock_level",
            "reorder_point",
            "stock_ratio",
            "txn_month_units",
            "promo_discount_pct",
            "sku_avg_monthly_units",
            "region_code",
            "category_code",
        ]
        + [f"region_{r}" for r in lookups["regions"]]
        + [f"category_{c}" for c in lookups["categories"]]
    )

    # Reproducible 80/20 train/test split across all observations
    rng = np.random.default_rng(42)
    indices = np.arange(len(df))
    rng.shuffle(indices)
    split_idx = int(len(df) * 0.8)
    train_idx, test_idx = indices[:split_idx], indices[split_idx:]

    X_train = df.iloc[train_idx][feature_cols].to_numpy(dtype=np.float32)
    y_train = df.iloc[train_idx]["sales_quantity"].to_numpy(dtype=np.float32)
    X_test = df.iloc[test_idx][feature_cols].to_numpy(dtype=np.float32)
    y_test = df.iloc[test_idx]["sales_quantity"].to_numpy(dtype=np.float32)

    dtrain = xgb.DMatrix(X_train, label=y_train, feature_names=feature_cols)
    dtest = xgb.DMatrix(X_test, label=y_test, feature_names=feature_cols)

    params = {
        "objective": "reg:squarederror",
        "eval_metric": "rmse",
        "max_depth": 5,
        "learning_rate": 0.05,
        "subsample": 0.85,
        "colsample_bytree": 0.85,
        "min_child_weight": 3,
        "reg_alpha": 0.1,
        "reg_lambda": 1.0,
        "seed": 42,
    }

    booster = xgb.train(
        params=params,
        dtrain=dtrain,
        num_boost_round=500,
        evals=[(dtrain, "train"), (dtest, "test")],
        early_stopping_rounds=30,
        verbose_eval=False,
    )

    y_pred = np.clip(booster.predict(dtest), 0.0, None)
    errors = y_test - y_pred
    mae = float(np.mean(np.abs(errors)))
    rmse = float(np.sqrt(np.mean(errors ** 2)))
    ss_res = float(np.sum(errors ** 2))
    ss_tot = float(np.sum((y_test - np.mean(y_test)) ** 2))
    r2 = float(1.0 - (ss_res / ss_tot)) if ss_tot > 0 else 0.0
    wape = float((np.sum(np.abs(errors)) / np.sum(np.abs(y_test))) * 100.0)
    accuracy_pct = round(max(0.0, 100.0 - wape), 2)

    # Feature importances by gain
    gain_scores = booster.get_score(importance_type="gain")
    total_gain = sum(gain_scores.values()) or 1.0
    feature_importances = sorted(
        [
            {"feature": feat, "importance_pct": round((gain / total_gain) * 100.0, 2)}
            for feat, gain in gain_scores.items()
        ],
        key=lambda item: item["importance_pct"],
        reverse=True,
    )[:10]

    # Category holdout evaluation breakdown
    test_df = df.iloc[test_idx][["category", "sales_quantity"]].copy()
    test_df["predicted_quantity"] = y_pred
    category_eval = []
    for cat, grp in test_df.groupby("category"):
        actual_sum = float(grp["sales_quantity"].sum())
        pred_sum = float(grp["predicted_quantity"].sum())
        cat_mae = float(np.mean(np.abs(grp["sales_quantity"] - grp["predicted_quantity"])))
        cat_wape = float(
            (np.sum(np.abs(grp["sales_quantity"] - grp["predicted_quantity"])) / actual_sum) * 100.0
        )
        category_eval.append(
            {
                "category": str(cat),
                "test_records": int(len(grp)),
                "actual_units": int(round(actual_sum)),
                "predicted_units": int(round(pred_sum)),
                "mae": round(cat_mae, 2),
                "accuracy_pct": round(max(0.0, 100.0 - cat_wape), 2),
            }
        )
    category_eval.sort(key=lambda item: item["actual_units"], reverse=True)

    # Save native XGBoost model & metadata bundle
    MODEL_UBJ_PATH.parent.mkdir(parents=True, exist_ok=True)
    booster.save_model(str(MODEL_UBJ_PATH))

    evaluation = {
        "train_samples": int(len(train_idx)),
        "test_samples": int(len(test_idx)),
        "best_iteration": int(booster.best_iteration),
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "r2": round(r2, 4),
        "wape_pct": round(wape, 2),
        "accuracy_pct": accuracy_pct,
    }

    meta_bundle = {
        "model_type": f"XGBoost Regressor (v{xgb.__version__})",
        "feature_columns": feature_cols,
        "evaluation": evaluation,
        "feature_importances": feature_importances,
        "category_evaluation": category_eval,
        "cleaning_report": cleaning_report,
        "lookups": lookups,
    }
    joblib.dump(meta_bundle, MODEL_META_PATH)

    summary_json = {
        "model_type": meta_bundle["model_type"],
        "evaluation": evaluation,
        "feature_importances": feature_importances,
        "category_evaluation": category_eval,
        "cleaning_report": cleaning_report,
        "model_file": str(MODEL_UBJ_PATH),
        "meta_file": str(MODEL_META_PATH),
    }
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(summary_json, indent=2), encoding="utf-8")
    return summary_json


if __name__ == "__main__":
    result = train_and_evaluate()
    print(json.dumps(result, indent=2))
