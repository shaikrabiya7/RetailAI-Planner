"""Service loading the saved rule-based inventory engine for live SKU evaluation."""

from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import joblib

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODEL_PATH = PROJECT_ROOT / "ai-engine" / "models" / "inventory_rule_engine.joblib"
sys.path.insert(0, str(PROJECT_ROOT / "ai-engine"))

from models.inventory_rules import InventoryRuleEngine, RuleThresholds  # noqa: E402


@lru_cache(maxsize=1)
def _load_artifact() -> dict:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Saved inventory rule artifact not found at {MODEL_PATH}. Run train_inventory_analysis.py first."
        )
    return joblib.load(MODEL_PATH)


def get_inventory_summary() -> dict:
    """Return rule thresholds, evaluation metrics, portfolio totals, and all 100 SKU analyses."""
    artifact = _load_artifact()
    return {
        "model_type": artifact["model_type"],
        "thresholds": artifact["thresholds"],
        "cleaning_report": artifact["cleaning_report"],
        "evaluation": artifact["evaluation"],
        "portfolio_summary": artifact["portfolio_summary"],
        "sku_records": artifact["sku_records"],
    }


def predict_inventory_rule(
    product_id: str | None = None,
    stock_level: float | None = None,
    reorder_point: float | None = None,
    avg_daily_demand: float | None = None,
    promo_discount_pct: float | None = None,
    unit_cost: float | None = None,
) -> dict:
    """Evaluate inventory rules live from saved thresholds and SKU/custom inputs."""
    artifact = _load_artifact()
    thresholds = RuleThresholds(**artifact["thresholds"])
    engine = InventoryRuleEngine(thresholds=thresholds)

    sku_meta = None
    if product_id:
        pid = product_id.strip().upper()
        sku_meta = artifact["sku_lookup"].get(pid)
        if sku_meta is None:
            raise ValueError(f"Unknown product_id '{product_id}'.")

    resolved_stock = (
        float(stock_level)
        if stock_level is not None
        else float(sku_meta["stock_level"]) if sku_meta else 45.0
    )
    resolved_reorder = (
        float(reorder_point)
        if reorder_point is not None
        else float(sku_meta["reorder_point"]) if sku_meta else 40.0
    )
    resolved_demand = (
        float(avg_daily_demand)
        if avg_daily_demand is not None
        else float(sku_meta["avg_daily_demand"]) if sku_meta else 2.0
    )
    resolved_discount = (
        float(promo_discount_pct)
        if promo_discount_pct is not None
        else float(sku_meta["active_promo_discount"]) if sku_meta else 0.0
    )
    resolved_cost = (
        float(unit_cost)
        if unit_cost is not None
        else float(sku_meta["cost_price"]) if sku_meta else 5.0
    )

    result = engine.evaluate_sku(
        stock_level=resolved_stock,
        reorder_point=resolved_reorder,
        avg_daily_demand=resolved_demand,
        promo_discount_pct=resolved_discount,
        unit_cost=resolved_cost,
    )

    return {
        "product_id": sku_meta["product_id"] if sku_meta else "CUSTOM",
        "product_name": sku_meta["name"] if sku_meta else "Custom SKU Scenario",
        "category": sku_meta["category"] if sku_meta else "General",
        "warehouse": sku_meta["warehouse"] if sku_meta else "Central DC",
        "inputs": {
            "stock_level": resolved_stock,
            "reorder_point": resolved_reorder,
            "avg_daily_demand": resolved_demand,
            "promo_discount_pct": resolved_discount,
            "unit_cost": resolved_cost,
        },
        **result,
        "model_type": artifact["model_type"],
    }
