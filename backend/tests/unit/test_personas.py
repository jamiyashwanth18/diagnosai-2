"""Unit tests for the persona-pick listing and symptom intake in app/services.py."""

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app import services
from app.models import Persona
from app.schemas import PersonaRead


def test_ac058_lists_the_six_synthetic_personas(db_session: Session) -> None:
    personas = services.list_personas(db_session)

    ids = {persona.id.value for persona in personas}
    assert ids == {f"synth-hero-{n:02d}" for n in range(1, 7)}
    assert all(persona.is_synthetic for persona in personas)


def test_ac059_persona_entries_have_no_payment_fields() -> None:
    assert set(PersonaRead.model_fields.keys()) == {
        "id",
        "cohort_code",
        "display_name",
        "is_synthetic",
    }


def _persona(db_session: Session, id: str = "synth-hero-02") -> Persona:
    return db_session.get(Persona, id)


def test_ac011_fetch_intake_lists_every_question_with_options_and_why_we_ask(
    db_session: Session,
) -> None:
    persona = _persona(db_session)

    intake = services.get_intake(db_session, persona)

    assert [q.key for q in intake.questions] == [q.key for q in services.INTAKE_QUESTIONS]
    assert all(q.why_we_ask and q.options for q in intake.questions)
    assert intake.answers == {}
    assert intake.resume_key == "morning_stiffness_duration"


def test_ac012_saving_an_answer_saves_it_and_advances_the_resume_point(
    db_session: Session,
) -> None:
    persona = _persona(db_session)

    result = services.save_intake_answer(
        db_session, persona, "morning_stiffness_duration", "More than 60 minutes"
    )

    assert result.saved is True
    assert result.next_question_key == "night_pain"
    intake = services.get_intake(db_session, persona)
    assert intake.answers["morning_stiffness_duration"] == "More than 60 minutes"
    assert intake.resume_key == "night_pain"


def test_ac012_saving_an_answer_for_an_unknown_question_is_rejected(
    db_session: Session,
) -> None:
    persona = _persona(db_session)

    with pytest.raises(HTTPException) as exc_info:
        services.save_intake_answer(db_session, persona, "not_a_real_question", "yes")

    assert exc_info.value.status_code == 404


def test_ac012_resaving_an_answered_question_does_not_duplicate_it(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    services.save_intake_answer(db_session, persona, "morning_stiffness_duration", "Yes")

    services.save_intake_answer(db_session, persona, "morning_stiffness_duration", "No")

    intake = services.get_intake(db_session, persona)
    assert intake.answers["morning_stiffness_duration"] == "No"
    assert list(intake.answers.values()).count("No") == 1


def test_ac013_resuming_returns_saved_answers_and_the_first_unanswered_question(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    services.save_intake_answer(db_session, persona, "morning_stiffness_duration", "Yes")
    services.save_intake_answer(db_session, persona, "night_pain", "Yes")

    intake = services.get_intake(db_session, persona)

    assert intake.answers["morning_stiffness_duration"] == "Yes"
    assert intake.answers["night_pain"] == "Yes"
    assert intake.resume_key == "exercise_response"


def test_ac015_submitting_tags_each_answer_onto_the_timeline_as_you_told_us(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    for question in services.INTAKE_QUESTIONS:
        services.save_intake_answer(db_session, persona, question.key, "3 weeks ago")

    result = services.submit_intake(db_session, persona)

    assert result.completed is True
    assert result.added_entries == len(services.INTAKE_QUESTIONS)
    entries = services.get_timeline(db_session, persona)
    intake_entries = [e for e in entries if e.provenance.value == "You told us"]
    assert len(intake_entries) == len(services.INTAKE_QUESTIONS)
    assert all("3 weeks ago" in entry.description for entry in intake_entries)


def test_ac015_submitting_an_incomplete_intake_is_rejected(db_session: Session) -> None:
    persona = _persona(db_session)
    services.save_intake_answer(db_session, persona, "morning_stiffness_duration", "Yes")

    with pytest.raises(HTTPException) as exc_info:
        services.submit_intake(db_session, persona)

    assert exc_info.value.status_code == 400
    entries = services.get_timeline(db_session, persona)
    assert not [e for e in entries if e.provenance.value == "You told us"]


def test_ac014_intake_covers_every_symptom_pattern_topic(db_session: Session) -> None:
    persona = _persona(db_session)

    intake = services.get_intake(db_session, persona)

    keys = {q.key for q in intake.questions}
    assert {
        "morning_stiffness_duration",
        "night_pain",
        "exercise_response",
        "nsaid_response",
        "alternating_buttock_pain",
        "family_history",
        "body_map",
    } <= keys


def test_ac014_body_map_question_is_the_last_question(db_session: Session) -> None:
    persona = _persona(db_session)

    intake = services.get_intake(db_session, persona)

    assert intake.questions[-1].key == "body_map"
