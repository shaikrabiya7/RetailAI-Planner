"""Deterministic rule-based inventory risk and replenishment engine."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class RuleThresholds:
    lead_time_days: float = 7.0
    safety_buffer_days: float = 10.0
    overstock_days: float = 45.0
    target_cover_days: float = 21.0
    low_cover_ratio: float = 1.25
    overstock_ratio: float = 2.20


class InventoryRuleEngine:
    """Rule-based classifier and replenishment recommender for retail SKU inventory."""

    def __init__(self, thresholds: RuleThresholds | None = None) -> None:
        self.thresholds = thresholds or RuleThresholds()

    def evaluate_sku(
        self,
        stock_level: float,
        reorder_point: float,
        avg_daily_demand: float,
        promo_discount_pct: float = 0.0,
        unit_cost: float = 5.0,
    ) -> dict:
        t = self.thresholds
        safe_daily = max(0.05, float(avg_daily_demand))
        safe_reorder = max(1.0, float(reorder_point))
        promo_surge = 1.0 + 1.5 * (max(0.0, float(promo_discount_pct)) / 100.0)
        effective_daily = round(safe_daily * promo_surge, 3)

        days_of_cover = round(float(stock_level) / effective_daily, 1)
        stock_ratio = round(float(stock_level) / safe_reorder, 2)
        target_units = t.target_cover_days * effective_daily
        reorder_qty = max(0, int(math.ceil(target_units - float(stock_level))))
        restock_cost = round(reorder_qty * float(unit_cost), 2)

        triggered_rules: list[str] = []

        if days_of_cover < t.lead_time_days or stock_level < safe_reorder:
            if days_of_cover < t.lead_time_days:
                triggered_rules.append(
                    f"Rule 1a: days_of_cover ({days_of_cover}d) < lead_time ({t.lead_time_days}d)"
                )
            if stock_level < safe_reorder:
                triggered_rules.append(
                    f"Rule 1b: stock_level ({int(stock_level)}) < reorder_point ({int(safe_reorder)})"
                )
            risk_status = "At Risk"
            dc_status_equiv = "At Risk"
            recommended_action = "Urgent Replenishment"
            priority = "Critical"
            promo_eligible = days_of_cover >= 5.0
        elif days_of_cover < t.safety_buffer_days or stock_ratio < t.low_cover_ratio:
            if days_of_cover < t.safety_buffer_days:
                triggered_rules.append(
                    f"Rule 2a: days_of_cover ({days_of_cover}d) < safety_buffer ({t.safety_buffer_days}d)"
                )
            if stock_ratio < t.low_cover_ratio:
                triggered_rules.append(
                    f"Rule 2b: stock_to_reorder_ratio ({stock_ratio}) < {t.low_cover_ratio}"
                )
            risk_status = "Low Cover"
            dc_status_equiv = "Low Cover"
            recommended_action = "Schedule Reorder"
            priority = "High"
            promo_eligible = True
        elif days_of_cover > t.overstock_days and stock_ratio >= t.overstock_ratio:
            triggered_rules.append(
                f"Rule 3: days_of_cover ({days_of_cover}d) > {t.overstock_days}d AND stock_ratio ({stock_ratio}) >= {t.overstock_ratio}"
            )
            risk_status = "Overstock"
            dc_status_equiv = "Ready"
            recommended_action = "Run Clearance / Bundle Promo"
            priority = "Medium"
            promo_eligible = True
        else:
            triggered_rules.append(
                f"Rule 4: stock_level ({int(stock_level)}) >= reorder_point ({int(safe_reorder)}) and healthy cover ({days_of_cover}d)"
            )
            risk_status = "Optimal"
            dc_status_equiv = "Ready"
            recommended_action = "Promo Ready"
            priority = "Normal"
            promo_eligible = True

        return {
            "risk_status": risk_status,
            "dc_status_equiv": dc_status_equiv,
            "recommended_action": recommended_action,
            "priority": priority,
            "days_of_cover": days_of_cover,
            "stock_to_reorder_ratio": stock_ratio,
            "effective_daily_demand": effective_daily,
            "recommended_reorder_qty": reorder_qty,
            "estimated_restock_cost": restock_cost,
            "promo_eligible": promo_eligible,
            "triggered_rules": triggered_rules,
        }
