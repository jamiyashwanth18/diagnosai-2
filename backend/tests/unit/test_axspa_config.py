"""Unit tests for the separated axSpA condition configuration
(app/conditions/axspa.py, AC-029, AC-030).
"""

import inspect
from datetime import date, datetime

from app import services
from app.conditions import axspa


def test_ac029_criteria_definitions_live_in_the_condition_config_module() -> None:
    """The ASAS/SPARTAN criteria are defined once, in axspa.py, not duplicated in the
    generic services module; services only re-exports the same list object.
    """
    assert axspa.CRITERIA_DEFINITIONS
    assert services.CRITERIA_DEFINITIONS is axspa.CRITERIA_DEFINITIONS
    assert {key for key, _ in axspa.CRITERIA_DEFINITIONS} == {
        "back_pain_before_45_with_asas_flag",
        "sacroiliitis_on_imaging_with_spa_feature",
    }


def test_ac029_signal_keywords_and_age_threshold_live_in_the_condition_config_module() -> None:
    """The axSpA signal codes (keywords) and tier-relevant age threshold live on the
    condition module, not as module-level constants of app/services.py.
    """
    assert axspa.BACK_PAIN_KEYWORDS == ("back pain",)
    assert "psoriasis" in axspa.ASAS_FLAG_KEYWORDS
    assert axspa.SACROILIITIS_KEYWORDS == ("sacroiliitis",)
    assert axspa.SPA_FEATURE_KEYWORDS == ("marked relief", "some relief")
    assert axspa.AGE_LIMIT_YEARS == 45
    assert not hasattr(services, "ASAS_SPARTAN_AGE_LIMIT")
    assert not hasattr(services, "_BACK_PAIN_KEYWORDS")


def test_ac029_hla_b27_positive_counts_as_an_asas_flag() -> None:
    assert axspa.is_asas_flag("HLA-B27: positive") is True


def test_ac029_hla_b27_negative_does_not_count_as_an_asas_flag() -> None:
    assert axspa.is_asas_flag("HLA-B27: negative") is False


def test_ac029_other_asas_flags_still_count_without_mentioning_hla_b27() -> None:
    assert axspa.is_asas_flag("History of psoriasis") is True
    assert axspa.is_asas_flag("Ordinary back pain") is False


def test_ac029_mentions_any_is_case_insensitive() -> None:
    assert axspa.mentions_any("Chronic BACK PAIN reported", axspa.BACK_PAIN_KEYWORDS) is True
    assert axspa.mentions_any("No relevant finding", axspa.BACK_PAIN_KEYWORDS) is False


def test_ac029_age_at_computes_whole_years_before_and_after_the_birthday() -> None:
    birth_date = date(1990, 6, 15)
    assert axspa.age_at(birth_date, datetime(2020, 6, 14)) == 29
    assert axspa.age_at(birth_date, datetime(2020, 6, 15)) == 30


def test_ac030_the_rules_engine_takes_no_condition_type_parameter() -> None:
    """The ingestion/rules-engine entry points operate on axSpA directly: no
    condition-selection parameter is required or accepted (AC-030).
    """
    for fn in (services.evaluate_criteria, services.get_criteria_results):
        params = set(inspect.signature(fn).parameters)
        assert params == {"session", "persona"}
