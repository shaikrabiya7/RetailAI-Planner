"""Clean CSVs, engineer inventory velocity features, evaluate rule engine, and save artifacts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "ai-engine"))

from models.inventory_rules import InventoryRuleEngine, RuleThresholds  # noqa: E402

RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
MODEL_PATH = PROJECT_ROOT / "ai-engine" / "models" / "inventory_rule_engine.joblib"
METRICS_PATH = PROJECT_ROOT / "ai-engine" / "evaluation" / "inventory_metrics.json"
CLEAN_INV_PATH = PROCESSED_DIR / "inventory_features_clean.csv"


def load_and_clean_inventory() -> tuple[pd.DataFrame, dict]:
    """Load inventory, products, transactions, regional_sales, and campaigns CSVs and engineer velocity."""
    inventory = pd.read_csv(RAW_DIR / "inventory.csv").drop_duplicates(subset=["product_id"]).copy()
    products = pd.read_csv(RAW_DIR / "products.csv").drop_duplicates(subset=["product_id"]).copy()
    transactions = pd.read_csv(RAW_DIR / "transactions.csv").drop_duplicates(subset=["transaction_id"]).copy()
    regional = pd.read_csv(RAW_DIR / "regional_sales.csv").drop_duplicates().copy()
    campaigns = pd.read_csv(RAW_DIR / "campaigns.csv").drop_duplicates(subset=["campaign_id"]).copy()

    inventory["stock_level"] = pd.to_numeric(inventory["stock_level"], errors="coerce").fillna(0).clip(lower=0)
    inventory["reorder_point"] = pd.to_numeric(inventory["reorder_point"], errors="coerce").fillna(40).clip(lower=1)
    inventory["stock_status"] = inventory["stock_status"].astype(str).str.strip()
    inventory["warehouse"] = inventory["warehouse"].astype(str).str.strip()

    for col in ("price", "cost_price", "profit_margin"):
        products[col] = pd.to_numeric(products[col], errors="coerce").fillna(products[col].median())

    transactions["date"] = pd.to_datetime(transactions["date"], errors="coerce")
    transactions["quantity"] = pd.to_numeric(transactions["quantity"], errors="coerce").fillna(1).clip(lower=1)
    transactions = transactions.dropna(subset=["date"])

    # Recent 30-day transaction velocity (Nov 15 - Dec 14, 2026)
    recent_txns = transactions[transactions["date"] >= pd.Timestamp("2026-11-14")]
    txn_30d = (
        recent_txns.groupby("product_id", as_index=False)
        .agg(txn_units_30d=("quantity", "sum"))
    )

    # Regional average daily baseline demand scaled to DC replenishment cycle
    regional["sales_quantity"] = pd.to_numeric(regional["sales_quantity"], errors="coerce").fillna(0)
    reg_daily = (
        regional.groupby("product_id", as_index=False)
        .agg(total_reg_units=("sales_quantity", "sum"))
    )
    reg_daily["reg_daily_demand"] = reg_daily["total_reg_units"] / (365.0 * 6.0)

    # Active or scheduled campaign discount exposure
    cmp_live = campaigns[campaigns["status"].isin(["Active", "Scheduled"])].copy()
    cmp_live["discount_pct"] = pd.to_numeric(cmp_live["discount_pct"], errors="coerce").fillna(0.0)
    cmp_disc = (
        cmp_live.groupby("product_id", as_index=False)
        .agg(active_promo_discount=("discount_pct", "max"))
    )

    df = (
        inventory.merge(
            products[["product_id", "name", "category", "price", "cost_price", "profit_margin"]],
            on="product_id",
            how="left",
        )
        .merge(txn_30d, on="product_id", how="left")
        .merge(reg_daily[["product_id", "reg_daily_demand"]], on="product_id", how="left")
        .merge(cmp_disc, on="product_id", how="left")
    )

    df["txn_units_30d"] = df["txn_units_30d"].fillna(0.0)
    df["reg_daily_demand"] = df["reg_daily_demand"].fillna(1.2)
    df["active_promo_discount"] = df["active_promo_discount"].fillna(0.0)

    # Blend 30-day transaction rate and regional baseline for smooth daily demand estimate
    df["avg_daily_demand"] = (
        0.5 * (df["txn_units_30d"] / 30.0) + 0.5 * df["reg_daily_demand"]
    ).clip(lower=0.5).round(2)
    df["inventory_value"] = (df["stock_level"] * df["cost_price"]).round(2)

    cleaning_report = {
        "inventory_records": len(df),
        "products_matched": int(df["name"].notna().sum()),
        "transactions_analyzed": len(transactions),
        "regional_rows_analyzed": len(regional),
        "active_or_scheduled_campaigns": len(cmp_live),
    }
    return df, cleaning_report


def evaluate_against_dc_labels(df: pd.DataFrame) -> dict:
    """Compute exact 3-class classification accuracy, macro F1, and confusion counts."""
    classes = ["Ready", "Low Cover", "At Risk"]
    y_true = df["stock_status"].tolist()
    y_pred = df["dc_status_equiv"].tolist()

    correct = sum(1 for t, p in zip(y_true, y_pred) if t == p)
    accuracy = round((correct / len(df)) * 100.0, 2) if len(df) > 0 else 0.0

    per_class = {}
    f1_list = []
    for cls in classes:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == cls and p == cls)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != cls and p == cls)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == cls and p != cls)
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        f1_list.append(f1)
        per_class[cls] = {
            "support": int(sum(1 for t in y_true if t == cls)),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        }

    return {
        "evaluated_skus": len(df),
        "dc_label_alignment_accuracy_pct": accuracy,
        "macro_f1": round(float(np.mean(f1_list)), 4),
        "per_class": per_class,
    }


def train_and_evaluate() -> dict:
    """Run cleaning, rule evaluation across all 100 SKUs, and save the rule engine artifact."""
    df, cleaning_report = load_and_clean_inventory()

    thresholds = RuleThresholds(
        lead_time_days=7.0,
        safety_buffer_days=10.0,
        overstock_days=45.0,
        target_cover_days=21.0,
        low_cover_ratio=1.25,
        overstock_ratio=2.20,
    )
    engine = InventoryRuleEngine(thresholds=thresholds)

    rule_outputs = [
        engine.evaluate_sku(
            stock_level=float(row["stock_level"]),
            reorder_point=float(row["reorder_point"]),
            avg_daily_demand=float(row["avg_daily_demand"]),
            promo_discount_pct=float(row["active_promo_discount"]),
            unit_cost=float(row["cost_price"]),
        )
        for _, row in df.iterrows()
    ]
    rule_df = pd.DataFrame(rule_outputs)
    enriched = pd.concat([df.reset_index(drop=True), rule_df], axis=1)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    enriched.to_csv(CLEAN_INV_PATH, index=False)

    classification_eval = evaluate_against_dc_labels(enriched)

    action_counts = enriched["recommended_action"].value_counts().to_dict()
    risk_counts = enriched["risk_status"].value_counts().to_dict()

    portfolio_summary = {
        "total_skus": int(len(enriched)),
        "total_stock_units": int(enriched["stock_level"].sum()),
        "total_inventory_value": round(float(enriched["inventory_value"].sum()), 2),
        "avg_days_of_cover": round(float(enriched["days_of_cover"].mean()), 1),
        "promo_eligible_skus": int(enriched["promo_eligible"].sum()),
        "total_recommended_reorder_units": int(enriched["recommended_reorder_qty"].sum()),
        "total_estimated_restock_cost": round(float(enriched["estimated_restock_cost"].sum()), 2),
        "risk_counts": {str(k): int(v) for k, v in risk_counts.items()},
        "action_counts": {str(k): int(v) for k, v in action_counts.items()},
    }

    sku_records = []
    # Sort critical items first, then low cover, overstock, optimal
    priority_order = {"Critical": 0, "High": 1, "Medium": 2, "Normal": 3}
    enriched_sorted = enriched.assign(
        _p_rank=enriched["priority"].map(priority_order).fillna(9)
    ).sort_values(by=["_p_rank", "days_of_cover", "product_id"])

    sku_lookup = {}
    for _, r in enriched_sorted.iterrows():
        rec = {
            "inventory_id": str(r["inventory_id"]),
            "product_id": str(r["product_id"]),
            "name": str(r["name"]),
            "category": str(r["category"]),
            "warehouse": str(r["warehouse"]),
            "stock_level": int(r["stock_level"]),
            "reorder_point": int(r["reorder_point"]),
            "avg_daily_demand": float(r["avg_daily_demand"]),
            "active_promo_discount": float(r["active_promo_discount"]),
            "cost_price": float(r["cost_price"]),
            "inventory_value": float(r["inventory_value"]),
            "risk_status": str(r["risk_status"]),
            "recommended_action": str(r["recommended_action"]),
            "priority": str(r["priority"]),
            "days_of_cover": float(r["days_of_cover"]),
            "recommended_reorder_qty": int(r["recommended_reorder_qty"]),
            "estimated_restock_cost": float(r["estimated_restock_cost"]),
            "promo_eligible": bool(r["promo_eligible"]),
            "triggered_rules": list(r["triggered_rules"]),
        }
        sku_records.append(rec)
        sku_lookup[rec["product_id"]] = rec

    artifact = {
        "model_type": "Rule-Based Inventory Analysis Engine",
        "version": "1.0.0",
        "thresholds": {
            "lead_time_days": thresholds.lead_time_days,
            "safety_buffer_days": thresholds.safety_buffer_days,
            "overstock_days": thresholds.overstock_days,
            "target_cover_days": thresholds.target_cover_days,
            "low_cover_ratio": thresholds.low_cover_ratio,
            "overstock_ratio": thresholds.overstock_ratio,
        },
        "cleaning_report": cleaning_report,
        "evaluation": classification_eval,
        "portfolio_summary": portfolio_summary,
        "sku_records": sku_records,
        "sku_lookup": sku_lookup,
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, MODEL_PATH)

    summary_json = {
        "model_type": artifact["model_type"],
        "thresholds": artifact["thresholds"],
        "cleaning_report": cleaning_report,
        "evaluation": classification_eval,
        "portfolio_summary": portfolio_summary,
        "sample_critical_skus": sku_records[:5],
        "model_file": str(MODEL_PATH),
    }
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(summary_json, indent=2), encoding="utf-8")
    return summary_json


if __name__ == "__main__":
    output = train_and_evaluate()
    print(json.dumps(output, indent=2))
