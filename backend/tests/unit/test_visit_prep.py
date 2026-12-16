"""Unit tests for the visit-prep summary logic (US-014) in app/services.py."""

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app import services
from app.models import Persona


def _persona(db_session: Session, id: str = "synth-hero-03") -> Persona:
    return db_session.get(Persona, id)


def _answer_all_intake_questions(db_session: Session, persona: Persona) -> None:
    services.save_intake_answer(
        db_session, persona, "morning_stiffness_duration", "More than 60 minutes"
    )
    services.save_intake_answer(db_session, persona, "night_pain", "Yes")
    services.save_intake_answer(db_session, persona, "exercise_response", "Yes")
    services.save_intake_answer(db_session, persona, "nsaid_response", "Marked relief")
    services.save_intake_answer(db_session, persona, "alternating_buttock_pain", "Yes")
    services.save_intake_answer(db_session, persona, "family_history", "Father has it")
    services.save_intake_answer(db_session, persona, "body_map", "Lower back and both buttocks")


_RISK_WORDS = ("risk", "tier", "score", "likely", "diagnosis", "axspa", "spondyloarthritis")


def _assert_no_risk_language(text: str) -> None:
    lowered = text.lower()
    for word in _RISK_WORDS:
        assert word not in lowered, f"{word!r} leaked into visit-prep text: {text!r}"


def test_ac031_visit_prep_rejects_incomplete_intake(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-04")
    # Only 4 of 7 questions answered, as TC-116 sets up.
    services.save_intake_answer(
        db_session, persona, "morning_stiffness_duration", "More than 60 minutes"
    )
    services.save_intake_answer(db_session, persona, "night_pain", "Yes")
    services.save_intake_answer(db_session, persona, "exercise_response", "Yes")
    services.save_intake_answer(db_session, persona, "nsaid_response", "Marked relief")

    with pytest.raises(HTTPException) as exc_info:
        services.get_visit_prep(db_session, persona)

    assert exc_info.value.status_code == 400


def test_ac031_visit_prep_returns_story_patterns_and_questions(db_session: Session) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)

    result = services.get_visit_prep(db_session, persona)

    assert result.timeline_story
    assert result.patterns_to_raise
    assert result.questions_to_ask


def test_ac031_patterns_to_raise_is_never_empty_even_with_no_qualifying_answers(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    services.save_intake_answer(db_session, persona, "morning_stiffness_duration", "None")
    services.save_intake_answer(db_session, persona, "night_pain", "No")
    services.save_intake_answer(db_session, persona, "exercise_response", "No")
    services.save_intake_answer(db_session, persona, "nsaid_response", "No relief")
    services.save_intake_answer(db_session, persona, "alternating_buttock_pain", "No")
    services.save_intake_answer(db_session, persona, "family_history", "No")
    services.save_intake_answer(db_session, persona, "body_map", "Lower back")

    result = services.get_visit_prep(db_session, persona)

    assert result.patterns_to_raise
    assert result.questions_to_ask


def test_ac032_visit_prep_never_mentions_risk_tier_score_or_disease_name(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)

    result = services.get_visit_prep(db_session, persona)

    _assert_no_risk_language(result.timeline_story)
    for pattern in result.patterns_to_raise:
        _assert_no_risk_language(pattern)
    for question in result.questions_to_ask:
        _assert_no_risk_language(question)
