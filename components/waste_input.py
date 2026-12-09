
"""Waste input UI component (Image upload & Text description)."""

from __future__ import annotations

import html
import streamlit as st

from modules.ai_agent import AIConfigStatus
from modules.image_analysis import (
    ImageValidationError,
    PreparedImage,
    validate_and_prepare_image,
)

EXAMPLE_ITEMS = [
    "Plastic water bottle",
    "Cardboard box",
    "Aluminum can",
    "Broken mobile phone",
    "Old cotton clothes",
    "Food leftovers",
    "Broken glass jar",
    "Damaged wooden chair",
]


def render_waste_input(ai_status: AIConfigStatus) -> dict | None:
    """Render waste input and return an analysis request when submitted."""

    st.markdown("### What would you like to check?")
    st.caption("Describe a waste item or upload its photo to discover the best next action.")

    input_mode = st.radio(
        "Choose your input method",
        options=["Text Description", "Upload Image"],
        horizontal=True,
        key="wastewise_input_mode",
    )

    prepared_image: PreparedImage | None = None
    item_text = ""
    location = ""
    use_demo_fallback = False

    with st.container(border=True):

        if input_mode == "Upload Image":

            st.markdown("#### 📷 Upload a waste photo")
            st.caption("JPG, JPEG, PNG or WEBP · Maximum 10 MB")

            uploaded = st.file_uploader(
                "Choose an image",
                type=["jpg", "jpeg", "png", "webp"],
                key="wastewise_image_uploader",
            )

            if uploaded is not None:
                try:
                    prepared_image = validate_and_prepare_image(
                        uploaded.getvalue(),
                        uploaded.name,
                    )

                    st.image(
                        prepared_image.raw_bytes,
                        caption="Image ready for analysis",
                        width="stretch",
                    )

                    st.caption(
                        f"{prepared_image.width} × {prepared_image.height} px · "
                        "Processed in memory only."
                    )

                except ImageValidationError as exc:
                    st.error(str(exc))
                    prepared_image = None

            item_text = st.text_input(
                "Additional details (optional)",
                placeholder="e.g. Cracked screen or damaged battery",
                key="wastewise_image_context",
            )

            location = st.text_input(
                "Location (optional)",
                placeholder="City / Country",
                key="wastewise_location",
            )

            if not ai_status.configured:
                st.warning(
                    "Image analysis requires a configured Vision AI API key. "
                    "Add your key in `.env` or sidebar settings."
                )

        else:

            st.markdown("#### ✍️ Describe your waste item")

            item_text = st.text_input(
                "Item description",
                placeholder="e.g. Empty plastic bottle or broken mobile phone",
                label_visibility="collapsed",
                key="wastewise_text_input",
            )

            st.markdown("**Quick examples**")

            chip_cols = st.columns(4)

            for idx, example in enumerate(EXAMPLE_ITEMS):
                with chip_cols[idx % 4]:
                    if st.button(
                        example,
                        key=f"example_chip_{idx}",
                        width="stretch",
                    ):
                        st.session_state["wastewise_text_input"] = example

            location = st.text_input(
                "Location (optional)",
                placeholder="City / Country",
                key="wastewise_location",
            )

            if not ai_status.configured:
                st.info(
                    "Demo / Offline Mode is active. "
                    "Results will use built-in rules, not live AI."
                )
                use_demo_fallback = True

            else:
                use_demo_fallback = st.checkbox(
                    "Use Demo / Offline Mode",
                    value=False,
                    key="wastewise_force_demo",
                )

        submitted = st.button(
            "🌿 Analyze Waste",
            type="primary",
            width="stretch",
        )

    if not submitted:
        return None

    if input_mode == "Upload Image":

        if prepared_image is None:
            st.error("Please upload a valid image before analyzing.")
            return None

        if not ai_status.configured:
            st.error("Configure a Vision AI API key before analyzing images.")
            return None

        return {
            "input_type": "image",
            "image": prepared_image,
            "item_text": item_text,
            "location": location,
            "use_demo_fallback": False,
        }

    if not item_text.strip():
        st.error("Please enter a waste item description.")
        return None

    return {
        "input_type": "text",
        "image": None,
        "item_text": item_text,
        "location": location,
        "use_demo_fallback": use_demo_fallback,
    }
