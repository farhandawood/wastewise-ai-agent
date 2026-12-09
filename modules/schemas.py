"""Shared schemas, constants, and validation helpers for WasteWise Agent."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any

WASTE_CATEGORIES = (
    "Plastic",
    "Paper",
    "Cardboard",
    "Glass",
    "Metal",
    "Electronic waste",
    "Textile",
    "Organic waste",
    "Wood",
    "Mixed materials",
    "Other",
)

RECOMMENDED_ACTIONS = (
    "Reuse",
    "Repair",
    "Recycle",
    "Safe disposal",
)

CONFIRMED_ACTIONS = (
    "Reused",
    "Repaired",
    "Recycled",
    "Safely disposed",
)

CONFIDENCE_LEVELS = ("High", "Medium", "Low")

ACTION_TO_CONFIRMED = {
    "Reuse": "Reused",
    "Repair": "Repaired",
    "Recycle": "Recycled",
    "Safe disposal": "Safely disposed",
}


def _clean_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    text = str(value).strip()
    return text if text else default


def _clean_str_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [p.strip() for p in value.split(",") if p.strip()]
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    return []


def normalize_category(value: Any) -> str:
    raw = _clean_str(value, "Other")
    for cat in WASTE_CATEGORIES:
        if raw.lower() == cat.lower():
            return cat
    lowered = raw.lower()
    if "e-waste" in lowered or "electronic" in lowered:
        return "Electronic waste"
    if "organic" in lowered or "food" in lowered or "compost" in lowered:
        return "Organic waste"
    if "mixed" in lowered:
        return "Mixed materials"
    if "cardboard" in lowered:
        return "Cardboard"
    if "paper" in lowered:
        return "Paper"
    if "plastic" in lowered:
        return "Plastic"
    if "glass" in lowered:
        return "Glass"
    if "metal" in lowered or "aluminum" in lowered or "steel" in lowered:
        return "Metal"
    if "textile" in lowered or "fabric" in lowered or "cloth" in lowered:
        return "Textile"
    if "wood" in lowered or "timber" in lowered:
        return "Wood"
    return "Other"


def normalize_action(value: Any) -> str:
    raw = _clean_str(value, "Safe disposal").lower()
    if "reuse" in raw:
        return "Reuse"
    if "repair" in raw or "fix" in raw:
        return "Repair"
    if "recycl" in raw or "compost" in raw:
        return "Recycle"
    if "dispos" in raw or "hazard" in raw or "landfill" in raw:
        return "Safe disposal"
    return "Safe disposal"


def normalize_confidence(value: Any) -> str:
    raw = _clean_str(value, "Medium").lower()
    if raw == "high":
        return "High"
    if raw == "low":
        return "Low"
    return "Medium"


@dataclass
class WasteAnalysisResult:
    """Validated structured output from the WasteWise AI & decision engine."""

    item_name: str
    material: list[str]
    category: str
    condition: str
    identification_confidence: str
    recommended_action: str
    reasoning: str
    instructions: list[str]
    preparation_steps: list[str] = field(default_factory=list)
    alternatives: list[str] = field(default_factory=list)
    safety_notes: list[str] = field(default_factory=list)
    avoid_actions: list[str] = field(default_factory=list)
    environmental_benefit: str = ""
    local_guidance: str = ""
    reusable_assessment: str = ""
    repair_assessment: str = ""
    recyclable_assessment: str = ""
    uncertain_identification: bool = False
    needs_clarification_message: str = ""
    analysis_mode: str = "live_ai"  # "live_ai" or "demo_fallback"
    provider_label: str = ""
    weight_estimate_available: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_raw_dict(
        cls,
        data: dict[str, Any],
        *,
        analysis_mode: str = "live_ai",
        provider_label: str = "",
    ) -> "WasteAnalysisResult":
        """Validate and normalize a raw dictionary returned by an LLM or fallback."""
        if not isinstance(data, dict):
            raise ValueError("Analysis payload must be a JSON object.")

        item_name = _clean_str(data.get("item_name"), "Unidentified item")
        material = _clean_str_list(data.get("material")) or ["Unknown material"]
        category = normalize_category(data.get("category"))
        condition = _clean_str(
            data.get("condition"),
            "Condition could not be determined with certainty.",
        )
        confidence = normalize_confidence(data.get("identification_confidence"))
        recommended_action = normalize_action(data.get("recommended_action"))
        reasoning = _clean_str(
            data.get("reasoning"),
            "Recommendation follows the sustainability hierarchy (Reuse, Repair, Recycle, Safe disposal) based on observable details.",
        )
        instructions = _clean_str_list(data.get("instructions"))
        if not instructions:
            instructions = [
                "Inspect the item carefully for contamination, damage, or hazard labels.",
                "Follow local municipal waste and recycling rules before disposing.",
            ]

        preparation_steps = _clean_str_list(data.get("preparation_steps"))
        alternatives = _clean_str_list(data.get("alternatives"))
        safety_notes = _clean_str_list(data.get("safety_notes"))
        avoid_actions = _clean_str_list(data.get("avoid_actions"))
        environmental_benefit = _clean_str(
            data.get("environmental_benefit"),
            "Choosing the most suitable recovery or disposal path helps reduce unnecessary landfill waste.",
        )
        local_guidance = _clean_str(
            data.get("local_guidance"),
            "Acceptance rules vary by municipality. Verify with your local waste authority or authorized collection facility.",
        )
        reusable_assessment = _clean_str(
            data.get("reusable_assessment"),
            "Depends on cleanliness, structural integrity, and safe intended use.",
        )
        repair_assessment = _clean_str(
            data.get("repair_assessment"),
            "Depends on damage extent and repair feasibility.",
        )
        recyclable_assessment = _clean_str(
            data.get("recyclable_assessment"),
            "Check local collection rules for material acceptance.",
        )

        uncertain_flag = bool(data.get("uncertain_identification", False))
        if confidence == "Low" or "unidentified" in item_name.lower() or "unclear" in item_name.lower():
            uncertain_flag = True

        needs_clarification_message = _clean_str(data.get("needs_clarification_message"))
        if uncertain_flag and not needs_clarification_message:
            needs_clarification_message = (
                "The item or its material could not be identified with high certainty. "
                "Please upload a clearer photo in good lighting or enter a more specific description."
            )

        return cls(
            item_name=item_name,
            material=material,
            category=category,
            condition=condition,
            identification_confidence=confidence,
            recommended_action=recommended_action,
            reasoning=reasoning,
            instructions=instructions,
            preparation_steps=preparation_steps,
            alternatives=alternatives,
            safety_notes=safety_notes,
            avoid_actions=avoid_actions,
            environmental_benefit=environmental_benefit,
            local_guidance=local_guidance,
            reusable_assessment=reusable_assessment,
            repair_assessment=repair_assessment,
            recyclable_assessment=recyclable_assessment,
            uncertain_identification=uncertain_flag,
            needs_clarification_message=needs_clarification_message,
            analysis_mode=analysis_mode,
            provider_label=provider_label,
            weight_estimate_available=bool(data.get("weight_estimate_available", False)),
        )
