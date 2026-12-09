
"""About page component for WasteWise Agent."""

from __future__ import annotations

import streamlit as st


def render_about() -> None:
    """Present the WasteWise mission, solution and workflow."""

    st.markdown("### About WasteWise Agent")

    st.markdown(
        """
        **Identify waste. Discover better choices. Reduce environmental impact.**

        WasteWise is an AI-powered sustainability assistant built for
        **Green Shift Hacks 2026**. It helps people understand what to do
        with everyday waste through practical, safety-conscious guidance.
        """
    )

    # Problem and solution
    col1, col2 = st.columns(2)

    with col1:
        st.markdown(
            """
            <div class="ww-card" style="height:100%;">
                <div class="ww-eyebrow" style="color:#b45309;">
                    THE PROBLEM
                </div>
                <h4>Waste disposal is confusing</h4>
                <p>
                    People often throw away reusable or repairable items,
                    or place unsuitable materials in recycling bins,
                    because they lack clear guidance.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            """
            <div class="ww-card" style="height:100%;">
                <div class="ww-eyebrow" style="color:#15803d;">
                    THE SOLUTION
                </div>
                <h4>Guidance that leads to action</h4>
                <p>
                    WasteWise identifies items, recommends a suitable
                    next step, provides practical instructions, and
                    tracks actions users actually complete.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Four sustainability paths
    st.markdown("#### Choose a Better Path")

    action_cards = [
        (
            "♻️ Reuse",
            "Keep usable items in service instead of replacing them.",
            "#15803d",
        ),
        (
            "🛠️ Repair",
            "Fix items when practical to extend their useful life.",
            "#0369a1",
        ),
        (
            "🔄 Recycle",
            "Recover suitable materials through accepted recycling streams.",
            "#0f766e",
        ),
        (
            "🛡️ Safe disposal",
            "Handle hazardous, sharp, or unsuitable waste responsibly.",
            "#b45309",
        ),
    ]

    columns = st.columns(4)

    for column, (title, description, color) in zip(columns, action_cards):
        with column:
            st.markdown(
                f"""
                <div class="ww-mini-stat"
                     style="border-top:4px solid {color};height:100%;">
                    <h4 style="color:{color};margin:0 0 8px;">
                        {title}
                    </h4>
                    <p style="font-size:0.9rem;margin:0;">
                        {description}
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Workflow
    st.markdown("#### How It Works")

    workflow = [
        ("01", "Add an item", "Upload a photo or describe your waste."),
        ("02", "Identify", "AI examines the item, materials and condition."),
        ("03", "Get guidance", "Receive a recommended action and safety steps."),
        ("04", "Track impact", "Confirm your completed action and record its weight."),
    ]

    columns = st.columns(4)

    for column, (number, title, description) in zip(columns, workflow):
        with column:
            st.markdown(
                f"""
                <div class="ww-flow-step" style="height:100%;">
                    <div class="ww-eyebrow" style="color:#15803d;">
                        STEP {number}
                    </div>
                    <strong>{title}</strong>
                    <p class="ww-muted" style="margin:6px 0 0;">
                        {description}
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Limitations and methodology
    with st.expander("Limitations and environmental impact"):

        st.markdown(
            """
            **Responsible AI guidance**

            - A photo cannot always reveal hidden materials, internal
              damage, battery swelling, or contamination.
            - Recycling rules and collection facilities vary by location.
              Users should verify local acceptance.
            - Safety guidance does not replace professional handling
              of hazardous waste.

            **Transparent impact tracking**

            - Only user-confirmed actions are recorded.
            - Estimated waste diverted equals confirmed reused weight
              plus confirmed recycled weight.
            - Repairs and safe disposal are tracked separately.
            - WasteWise does not claim unverified CO₂, tree, or
              water savings.
            """
        )
