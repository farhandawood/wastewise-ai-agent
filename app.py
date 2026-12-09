"""Main Streamlit application entrypoint for WasteWise Agent."""

from __future__ import annotations

import base64
from pathlib import Path
import uuid

import streamlit as st

from components.about import render_about
from components.dashboard import render_dashboard
from components.results import render_analysis_result
from components.waste_input import render_waste_input
from modules.ai_agent import (
    AIAgentError,
    analyze_text_fallback,
    analyze_waste_with_live_ai,
    get_ai_configuration_status,
)
from modules.database import init_db, log_analysis

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
LOGO_PATH = ASSETS_DIR / "logo.png"


def _get_logo_data_uri() -> str:
    if not LOGO_PATH.exists():
        return ""
    encoded = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #f6faf7;
            color: #0f172a;
        }
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2.2rem;
            max-width: 1120px;
        }
        .ww-hero {
            background: #ffffff;
            border: 1px solid #d1fae5;
            border-left: 5px solid #15803d;
            border-radius: 14px;
            padding: 0.95rem 1.25rem;
            margin-bottom: 1.1rem;
            box-shadow: 0 2px 10px rgba(21, 128, 61, 0.05);
            display: flex;
            align-items: center;
            gap: 14px;
        }
        .ww-hero-logo {
            width: 48px;
            height: 48px;
            border-radius: 10px;
            flex-shrink: 0;
        }
        .ww-title {
            color: #14532d;
            font-size: 1.5rem;
            font-weight: 800;
            margin: 0;
            line-height: 1.15;
            letter-spacing: -0.01em;
        }
        .ww-tagline {
            color: #334155;
            font-size: 0.94rem;
            font-weight: 500;
            margin: 0.2rem 0 0 0;
        }
        .ww-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 1.05rem 1.2rem;
            margin-bottom: 0.9rem;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
        }
        .ww-card-subtle {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 0.85rem 1rem;
            font-size: 0.9rem;
            line-height: 1.55;
        }
        .ww-upload-frame {
            background: #f0fdf4;
            border: 1.5px dashed #86efac;
            border-radius: 12px;
            padding: 0.7rem 1rem;
            margin-bottom: 0.5rem;
            font-size: 0.88rem;
            color: #166534;
        }
        .ww-action-banner {
            border-radius: 14px;
            padding: 1.05rem 1.25rem;
            margin-bottom: 0.95rem;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
        }
        .ww-safety-box {
            background: #fffbeb;
            border: 1px solid #fde68a;
            border-left: 5px solid #d97706;
            border-radius: 12px;
            padding: 0.9rem 1.1rem;
            margin: 0.75rem 0 0.95rem 0;
            color: #78350f;
        }
        .ww-eyebrow {
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            color: #64748b;
            text-transform: uppercase;
        }
        .ww-muted {
            color: #64748b;
            font-size: 0.82rem;
        }
        .ww-grid-3 {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 12px;
        }
        .ww-grid-4 {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
            gap: 12px;
            margin-bottom: 1rem;
        }
        .ww-mini-stat {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 0.75rem 0.95rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
        }
        .ww-flow-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
            gap: 10px;
            margin: 0.5rem 0 1rem 0;
        }
        .ww-flow-step {
            background: #ffffff;
            border: 1px solid #d1fae5;
            border-radius: 12px;
            padding: 0.8rem 0.9rem;
        }
        div[data-testid="stMetric"] {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 0.8rem 1rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        div.stButton > button[kind="secondary"] {
            border-radius: 999px;
            font-size: 0.83rem;
            padding: 0.35rem 0.65rem;
            border-color: #cbd5e1;
            background-color: #ffffff;
        }
        div.stButton > button[kind="secondary"]:hover {
            border-color: #15803d;
            color: #15803d;
            background-color: #f0fdf4;
        }
        @media (max-width: 768px) {
            .block-container {
                padding-top: 0.9rem;
                padding-left: 0.85rem;
                padding-right: 0.85rem;
            }
            .ww-hero {
                padding: 0.8rem 1rem;
            }
            .ww-title {
                font-size: 1.28rem;
            }
            .ww-tagline {
                font-size: 0.86rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_sidebar_settings() -> dict[str, str]:
    with st.sidebar:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), width=56)
        st.markdown("### WasteWise Agent")
        nav_choice = st.radio(
            "Navigation",
            options=["Analyze Waste", "My Impact", "About"],
            label_visibility="collapsed",
            key="wastewise_nav",
        )

        st.divider()
        st.markdown("##### AI Provider")
        with st.expander("API Key Settings (Session)", expanded=False):
            st.caption(
                "Optional: keys entered here stay in memory for this session only and are never saved to disk."
            )
            session_provider = st.selectbox(
                "Provider",
                options=["auto", "gemini", "openai"],
                index=0,
                key="ww_session_provider",
            )
            session_api_key = st.text_input(
                "API Key",
                type="password",
                placeholder="Paste GEMINI_API_KEY or OPENAI_API_KEY",
                key="ww_session_api_key",
            )
            session_model = st.text_input(
                "Model override (optional)",
                placeholder="e.g., gemini-3.5-flash-lite or gpt-4o-mini",
                key="ww_session_model",
            )
            session_base_url = st.text_input(
                "OpenAI Base URL (optional)",
                placeholder="Leave blank for standard OpenAI",
                key="ww_session_base_url",
            )

        ai_status = get_ai_configuration_status(
            session_provider=st.session_state.get("ww_session_provider"),
            session_api_key=st.session_state.get("ww_session_api_key"),
            session_model=st.session_state.get("ww_session_model"),
            session_base_url=st.session_state.get("ww_session_base_url"),
        )
        if ai_status.configured:
            st.success(ai_status.message)
        else:
            st.warning("Live AI key not set. Demo / Offline Rule-Based Mode ready for text items.")

        return {
            "nav": nav_choice,
            "session_provider": session_provider,
            "session_api_key": session_api_key,
            "session_model": session_model,
            "session_base_url": session_base_url,
        }


def _render_header() -> None:
    logo_uri = _get_logo_data_uri()
    logo_html = f'<img src="{logo_uri}" alt="WasteWise logo" class="ww-hero-logo" />' if logo_uri else ""
    st.markdown(
        f"""
        <div class="ww-hero">
            {logo_html}
            <div>
                <div class="ww-title">WasteWise Agent</div>
                <p class="ww-tagline">Take a picture of waste. Discover what to do with it. Make a better environmental choice.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(
        page_title="WasteWise Agent | Sustainable Waste Decision Support",
        page_icon="♻️",
        layout="wide",
        initial_sidebar_state="auto",
    )
    _inject_custom_css()

    try:
        init_db()
    except Exception as exc:
        st.error(f"Database initialization error: {exc}")

    sidebar_cfg = _render_sidebar_settings()
    _render_header()

    ai_status = get_ai_configuration_status(
        session_provider=sidebar_cfg["session_provider"],
        session_api_key=sidebar_cfg["session_api_key"],
        session_model=sidebar_cfg["session_model"],
        session_base_url=sidebar_cfg["session_base_url"],
    )

    page = sidebar_cfg["nav"]
    if page == "Analyze Waste":
        request = render_waste_input(ai_status)
        if request is not None:
            with st.spinner("Identifying item and evaluating the best sustainable option..."):
                try:
                    if request["use_demo_fallback"]:
                        result = analyze_text_fallback(
                            item_text=request["item_text"],
                            location=request["location"],
                        )
                    else:
                        result = analyze_waste_with_live_ai(
                            item_text=request["item_text"],
                            image=request["image"],
                            location=request["location"],
                            session_provider=sidebar_cfg["session_provider"],
                            session_api_key=sidebar_cfg["session_api_key"],
                            session_model=sidebar_cfg["session_model"],
                            session_base_url=sidebar_cfg["session_base_url"],
                        )

                    analysis_id = uuid.uuid4().hex
                    log_analysis(
                        input_type=request["input_type"],
                        item_name=result.item_name,
                        category=result.category,
                        recommended_action=result.recommended_action,
                        analysis_mode=result.analysis_mode,
                    )
                    st.session_state["last_analysis_result"] = result
                    st.session_state["last_analysis_id"] = analysis_id
                    st.session_state["last_analysis_location"] = request["location"]
                except AIAgentError as exc:
                    st.error(str(exc))
                except Exception:
                    st.error(
                        "An unexpected error occurred while analyzing the item. "
                        "Please verify your input and try again."
                    )

        if "last_analysis_result" in st.session_state:
            render_analysis_result(
                st.session_state["last_analysis_result"],
                analysis_id=st.session_state["last_analysis_id"],
                location=st.session_state.get("last_analysis_location", ""),
            )

    elif page == "My Impact":
        render_dashboard()
    else:
        render_about()


if __name__ == "__main__":
    main()
