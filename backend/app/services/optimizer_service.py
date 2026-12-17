"""Service loading the saved LP/MILP optimization model and running live HiGHS solves."""

from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import joblib

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODEL_PATH = PROJECT_ROOT / "ai-engine" / "models" / "promo_optimizer_lp.joblib"
sys.path.insert(0, str(PROJECT_ROOT / "ai-engine"))

from pipelines.train_promotion_optimizer import solve_promotion_milp  # noqa: E402


@lru_cache(maxsize=1)
def _load_artifact() -> dict:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Trained LP optimizer artifact not found at {MODEL_PATH}. Run train_promotion_optimizer.py first."
        )
    return joblib.load(MODEL_PATH)


def get_optimizer_summary() -> dict:
    """Return calibrated elasticities, MILP vs Greedy evaluation, budget sweep, and default solution."""
    artifact = _load_artifact()
    categories = sorted(artifact["category_elasticities"].keys())
    return {
        "model_type": artifact["model_type"],
        "discount_tiers": artifact["discount_tiers"],
        "categories": ["All", *categories],
        "category_elasticities": artifact["category_elasticities"],
        "cleaning_report": artifact["cleaning_report"],
        "evaluation_comparison": artifact["evaluation_comparison"],
        "budget_sensitivity": artifact["budget_sensitivity"],
        "default_solution": artifact["default_solution"],
    }


def run_optimization(
    budget: float = 1200.0,
    max_campaigns: int = 15,
    min_margin_pct: float = 28.0,
    category: str = "All",
) -> dict:
    """Execute live SciPy HiGHS MILP solver under the requested constraints."""
    artifact = _load_artifact()
    candidates_df = artifact["candidates_df"]
    valid_categories = {"All", *artifact["category_elasticities"].keys()}
    if category not in valid_categories:
        raise ValueError(f"Unsupported category '{category}'.")

    return solve_promotion_milp(
        candidates_df=candidates_df,
        budget=budget,
        max_campaigns=max_campaigns,
        min_margin_pct=min_margin_pct,
        category_filter=category,
    )
