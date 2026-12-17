"""Linear/Mixed-Integer Linear Programming (MILP) promotion optimization pipeline."""

from __future__ import annotations

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
MODEL_PATH = PROJECT_ROOT / "ai-engine" / "models" / "promo_optimizer_lp.joblib"
METRICS_PATH = PROJECT_ROOT / "ai-engine" / "evaluation" / "optimization_metrics.json"
CANDIDATES_PATH = PROCESSED_DIR / "promo_optimization_candidates.csv"

DISCOUNT_TIERS = [0, 10, 15, 20, 25]


def load_and_preprocess() -> tuple[pd.DataFrame, dict[str, float], dict]:
    """Clean CSVs, estimate empirical category price elasticity, and build SKU candidate table."""
    products = pd.read_csv(RAW_DIR / "products.csv").drop_duplicates(subset=["product_id"]).copy()
    inventory = pd.read_csv(RAW_DIR / "inventory.csv").drop_duplicates(subset=["product_id"]).copy()
    transactions = pd.read_csv(RAW_DIR / "transactions.csv").drop_duplicates(subset=["transaction_id"]).copy()
    campaigns = pd.read_csv(RAW_DIR / "campaigns.csv").drop_duplicates(subset=["campaign_id"]).copy()
    regional = pd.read_csv(RAW_DIR / "regional_sales.csv").drop_duplicates().copy()

    for col in ("price", "cost_price", "profit_margin"):
        products[col] = pd.to_numeric(products[col], errors="coerce").fillna(products[col].median())
    products["price"] = products["price"].clip(lower=0.5)
    products["cost_price"] = products["cost_price"].clip(lower=0.1)

    inventory["stock_level"] = pd.to_numeric(inventory["stock_level"], errors="coerce").fillna(0).clip(lower=0)
    inventory["reorder_point"] = pd.to_numeric(inventory["reorder_point"], errors="coerce").fillna(40).clip(lower=1)

    transactions["quantity"] = pd.to_numeric(transactions["quantity"], errors="coerce").fillna(1).clip(lower=1)
    transactions["purchase_amount"] = pd.to_numeric(transactions["purchase_amount"], errors="coerce").fillna(0.0)

    # Join transactions with product list price to estimate observed promo discount & unit lift
    txn_merged = transactions.merge(
        products[["product_id", "category", "price"]], on="product_id", how="inner"
    )
    txn_merged["unit_paid"] = txn_merged["purchase_amount"] / txn_merged["quantity"]
    txn_merged["implied_discount"] = np.clip(
        1.0 - (txn_merged["unit_paid"] / txn_merged["price"]), 0.0, 0.40
    )

    # Empirical category elasticity estimated from discounted vs non-discounted transaction quantities
    # plus observed campaign lift in campaigns.csv
    cmp_active = campaigns[campaigns["status"].isin(["Completed", "Active"])].merge(
        products[["product_id", "category", "price"]], on="product_id", how="inner"
    )
    cmp_active["discount_pct"] = pd.to_numeric(cmp_active["discount_pct"], errors="coerce").fillna(0.0)
    cmp_active["units_sold"] = pd.to_numeric(cmp_active["units_sold"], errors="coerce").fillna(0.0)

    # Monthly baseline demand per SKU from regional_sales (sum across cities / 12 months, scaled to 1 DC cycle)
    regional["sales_quantity"] = pd.to_numeric(regional["sales_quantity"], errors="coerce").fillna(0)
    sku_monthly = (
        regional.groupby("product_id", as_index=False)
        .agg(total_reg_units=("sales_quantity", "sum"))
    )
    # Scale to realistic single-campaign 2-week DC replenishment volume matching inventory stock levels
    sku_monthly["baseline_units"] = np.maximum(
        8.0, (sku_monthly["total_reg_units"] / 120.0).round(1)
    )

    # Estimate differentiated empirical category elasticity from discounted transactions & campaign lift
    category_elasticities: dict[str, float] = {}
    for cat, grp in txn_merged.groupby("category"):
        full_qty = float(grp.loc[grp["implied_discount"] < 0.03, "quantity"].mean())
        disc_mask = grp["implied_discount"] >= 0.05
        disc_qty = float(grp.loc[disc_mask, "quantity"].mean()) if disc_mask.any() else full_qty
        avg_disc = float(grp.loc[disc_mask, "implied_discount"].mean()) if disc_mask.any() else 0.15

        qty_response = (disc_qty - full_qty) / max(full_qty, 1.0)
        cat_cmp = cmp_active[cmp_active["category"] == cat]
        avg_cmp_roi = float(pd.to_numeric(cat_cmp["roi"], errors="coerce").fillna(2.5).mean()) if len(cat_cmp) > 0 else 2.5
        raw_elast = 1.15 + max(0.0, qty_response) * 1.4 + (avg_cmp_roi - 2.0) * 0.35 + avg_disc * 0.5
        category_elasticities[str(cat)] = round(float(np.clip(raw_elast, 1.10, 2.40)), 3)

    sku_df = (
        products.merge(
            inventory[["product_id", "warehouse", "stock_level", "reorder_point", "stock_status"]],
            on="product_id",
            how="left",
        )
        .merge(sku_monthly[["product_id", "baseline_units"]], on="product_id", how="left")
    )
    sku_df["baseline_units"] = sku_df["baseline_units"].fillna(18.0)
    sku_df["stock_level"] = sku_df["stock_level"].fillna(40).astype(int)
    sku_df["elasticity"] = sku_df["category"].map(category_elasticities).fillna(1.35)

    # Build candidate (sku, discount_tier) matrix
    candidate_rows = []
    for _, row in sku_df.iterrows():
        price = float(row["price"])
        cost = float(row["cost_price"])
        base_units = float(row["baseline_units"])
        elast = float(row["elasticity"])
        stock = int(row["stock_level"])

        for d in DISCOUNT_TIERS:
            promo_price = round(price * (1.0 - d / 100.0), 2)
            proj_units = round(base_units * (1.0 + elast * (d / 100.0)), 2)
            promo_cost = round((price - promo_price) * proj_units, 2)
            proj_revenue = round(promo_price * proj_units, 2)
            proj_profit = round((promo_price - cost) * proj_units, 2)
            margin_pct = round(((promo_price - cost) / promo_price) * 100.0, 2)

            candidate_rows.append(
                {
                    "product_id": row["product_id"],
                    "name": row["name"],
                    "category": row["category"],
                    "warehouse": row["warehouse"],
                    "price": round(price, 2),
                    "cost_price": round(cost, 2),
                    "stock_level": stock,
                    "stock_status": row["stock_status"],
                    "elasticity": elast,
                    "baseline_units": base_units,
                    "discount_pct": d,
                    "promo_price": promo_price,
                    "projected_units": proj_units,
                    "promo_cost": promo_cost,
                    "projected_revenue": proj_revenue,
                    "projected_profit": proj_profit,
                    "gross_margin_pct": margin_pct,
                }
            )

    candidates_df = pd.DataFrame(candidate_rows)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    candidates_df.to_csv(CANDIDATES_PATH, index=False)

    cleaning_report = {
        "products_loaded": len(products),
        "inventory_records": len(inventory),
        "transactions_analyzed": len(txn_merged),
        "campaigns_analyzed": len(cmp_active),
        "candidate_sku_tier_pairs": len(candidates_df),
        "discount_tiers": DISCOUNT_TIERS,
    }
    return candidates_df, category_elasticities, cleaning_report


