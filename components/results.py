
"""Analysis result display and user action confirmation component."""

from __future__ import annotations

from datetime import date
import html

import streamlit as st

from modules.database import save_confirmed_action
from modules.schemas import ACTION_TO_CONFIRMED, CONFIRMED_ACTIONS, WasteAnalysisResult

ACTION_STYLES = {
    "Reuse": ("#15803d", "#dcfce7", "♻️"),
    "Repair": ("#0369a1", "#e0f2fe", "🛠️"),
    "Recycle": ("#0f766e", "#ccfbf1", "🔄"),
    "Safe disposal": ("#b45309", "#fef3c7", "🛡️"),
}

CONFIDENCE_STYLES = {
    "High": ("#15803d", "#dcfce7"),
    "Medium": ("#a16207", "#fef9c3"),
    "Low": ("#b91c1c", "#fee2e2"),
}


def render_analysis_result(
    result: WasteAnalysisResult,
    *,
    analysis_id: str,
    location: str = "",
) -> None:
    """Display analysis, recommended action, safety guidance and confirmation."""

    # Analysis source
    if result.analysis_mode == "demo_fallback":
        st.info("Demo / Offline Mode · Results generated using built-in rules.")
    else:
        st.caption(f"Analysis source: {result.provider_label}")

    if result.uncertain_identification and result.needs_clarification_message:
        st.warning(result.needs_clarification_message)

    # Identification
    confidence_fg, confidence_bg = CONFIDENCE_STYLES.get(
        result.identification_confidence,
        ("#334155", "#f1f5f9"),
    )

    item_name = html.escape(result.item_name)
    category = html.escape(result.category)
    materials = html.escape(", ".join(result.material))
    condition = html.escape(result.condition)
    confidence = html.escape(result.identification_confidence)

    st.markdown(
        f"""
        <div class="ww-card">
            <div class="ww-eyebrow">ITEM IDENTIFIED</div>
            <div style="display:flex;justify-content:space-between;
                        align-items:center;gap:10px;flex-wrap:wrap;">
                <h3 style="margin:4px 0;">{item_name}</h3>
                <span style="background:{confidence_bg};color:{confidence_fg};
                    padding:5px 11px;border-radius:20px;font-size:0.8rem;
                    font-weight:600;">{confidence} confidence</span>
            </div>
            <div class="ww-grid-3" style="margin-top:14px;">
                <div><div class="ww-muted">Category</div><strong>{category}</strong></div>
                <div><div class="ww-muted">Material</div><strong>{materials}</strong></div>
                <div><div class="ww-muted">Condition</div><strong>{condition}</strong></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Recommended action
    action_fg, action_bg, action_icon = ACTION_STYLES.get(
        result.recommended_action,
        ("#15803d", "#dcfce7", "🌿"),
    )

    st.markdown(
        f"""
        <div class="ww-action-banner"
             style="background:{action_bg};border-left:6px solid {action_fg};">
            <div class="ww-eyebrow" style="color:{action_fg};">
                RECOMMENDED NEXT ACTION
            </div>
            <h2 style="color:{action_fg};margin:5px 0;">
                {action_icon} {html.escape(result.recommended_action)}
            </h2>
            <p style="margin:0;color:#1e293b;line-height:1.5;">
                {html.escape(result.reasoning)}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Practical instructions
    st.markdown("#### What to do next")

    primary_steps = result.instructions[:5]
    extra_steps = result.instructions[5:]

    if primary_steps:
        for index, step in enumerate(primary_steps, start=1):
            st.markdown(f"**{index}.** {step}")
    else:
        st.caption("Follow the recommended action and check local guidance.")

    # Essential safety
    extra_safety = []

    if result.safety_notes:
        visible_safety = result.safety_notes[:3]
        extra_safety = result.safety_notes[3:]

        safety_html = "".join(
            f"<li style='margin-bottom:5px;'>{html.escape(note)}</li>"
            for note in visible_safety
        )

        st.markdown(
            f"""
            <div class="ww-safety-box">
                <strong>⚠️ Safety first</strong>
                <ul style="margin:8px 0 0;padding-left:20px;">
                    {safety_html}
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Additional information
    with st.expander("More guidance and details"):
        if extra_steps:
            st.markdown("**Additional instructions**")
            for step in extra_steps:
                st.markdown(f"- {step}")

        if result.preparation_steps:
            st.markdown("**Preparation**")
            for step in result.preparation_steps:
                st.markdown(f"- {step}")

        if result.alternatives:
            st.markdown("**Alternative options**")
            for alternative in result.alternatives:
                st.markdown(f"- {alternative}")

        if result.avoid_actions:
            st.markdown("**What to avoid**")
            for action in result.avoid_actions:
                st.markdown(f"- {action}")

        st.markdown("**Local guidance**")
        st.write(result.local_guidance)

        st.markdown("**Environmental benefit**")
        st.write(result.environmental_benefit)

        if extra_safety:
            st.markdown("**Additional safety precautions**")
            for note in extra_safety:
                st.markdown(f"- {note}")

        st.markdown("**Sustainability assessment**")
        st.markdown(f"- Reuse: {result.reusable_assessment}")
        st.markdown(f"- Repair: {result.repair_assessment}")
        st.markdown(f"- Recycle: {result.recyclable_assessment}")

    # Action confirmation
    st.divider()
    st.markdown("#### Did you complete an action?")
    st.caption(
        "Only actions you confirm here are included in your environmental impact."
    )

    confirmed_key = f"confirmed_{analysis_id}"

    if st.session_state.get(confirmed_key):
        st.success("Your completed action has been saved to My Impact.")
        return

    default_action = ACTION_TO_CONFIRMED.get(
        result.recommended_action,
        "Recycled",
    )
    default_index = CONFIRMED_ACTIONS.index(default_action)

    with st.container(border=True):
        with st.form(key=f"confirm_form_{analysis_id}"):

            col1, col2 = st.columns([2, 1])

            with col1:
                confirmed_action = st.selectbox(
                    "What did you actually do?",
                    options=list(CONFIRMED_ACTIONS),
                    index=default_index,
                )

            with col2:
                weight_kg = st.number_input(
                    "Item weight (kg)",
                    min_value=0.001,
                    max_value=5000.0,
                    value=0.100,
                    step=0.050,
                    format="%.3f",
                )

            action_date = st.date_input(
                "Completion date",
                value=date.today(),
            )

            notes = st.text_input(
                "Notes (optional)",
                placeholder="e.g. Taken to an authorized collection point",
            )

            confirm_btn = st.form_submit_button(
                "Confirm & Save Action",
                type="primary",
                width="stretch",
            )

    if confirm_btn:
        try:
            _, created_new = save_confirmed_action(
                item_name=result.item_name,
                material=", ".join(result.material),
                category=result.category,
                recommended_action=result.recommended_action,
                confirmed_action=confirmed_action,
                weight_kg=float(weight_kg),
                action_date=action_date,
                notes=notes,
                location=location,
                analysis_mode=result.analysis_mode,
                analysis_id=analysis_id,
            )

            st.session_state[confirmed_key] = True

            if created_new:
                st.success(
                    f"Saved: {result.item_name} · "
                    f"{confirmed_action} · {weight_kg:.3f} kg"
                )
            else:
                st.info("This activity was already recorded.")

        except Exception as exc:
            st.error(f"Could not save your action: {exc}")
