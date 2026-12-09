
"""My Impact environmental dashboard component."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from modules.database import (
    delete_confirmed_action,
    get_confirmed_actions,
    get_total_analyzed_count,
)
from modules.environmental_impact import calculate_impact_summary

ACTION_COLORS = {
    "Reused": "#15803d",
    "Repaired": "#0369a1",
    "Recycled": "#0f766e",
    "Safely disposed": "#b45309",
}

CATEGORY_COLORS = [
    "#15803d", "#0f766e", "#0369a1", "#65a30d",
    "#d97706", "#475569", "#16a34a", "#0d9488",
]


def _format_item_count(count: int) -> str:
    return f"{count} item" if count == 1 else f"{count} items"


def render_dashboard() -> None:
    """Render confirmed environmental impact and activity history."""

    st.markdown("### My Environmental Impact")
    st.caption(
        "Your progress, based only on actions you have confirmed."
    )

    try:
        actions = get_confirmed_actions()
        total_analyzed = get_total_analyzed_count()
    except Exception as exc:
        st.error(f"Could not load activity records: {exc}")
        return

    summary = calculate_impact_summary(actions, total_analyzed)

    # Primary metrics
    st.markdown("#### Your Progress")

    m1, m2, m3, m4 = st.columns(4)

    m1.metric("Items Analyzed", summary.total_analyzed)
    m2.metric("Actions Completed", summary.total_confirmed_actions)
    m3.metric(
        "Confirmed Weight",
        f"{summary.total_confirmed_weight_kg:.3f} kg",
    )
    m4.metric(
        "Estimated Waste Diverted",
        f"{summary.estimated_diverted_weight_kg:.3f} kg",
        help="Estimated as confirmed reused weight plus confirmed recycled weight.",
    )

    # Action summary cards
    st.markdown("#### Your Sustainable Actions")

    cards = [
        (
            "♻️ Reused",
            summary.reused_count,
            summary.reused_weight_kg,
            "#15803d",
            "Items kept in use",
        ),
        (
            "🛠️ Repaired",
            summary.repaired_count,
            summary.repaired_weight_kg,
            "#0369a1",
            "Product life extended",
        ),
        (
            "🔄 Recycled",
            summary.recycled_count,
            summary.recycled_weight_kg,
            "#0f766e",
            "Materials recovered",
        ),
        (
            "🛡️ Safely disposed",
            summary.safely_disposed_count,
            summary.safely_disposed_weight_kg,
            "#b45309",
            "Items handled safely",
        ),
    ]

    columns = st.columns(4)

    for column, (title, count, weight, color, description) in zip(
        columns, cards
    ):
        with column:
            st.markdown(
                f"""
                <div class="ww-mini-stat"
                     style="border-top:4px solid {color};">
                    <div style="font-weight:700;color:{color};">
                        {title}
                    </div>
                    <div style="font-size:1.45rem;font-weight:750;
                                margin:8px 0 3px;">
                        {_format_item_count(count)}
                    </div>
                    <div style="font-size:0.9rem;font-weight:600;">
                        {weight:.3f} kg
                    </div>
                    <div class="ww-muted" style="margin-top:4px;">
                        {description}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    if summary.total_confirmed_actions == 0:
        st.markdown(
            """
            <div class="ww-card" style="margin-top:18px;">
                <h4 style="margin-top:0;">🌱 Your journey starts here</h4>
                <p style="margin-bottom:0;">
                    Analyze a waste item, follow its recommendation, and
                    confirm your completed action to start tracking impact.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        _render_methodology_box()
        return

    # Charts
    st.markdown("#### Impact Breakdown")

    chart_left, chart_right = st.columns(2)

    with chart_left:
        action_rows = [
            row
            for row in summary.by_action_rows
            if row["Weight (kg)"] > 0
        ]

        if action_rows:
            action_fig = px.bar(
                action_rows,
                x="Action",
                y="Weight (kg)",
                color="Action",
                color_discrete_map=ACTION_COLORS,
                text="Weight (kg)",
                title="Confirmed Weight by Action",
            )

            action_fig.update_traces(
                texttemplate="%{y:.3f} kg",
                textposition="outside",
                cliponaxis=False,
                hovertemplate=(
                    "<b>%{x}</b><br>Weight: %{y:.3f} kg<extra></extra>"
                ),
            )

            max_weight = max(row["Weight (kg)"] for row in action_rows)

            action_fig.update_layout(
                height=330,
                showlegend=False,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                margin=dict(t=55, b=35, l=15, r=15),
                yaxis=dict(
                    title="Weight (kg)",
                    range=[0, max(max_weight * 1.3, 0.1)],
                    gridcolor="#e2e8f0",
                ),
                xaxis_title="",
            )

            st.plotly_chart(action_fig, width="stretch")

    with chart_right:
        category_rows = [
            row
            for row in summary.by_category_rows
            if row["Weight (kg)"] > 0
        ]

        if category_rows:
            category_fig = px.pie(
                category_rows,
                names="Category",
                values="Weight (kg)",
                title="Confirmed Weight by Category",
                hole=0.52,
                color_discrete_sequence=CATEGORY_COLORS,
            )

            category_fig.update_traces(
                textinfo="percent",
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Weight: %{value:.3f} kg (%{percent})<extra></extra>"
                ),
            )

            category_fig.update_layout(
                height=330,
                paper_bgcolor="rgba(0,0,0,0)",
                margin=dict(t=55, b=45, l=15, r=15),
                legend=dict(
                    orientation="h",
                    yanchor="top",
                    y=-0.08,
                    xanchor="center",
                    x=0.5,
                    font=dict(size=11),
                ),
            )

            st.plotly_chart(category_fig, width="stretch")

    # Activity history
    st.markdown("#### Confirmed Activity History")

    display_rows = [
        {
            "Date": row["action_date"],
            "Item": row["item_name"],
            "Action": row["confirmed_action"],
            "Category": row["category"],
            "Weight (kg)": round(float(row["weight_kg"]), 3),
            "Source": (
                "Demo"
                if row["analysis_mode"] == "demo_fallback"
                else "Live AI"
            ),
        }
        for row in actions
    ]

    st.dataframe(
        display_rows,
        width="stretch",
        hide_index=True,
    )

    with st.expander("Manage recorded entries"):
        entry_options = {
            (
                f"#{row['id']} — {row['action_date']} | "
                f"{row['item_name']} ({row['confirmed_action']})"
            ): row["id"]
            for row in actions
        }

        selected_label = st.selectbox(
            "Select an entry to remove",
            options=list(entry_options.keys()),
        )

        if st.button("Delete Selected Entry", type="secondary"):
            if delete_confirmed_action(entry_options[selected_label]):
                st.success("Entry removed.")
                st.rerun()

    _render_methodology_box()


def _render_methodology_box() -> None:
    """Explain impact calculations transparently."""

    with st.expander("How environmental impact is calculated"):
        st.markdown(
            """
            - **Confirmed activity:** Only actions explicitly confirmed by
              the user are counted.
            - **Estimated waste diverted:** Confirmed reused weight plus
              confirmed recycled weight.
            - **Repair:** Tracked separately because it extends product life.
            - **Safe disposal:** Tracked separately to show responsible
              handling of hazardous or unsuitable waste.
            - **No fabricated claims:** No unverified CO₂, tree, or
              water-saving figures are presented.
            """
        )