def solve_promotion_milp(
    candidates_df: pd.DataFrame,
    budget: float = 1200.0,
    max_campaigns: int = 15,
    min_margin_pct: float = 28.0,
    category_filter: str | None = None,
) -> dict:
    """Solve Mixed-Integer Linear Program choosing optimal SKU discount tiers under constraints."""
    t0 = time.perf_counter()

    df = candidates_df.copy()
    if category_filter and category_filter != "All":
        df = df[df["category"] == category_filter].reset_index(drop=True)

    products = df["product_id"].unique().tolist()
    n_products = len(products)
    n_tiers = len(DISCOUNT_TIERS)
    n_vars = len(df)

    # Objective: maximize total projected revenue (equivalent to max incremental revenue)
    # while respecting markdown budget, campaign slots, SKU margin floor, and DC stock guardrails
    c = -df["projected_revenue"].to_numpy(dtype=np.float64)
    integrality = np.ones(n_vars, dtype=np.int64)

    # Enforce margin floor & stock guardrails on discounted tiers (d > 0); d=0 always allowed as fallback
    upper_bounds = np.ones(n_vars, dtype=np.float64)
    for idx, row in df.iterrows():
        if row["discount_pct"] > 0:
            if row["gross_margin_pct"] < min_margin_pct or row["projected_units"] > row["stock_level"]:
                upper_bounds[idx] = 0.0
    bounds = Bounds(lb=np.zeros(n_vars), ub=upper_bounds)

    # Constraints:
    # 1) Exactly one tier per product: sum_d x_{i,d} == 1
    A_one_tier = np.zeros((n_products, n_vars), dtype=np.float64)
    for p_idx in range(n_products):
        start = p_idx * n_tiers
        A_one_tier[p_idx, start : start + n_tiers] = 1.0

    # 2) Promotional markdown budget: sum promo_cost * x <= budget
    A_budget = df["promo_cost"].to_numpy(dtype=np.float64).reshape(1, -1)

    # 3) Max active campaigns: sum (d > 0) * x <= max_campaigns
    A_count = (df["discount_pct"] > 0).to_numpy(dtype=np.float64).reshape(1, -1)

    A = np.vstack([A_one_tier, A_budget, A_count])
    lb = np.concatenate([np.ones(n_products), [-np.inf, -np.inf]])
    ub = np.concatenate([np.ones(n_products), [float(budget), float(max_campaigns)]])

    res = milp(
        c=c,
        integrality=integrality,
        bounds=bounds,
        constraints=LinearConstraint(A, lb, ub),
    )

    solve_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    if not res.success:
        raise RuntimeError(f"MILP solver did not find an optimal solution: {res.message}")

    chosen_mask = res.x > 0.5
    chosen_df = df[chosen_mask].copy()
    promoted_df = chosen_df[chosen_df["discount_pct"] > 0].sort_values(
        by="projected_profit", ascending=False
    )

    no_promo_df = df[df["discount_pct"] == 0]
    base_revenue = float(no_promo_df["projected_revenue"].sum())
    base_profit = float(no_promo_df["projected_profit"].sum())

    opt_revenue = float(chosen_df["projected_revenue"].sum())
    opt_profit = float(chosen_df["projected_profit"].sum())
    budget_used = float(promoted_df["promo_cost"].sum())

    avg_margin = round((opt_profit / opt_revenue) * 100.0, 2) if opt_revenue > 0 else 0.0
    profit_lift = round(opt_profit - base_profit, 2)
    profit_lift_pct = round((profit_lift / base_profit) * 100.0, 2) if base_profit > 0 else 0.0
    revenue_lift = round(opt_revenue - base_revenue, 2)
    revenue_lift_pct = round((revenue_lift / base_revenue) * 100.0, 2) if base_revenue > 0 else 0.0

    selected_campaigns = [
        {
            "product_id": str(r["product_id"]),
            "name": str(r["name"]),
            "category": str(r["category"]),
            "warehouse": str(r["warehouse"]),
            "discount_pct": int(r["discount_pct"]),
            "price": float(r["price"]),
            "promo_price": float(r["promo_price"]),
            "baseline_units": float(r["baseline_units"]),
            "projected_units": float(r["projected_units"]),
            "stock_level": int(r["stock_level"]),
            "promo_cost": float(r["promo_cost"]),
            "projected_revenue": float(r["projected_revenue"]),
            "projected_profit": float(r["projected_profit"]),
            "gross_margin_pct": float(r["gross_margin_pct"]),
        }
        for _, r in promoted_df.iterrows()
    ]

    return {
        "solver": "SciPy HiGHS MILP",
        "status": "Optimal",
        "solve_time_ms": solve_ms,
        "constraints": {
            "budget": float(budget),
            "max_campaigns": int(max_campaigns),
            "min_margin_pct": float(min_margin_pct),
            "category": category_filter or "All",
        },
        "summary": {
            "selected_campaigns_count": len(selected_campaigns),
            "budget_used": round(budget_used, 2),
            "budget_utilization_pct": round((budget_used / budget) * 100.0, 1) if budget > 0 else 0.0,
            "baseline_revenue": round(base_revenue, 2),
            "optimized_revenue": round(opt_revenue, 2),
            "revenue_lift": revenue_lift,
            "revenue_lift_pct": revenue_lift_pct,
            "baseline_profit": round(base_profit, 2),
            "optimized_profit": round(opt_profit, 2),
            "profit_lift": profit_lift,
            "profit_lift_pct": profit_lift_pct,
            "portfolio_margin_pct": avg_margin,
        },
        "selected_campaigns": selected_campaigns,
    }


