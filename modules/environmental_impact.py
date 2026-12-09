"""Transparent environmental impact calculations for WasteWise Agent."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ImpactSummary:
    """Aggregated user-confirmed activity and transparent estimated diversion metrics."""

    total_analyzed: int
    total_confirmed_actions: int
    reused_count: int
    repaired_count: int
    recycled_count: int
    safely_disposed_count: int
    reused_weight_kg: float
    repaired_weight_kg: float
    recycled_weight_kg: float
    safely_disposed_weight_kg: float
    total_confirmed_weight_kg: float
    estimated_diverted_weight_kg: float
    by_action_rows: list[dict[str, Any]]
    by_category_rows: list[dict[str, Any]]


def calculate_impact_summary(
    confirmed_actions: list[dict[str, Any]],
    total_analyzed: int,
) -> ImpactSummary:
    """Compute transparent impact metrics strictly from user-confirmed records."""
    counts = {
        "Reused": 0,
        "Repaired": 0,
        "Recycled": 0,
        "Safely disposed": 0,
    }
    weights = {
        "Reused": 0.0,
        "Repaired": 0.0,
        "Recycled": 0.0,
        "Safely disposed": 0.0,
    }
    category_weights: dict[str, float] = {}
    category_counts: dict[str, int] = {}

    for row in confirmed_actions:
        action = str(row.get("confirmed_action", ""))
        weight = float(row.get("weight_kg") or 0.0)
        category = str(row.get("category") or "Other")

        if action in counts:
            counts[action] += 1
            weights[action] += weight

        category_counts[category] = category_counts.get(category, 0) + 1
        category_weights[category] = category_weights.get(category, 0.0) + weight

    total_weight = sum(weights.values())
    estimated_diverted = weights["Reused"] + weights["Recycled"]

    by_action_rows = [
        {"Action": "Reused", "Count": counts["Reused"], "Weight (kg)": round(weights["Reused"], 3)},
        {"Action": "Repaired", "Count": counts["Repaired"], "Weight (kg)": round(weights["Repaired"], 3)},
        {"Action": "Recycled", "Count": counts["Recycled"], "Weight (kg)": round(weights["Recycled"], 3)},
        {
            "Action": "Safely disposed",
            "Count": counts["Safely disposed"],
            "Weight (kg)": round(weights["Safely disposed"], 3),
        },
    ]

    by_category_rows = [
        {
            "Category": cat,
            "Count": category_counts[cat],
            "Weight (kg)": round(category_weights[cat], 3),
        }
        for cat in sorted(category_weights.keys(), key=lambda k: category_weights[k], reverse=True)
    ]

    return ImpactSummary(
        total_analyzed=total_analyzed,
        total_confirmed_actions=len(confirmed_actions),
        reused_count=counts["Reused"],
        repaired_count=counts["Repaired"],
        recycled_count=counts["Recycled"],
        safely_disposed_count=counts["Safely disposed"],
        reused_weight_kg=round(weights["Reused"], 3),
        repaired_weight_kg=round(weights["Repaired"], 3),
        recycled_weight_kg=round(weights["Recycled"], 3),
        safely_disposed_weight_kg=round(weights["Safely disposed"], 3),
        total_confirmed_weight_kg=round(total_weight, 3),
        estimated_diverted_weight_kg=round(estimated_diverted, 3),
        by_action_rows=by_action_rows,
        by_category_rows=by_category_rows,
    )
