"""Automated test suite for WasteWise Agent."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pytest
from PIL import Image

from modules.ai_agent import (
    AIAgentError,
    analyze_text_fallback,
    analyze_waste_with_live_ai,
    get_ai_configuration_status,
)
from modules.database import (
    delete_confirmed_action,
    get_confirmed_actions,
    get_total_analyzed_count,
    init_db,
    log_analysis,
    save_confirmed_action,
)
from modules.environmental_impact import calculate_impact_summary
from modules.image_analysis import ImageValidationError, validate_and_prepare_image


def _make_sample_image_bytes(fmt: str = "PNG", size: tuple[int, int] = (240, 180)) -> bytes:
    buf = BytesIO()
    img = Image.new("RGB", size, color=(34, 139, 34))
    img.save(buf, format=fmt)
    return buf.getvalue()


@pytest.mark.parametrize(
    ("query", "expected_category", "allowed_actions"),
    [
        ("Empty plastic water bottle", "Plastic", {"Reuse", "Recycle"}),
        ("Cardboard box", "Cardboard", {"Reuse", "Recycle"}),
        ("Aluminum can", "Metal", {"Recycle"}),
        ("Broken mobile phone", "Electronic waste", {"Repair", "Recycle", "Safe disposal"}),
        ("Old cotton clothes", "Textile", {"Reuse", "Repair", "Recycle"}),
        ("Food leftovers", "Organic waste", {"Recycle", "Reuse", "Safe disposal"}),
        ("Broken glass jar", "Glass", {"Safe disposal"}),
        ("Damaged wooden chair", "Wood", {"Repair", "Reuse", "Safe disposal"}),
    ],
)
def test_eight_core_examples_fallback(query: str, expected_category: str, allowed_actions: set[str]) -> None:
    res = analyze_text_fallback(item_text=query, location="Lahore")
    assert res.analysis_mode == "demo_fallback"
    assert res.category == expected_category
    assert res.recommended_action in allowed_actions
    assert len(res.instructions) >= 2
    assert "Lahore" in res.local_guidance
    assert "cannot verify" in res.local_guidance.lower() or "confirm" in res.local_guidance.lower()


def test_broken_mobile_phone_safety_and_avoid_rules() -> None:
    res = analyze_text_fallback(item_text="Broken mobile phone")
    joined_safety = " ".join(res.safety_notes).lower()
    joined_avoid = " ".join(res.avoid_actions).lower()
    assert "battery" in joined_safety or "puncture" in joined_safety
    assert "household recycling" in joined_avoid or "ordinary" in joined_avoid


def test_ewaste_recycle_vs_unsafe_battery_guardrails() -> None:
    from modules.decision_engine import apply_decision_guardrails
    from modules.schemas import WasteAnalysisResult

    # Broken phone recommended for certified e-waste recycling should remain "Recycle"
    recyclable_phone = WasteAnalysisResult.from_raw_dict(
        {
            "item_name": "Broken mobile phone",
            "material": ["Mixed electronics", "Lithium-ion battery"],
            "category": "Electronic waste",
            "condition": "Broken screen, battery intact",
            "identification_confidence": "High",
            "recommended_action": "Recycle",
            "reasoning": "Authorized e-waste recycling recovers metals safely.",
            "instructions": ["Take to a certified e-waste recycler."],
        }
    )
    guarded_phone = apply_decision_guardrails(recyclable_phone)
    assert guarded_phone.recommended_action == "Recycle"
    assert any("puncture" in s.lower() for s in guarded_phone.safety_notes)
    assert any("household recycling" in a.lower() for a in guarded_phone.avoid_actions)

    # Swollen or leaking battery cannot be safely recovered via normal recycling -> Safe disposal
    swollen_battery = WasteAnalysisResult.from_raw_dict(
        {
            "item_name": "Phone with swollen lithium-ion battery",
            "material": ["Lithium-ion battery", "Mixed electronics"],
            "category": "Electronic waste",
            "condition": "Swollen battery casing",
            "identification_confidence": "High",
            "recommended_action": "Recycle",
            "reasoning": "Battery hazard.",
            "instructions": ["Bring to hazardous waste drop-off."],
        }
    )
    guarded_swollen = apply_decision_guardrails(swollen_battery)
    assert guarded_swollen.recommended_action == "Safe disposal"
    assert any("puncture" in s.lower() for s in guarded_swollen.safety_notes)


def test_contaminated_cardboard_guardrail() -> None:
    res = analyze_text_fallback(item_text="Greasy pizza box contaminated cardboard")
    assert res.category == "Cardboard"
    assert res.recommended_action == "Safe disposal"
    assert any("grease" in a.lower() or "contaminated" in a.lower() for a in res.avoid_actions)


def test_empty_text_raises_friendly_error() -> None:
    with pytest.raises(AIAgentError):
        analyze_text_fallback(item_text="   ")
    with pytest.raises(AIAgentError):
        analyze_waste_with_live_ai(item_text="   ")


def test_missing_api_key_reports_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "auto")

    with patch("modules.ai_agent.load_project_env", return_value=None):
        status = get_ai_configuration_status()
        assert status.configured is False
        assert status.provider == "none"

        with pytest.raises(AIAgentError) as exc_info:
            analyze_waste_with_live_ai(item_text="Plastic water bottle")
        assert "api key" in str(exc_info.value).lower()


def test_image_validation_accepts_valid_formats() -> None:
    for ext, fmt in [("sample.jpg", "JPEG"), ("sample.png", "PNG"), ("sample.webp", "WEBP")]:
        raw = _make_sample_image_bytes(fmt=fmt)
        prepared = validate_and_prepare_image(raw, ext)
        assert prepared.width == 240
        assert prepared.height == 180
        assert len(prepared.base64_data) > 20


def test_image_validation_rejects_bad_inputs() -> None:
    with pytest.raises(ImageValidationError):
        validate_and_prepare_image(b"", "empty.jpg")

    with pytest.raises(ImageValidationError):
        validate_and_prepare_image(b"not an image", "fake.jpg")

    with pytest.raises(ImageValidationError):
        validate_and_prepare_image(_make_sample_image_bytes("PNG"), "doc.pdf")

    with pytest.raises(ImageValidationError):
        validate_and_prepare_image(b"x" * 2048, "big.jpg", max_bytes=1024)


def test_live_ai_mocked_vision_and_json_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "AIza-fake-test-key")

    prepared = validate_and_prepare_image(_make_sample_image_bytes("PNG"), "bottle.png")
    responses = iter(
        [
            "not valid json at all",
            """```json
            {
              "item_name": "PET Water Bottle",
              "material": ["PET plastic"],
              "category": "Plastic",
              "condition": "Clean and empty",
              "identification_confidence": "High",
              "recommended_action": "Reuse",
              "reasoning": "Clean intact bottle can be reused safely for non-heated storage.",
              "instructions": ["Rinse with cool water", "Reuse or recycle when worn"]
            }
            ```""",
        ]
    )

    with patch("modules.ai_agent._call_gemini", side_effect=lambda **_: next(responses)):
        res = analyze_waste_with_live_ai(image=prepared, location="Karachi")

    assert res.analysis_mode == "live_ai"
    assert res.item_name == "PET Water Bottle"
    assert res.recommended_action == "Reuse"
    assert "Karachi" in res.local_guidance


def test_database_persistence_and_impact_calculations(tmp_path: Path) -> None:
    db_file = tmp_path / "test_wastewise.db"
    init_db(db_file)

    # Empty state check
    empty_summary = calculate_impact_summary(
        get_confirmed_actions(db_file),
        get_total_analyzed_count(db_file),
    )
    assert empty_summary.total_analyzed == 0
    assert empty_summary.total_confirmed_actions == 0
    assert empty_summary.estimated_diverted_weight_kg == 0.0

    # Logging an analysis does NOT count as a confirmed action
    log_analysis(
        input_type="text",
        item_name="Plastic bottle",
        category="Plastic",
        recommended_action="Reuse",
        analysis_mode="demo_fallback",
        db_path=db_file,
    )
    assert get_total_analyzed_count(db_file) == 1
    assert len(get_confirmed_actions(db_file)) == 0

    # Save confirmed actions + verify duplicate analysis_id prevention
    _, created_1 = save_confirmed_action(
        item_name="Plastic bottle",
        material="PET plastic",
        category="Plastic",
        recommended_action="Reuse",
        confirmed_action="Reused",
        weight_kg=0.03,
        analysis_id="an-1",
        db_path=db_file,
    )
    _, created_dup = save_confirmed_action(
        item_name="Plastic bottle",
        material="PET plastic",
        category="Plastic",
        recommended_action="Reuse",
        confirmed_action="Reused",
        weight_kg=0.03,
        analysis_id="an-1",
        db_path=db_file,
    )
    assert created_1 is True
    assert created_dup is False

    save_confirmed_action(
        item_name="Aluminum can",
        material="Aluminum",
        category="Metal",
        recommended_action="Recycle",
        confirmed_action="Recycled",
        weight_kg=0.02,
        analysis_id="an-2",
        db_path=db_file,
    )
    save_confirmed_action(
        item_name="Wooden chair",
        material="Wood",
        category="Wood",
        recommended_action="Repair",
        confirmed_action="Repaired",
        weight_kg=4.5,
        analysis_id="an-3",
        db_path=db_file,
    )
    row_id_4, _ = save_confirmed_action(
        item_name="Broken glass jar",
        material="Glass",
        category="Glass",
        recommended_action="Safe disposal",
        confirmed_action="Safely disposed",
        weight_kg=0.25,
        analysis_id="an-4",
        db_path=db_file,
    )

    records = get_confirmed_actions(db_file)
    summary = calculate_impact_summary(records, get_total_analyzed_count(db_file))
    assert summary.total_confirmed_actions == 4
    assert summary.reused_weight_kg == pytest.approx(0.03)
    assert summary.recycled_weight_kg == pytest.approx(0.02)
    assert summary.repaired_weight_kg == pytest.approx(4.5)
    assert summary.safely_disposed_weight_kg == pytest.approx(0.25)
    assert summary.total_confirmed_weight_kg == pytest.approx(4.8)
    # Estimated waste diverted counts ONLY Reused + Recycled (not Repaired or Safely disposed)
    assert summary.estimated_diverted_weight_kg == pytest.approx(0.05)

    assert delete_confirmed_action(row_id_4, db_path=db_file) is True
    assert len(get_confirmed_actions(db_file)) == 3


def test_streamlit_ui_end_to_end(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from streamlit.testing.v1 import AppTest

    st_dir = tmp_path / ".streamlit"
    st_dir.mkdir(exist_ok=True)
    (st_dir / "credentials.toml").write_text('[general]\nemail = ""\n', encoding="utf-8")

    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("WASTEWISE_DB_PATH", str(tmp_path / "ui_test.db"))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    with patch("modules.ai_agent.load_project_env", return_value=None):
        at = AppTest.from_file(str(app_path), default_timeout=20)
        at.run()
        assert not at.exception

        at.text_input(key="wastewise_text_input").set_value("Broken mobile phone")
        at.text_input(key="wastewise_location").set_value("Lahore")
        analyze_btn = [b for b in at.button if "Analyze" in b.label][0]
        analyze_btn.click().run()
        assert not at.exception
        assert "last_analysis_result" in at.session_state

        # Submit the action confirmation form
        at.number_input[0].set_value(0.185)
        at.button[-1].click().run()
        assert not at.exception

        # Navigate to My Impact and verify metrics, Plotly charts, and activity history render cleanly
        at.radio(key="wastewise_nav").set_value("My Impact").run()
        assert not at.exception
        assert len(at.metric) >= 4
        assert len(at.get("plotly_chart")) == 2
        assert len(at.dataframe) == 1

        # Navigate to About page
        at.radio(key="wastewise_nav").set_value("About").run()
        assert not at.exception

