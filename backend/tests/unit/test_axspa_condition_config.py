"""Unit tests for the axSpA condition configuration (US-013) in app/conditions/axspa.py."""

from app import services
from app.conditions import axspa


def test_ac029_axspa_criteria_names_live_in_the_condition_config_not_inline() -> None:
    """The recognised ASAS/SPARTAN criteria names are held in app.conditions.axspa,
    and the rules engine in services.py reads them from there rather than defining
    its own copy (AC-029, NFR-010).
    """
    assert axspa.CRITERIA_NAMES == [
        axspa.INFLAMMATORY_BACK_PAIN_PATTERN,
        axspa.NSAID_RESPONSE,
        axspa.FAMILY_HISTORY,
        axspa.ALTERNATING_BUTTOCK_PAIN,
        axspa.IMAGING_EVIDENCE,
        axspa.LABORATORY_EVIDENCE,
    ]
    assert services.CRITERIA_NAMES is axspa.CRITERIA_NAMES


def test_ac029_axspa_imaging_signal_codes_live_in_the_condition_config() -> None:
    """The imaging signal codes the hosted LLM reads from a radiology report (the
    system prompt and finding keys) are held in the axSpA condition config, not
    inline in the generic ingestion code.
    """
    assert axspa.IMAGING_FINDING_KEYS == (
        "sacroiliitis",
        "iliac_side_only_sclerosis",
        "erosions_present",
        "bone_marrow_edema",
    )
    assert "axSpA" in axspa.IMAGING_SYSTEM_PROMPT
    assert services.RADIOLOGY_REPORT_TEXT_FIELD == axspa.RADIOLOGY_REPORT_TEXT_FIELD


def test_ac029_qualifying_rules_are_axspa_specific_configuration() -> None:
    """The intake-answer qualifying rules behind each criterion are axSpA-specific
    judgment calls, kept in the condition config rather than the generic engine.
    """
    assert axspa.qualifies_morning_stiffness("30 to 60 minutes") is True
    assert axspa.qualifies_morning_stiffness("Less than 30 minutes") is False
    assert axspa.qualifies_yes("Yes") is True
    assert axspa.qualifies_yes("No") is False
    assert axspa.qualifies_nsaid_relief("Marked relief") is True
    assert axspa.qualifies_nsaid_relief("Some relief") is False
    assert axspa.qualifies_family_history("Father has axSpA") is True
    assert axspa.qualifies_family_history("No") is False
    assert axspa.qualifies_family_history("Not sure") is False


def test_ac028_imaging_weighs_against_axspa_uses_the_condition_config_rule() -> None:
    """Iliac-side-only sclerosis with no erosions weighs against axSpA (AC-028), a
    rule held in the axSpA condition config, not the generic imaging code.
    """
    assert (
        axspa.imaging_weighs_against_axspa(
            {"iliac_side_only_sclerosis": True, "erosions_present": False}
        )
        is True
    )
    assert (
        axspa.imaging_weighs_against_axspa(
            {"iliac_side_only_sclerosis": True, "erosions_present": True}
        )
        is False
    )
    assert axspa.imaging_weighs_against_axspa({"iliac_side_only_sclerosis": False}) is False


def test_ac030_no_condition_selection_is_required_to_use_the_axspa_config() -> None:
    """The axSpA pack is read directly with no registry or condition-selection
    step: no generic multi-condition framework is required for the PoC (AC-030).
    """
    assert hasattr(axspa, "CRITERIA_NAMES")
    assert hasattr(axspa, "IMAGING_FINDING_KEYS")
