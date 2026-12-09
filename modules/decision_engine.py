"""Sustainability decision guardrails and refinement logic for WasteWise Agent."""

from __future__ import annotations

from modules.schemas import WasteAnalysisResult

_HAZARDOUS_EWASTE_KEYWORDS = (
    "battery",
    "lithium",
    "phone",
    "smartphone",
    "laptop",
    "tablet",
    "charger",
    "circuit",
    "tv",
    "monitor",
    "electronic",
    "e-waste",
    "bulb",
    "fluorescent",
)

_BROKEN_SHARP_KEYWORDS = (
    "broken",
    "shattered",
    "cracked",
    "chipped",
    "sharp",
    "splintered",
)

_UNSAFE_EWASTE_RECOVERY_KEYWORDS = (
    "swollen",
    "bulging",
    "leaking",
    "ruptured",
    "punctured",
    "smoking",
    "burned",
    "charred",
    "corroded",
    "mercury",
    "fluorescent",
)

_CONTAMINATED_KEYWORDS = (
    "greasy",
    "grease",
    "oily",
    "oil-stained",
    "moldy",
    "mouldy",
    "contaminated",
    "soaked",
    "chemical",
    "paint",
    "medical",
    "syringe",
)


def _append_unique(items: list[str], addition: str) -> None:
    lowered = addition.lower()
    if not any(lowered in existing.lower() or existing.lower() in lowered for existing in items):
        items.append(addition)


def apply_decision_guardrails(
    result: WasteAnalysisResult,
    *,
    location: str = "",
) -> WasteAnalysisResult:
    """Enforce WasteWise sustainability and safety guardrails on an analysis result."""
    combined_text = " ".join(
        [
            result.item_name,
            " ".join(result.material),
            result.category,
            result.condition,
        ]
    ).lower()

    is_ewaste = result.category == "Electronic waste" or any(
        kw in combined_text for kw in _HAZARDOUS_EWASTE_KEYWORDS
    )
    is_broken = any(kw in combined_text for kw in _BROKEN_SHARP_KEYWORDS)
    is_unsafe_ewaste_recovery = any(kw in combined_text for kw in _UNSAFE_EWASTE_RECOVERY_KEYWORDS)
    is_contaminated = any(kw in combined_text for kw in _CONTAMINATED_KEYWORDS)

    # 1. Electronic waste & batteries guardrails
    if is_ewaste:
        if is_unsafe_ewaste_recovery:
            # Swollen/leaking batteries, mercury bulbs, or charred devices require specialist safe disposal.
            result.recommended_action = "Safe disposal"
            _append_unique(
                result.safety_notes,
                "Keep damaged, swollen, or leaking batteries/electronics isolated in a non-flammable container away from heat and bring directly to a hazardous/e-waste facility.",
            )
        elif result.recommended_action == "Reuse" and is_broken:
            result.recommended_action = "Repair"
        # Preserve "Recycle" when authorized/certified e-waste recycling is recommended,
        # while always prohibiting household recycling or trash disposal.
        _append_unique(
            result.safety_notes,
            "Do not open, crush, or puncture batteries or internal electronic components.",
        )
        _append_unique(
            result.safety_notes,
            "Back up and wipe personal data before handing devices to a repair shop or e-waste collector.",
        )
        _append_unique(
            result.avoid_actions,
            "Never place electronics or batteries in ordinary household recycling or general trash bins.",
        )

    # 2. Broken glass guardrails
    if result.category == "Glass" and is_broken:
        if result.recommended_action == "Reuse":
            result.recommended_action = "Safe disposal"
            result.reasoning = (
                "Broken or cracked glass poses a sharp injury risk and is unsafe for direct reuse. "
                "Safe containment and disposal (or specialist drop-off where broken container glass is accepted) "
                "protects both household members and sanitation workers."
            )
        _append_unique(
            result.safety_notes,
            "Wear thick protective gloves when handling broken glass and avoid bare-hand contact.",
        )
        _append_unique(
            result.safety_notes,
            "Wrap shards securely in thick newspaper or place them inside a rigid, sealed box labeled 'Broken Glass'.",
        )
        _append_unique(
            result.avoid_actions,
            "Do not place loose broken glass into curbside recycling bags or bins unless your local facility explicitly allows it.",
        )

    # 3. Contaminated paper/cardboard guardrails
    if result.category in ("Paper", "Cardboard") and is_contaminated:
        if result.recommended_action in ("Reuse", "Recycle"):
            result.recommended_action = "Safe disposal"
            result.reasoning = (
                "Paper or cardboard heavily stained with food grease, oil, or chemicals usually cannot be processed "
                "in standard paper recycling because contaminants spoil recycled pulp batches. Separate any clean, "
                "unsoiled sections for recycling and compost or safely dispose of the contaminated portion."
            )
        _append_unique(
            result.avoid_actions,
            "Avoid mixing oil-soaked or food-contaminated cardboard with clean paper recycling.",
        )

    # 4. General material-specific defaults for preparation and what to avoid
    if not result.preparation_steps:
        if result.category in ("Plastic", "Glass", "Metal"):
            result.preparation_steps = [
                "Empty remaining contents completely.",
                "Rinse lightly to remove food or beverage residue before storing for reuse or recycling.",
                "Separate caps, pumps, or mixed-material attachments if required by local rules.",
            ]
        elif result.category in ("Paper", "Cardboard"):
            result.preparation_steps = [
                "Keep clean and dry.",
                "Flatten boxes to save collection space and remove excess tape or plastic liners.",
            ]
        elif result.category == "Textile":
            result.preparation_steps = [
                "Ensure the fabric is clean and dry before donating, repurposing, or dropping off.",
            ]
        elif result.category == "Organic waste":
            result.preparation_steps = [
                "Separate non-organic packaging (stickers, plastic wraps, foil) before composting or organic collection.",
            ]
        else:
            result.preparation_steps = [
                "Separate distinct materials if they can be detached safely.",
                "Check for hazard symbols or manufacturer take-back instructions.",
            ]

    if not result.avoid_actions:
        result.avoid_actions = [
            "Avoid mixing uncertain or contaminated items into clean recycling streams ('wish-cycling').",
            "Do not burn waste materials openly.",
        ]

    # 5. Location-aware guidance without inventing local programs or facilities
    clean_loc = location.strip()
    if clean_loc:
        if clean_loc.lower() not in result.local_guidance.lower():
            result.local_guidance = (
                f"Location noted: {clean_loc}. WasteWise cannot verify real-time municipal collection rules "
                f"or specific drop-off centers in {clean_loc}; please confirm accepted materials and collection "
                f"points with your local municipal waste authority or an authorized recycling provider."
            )
    else:
        if "municipal" not in result.local_guidance.lower() and "local" not in result.local_guidance.lower():
            result.local_guidance = (
                "Recycling and hazardous-waste acceptance vary by city and provider. "
                "Check with your local municipal waste authority before placing the item in a recycling stream."
            )

    return result