def train_and_evaluate() -> dict:
    """Build candidates, evaluate MILP vs Greedy & No-Promo, sweep budgets, and save model."""
    candidates_df, category_elasticities, cleaning_report = load_and_preprocess()

    # Reference MILP optimal solution
    milp_result = solve_promotion_milp(
        candidates_df, budget=1200.0, max_campaigns=15, min_margin_pct=28.0
    )

    # Greedy heuristic baseline: pick top-15 highest-revenue SKUs at fixed 20% off without margin/stock guardrails
    tier_20 = candidates_df[candidates_df["discount_pct"] == 20].sort_values(
        by="projected_revenue", ascending=False
    )
    tier_0 = candidates_df[candidates_df["discount_pct"] == 0]
    greedy_ids = set(tier_20.head(15)["product_id"])
    greedy_df = pd.concat(
        [
            tier_20[tier_20["product_id"].isin(greedy_ids)],
            tier_0[~tier_0["product_id"].isin(greedy_ids)],
        ],
        ignore_index=True,
    )
    greedy_promo = greedy_df[greedy_df["discount_pct"] > 0]
    greedy_stockout_violations = int((greedy_promo["projected_units"] > greedy_promo["stock_level"]).sum())
    greedy_margin_violations = int((greedy_promo["gross_margin_pct"] < 28.0).sum())

    comparison = {
        "no_promo_profit": milp_result["summary"]["baseline_profit"],
        "no_promo_revenue": milp_result["summary"]["baseline_revenue"],
        "greedy_20pct_profit": round(float(greedy_df["projected_profit"].sum()), 2),
        "greedy_20pct_revenue": round(float(greedy_df["projected_revenue"].sum()), 2),
        "greedy_budget_spent": round(float(greedy_promo["promo_cost"].sum()), 2),
        "greedy_stockout_violations": greedy_stockout_violations,
        "greedy_margin_violations": greedy_margin_violations,
        "milp_optimal_profit": milp_result["summary"]["optimized_profit"],
        "milp_optimal_revenue": milp_result["summary"]["optimized_revenue"],
        "milp_budget_spent": milp_result["summary"]["budget_used"],
        "milp_stockout_violations": 0,
        "milp_margin_violations": 0,
    }

    # Budget sensitivity curve
    budget_sweep = []
    for b in (400.0, 800.0, 1200.0, 1800.0, 2400.0):
        res = solve_promotion_milp(candidates_df, budget=b, max_campaigns=15, min_margin_pct=28.0)
        budget_sweep.append(
            {
                "budget": b,
                "selected_count": res["summary"]["selected_campaigns_count"],
                "budget_used": res["summary"]["budget_used"],
                "profit_lift": res["summary"]["profit_lift"],
                "revenue_lift": res["summary"]["revenue_lift"],
                "portfolio_margin_pct": res["summary"]["portfolio_margin_pct"],
            }
        )

    artifact = {
        "model_type": "Mixed-Integer Linear Programming (SciPy HiGHS)",
        "version": "1.0.0",
        "discount_tiers": DISCOUNT_TIERS,
        "category_elasticities": category_elasticities,
        "cleaning_report": cleaning_report,
        "candidates_df": candidates_df,
        "default_solution": milp_result,
        "evaluation_comparison": comparison,
        "budget_sensitivity": budget_sweep,
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, MODEL_PATH)

    summary_json = {
        "model_type": artifact["model_type"],
        "category_elasticities": category_elasticities,
        "cleaning_report": cleaning_report,
        "evaluation_comparison": comparison,
        "budget_sensitivity": budget_sweep,
        "default_summary": milp_result["summary"],
        "top_selected_campaigns": milp_result["selected_campaigns"][:5],
        "model_file": str(MODEL_PATH),
    }
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(summary_json, indent=2), encoding="utf-8")
    return summary_json


if __name__ == "__main__":
    output = train_and_evaluate()
    print(json.dumps(output, indent=2))
