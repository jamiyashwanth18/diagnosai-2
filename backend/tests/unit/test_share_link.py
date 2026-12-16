"""Unit tests for the share-link and QR code generation logic (US-015.1) in
app/services.py.
"""

import base64

import pytest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import services
from app.models import Invite, Persona
from app.schemas import PersonaRole


def _persona(db_session: Session, id: str = "synth-hero-01") -> Persona:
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


def test_ac033_generates_a_share_link_and_qr_code_for_a_completed_case(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)

    result = services.share_case(db_session, persona)

    assert result.share_url.startswith("http")
    assert result.qr_png_url.startswith("data:image/png;base64,")
    # The QR payload decodes to real PNG bytes.
    encoded = result.qr_png_url.removeprefix("data:image/png;base64,")
    png_bytes = base64.b64decode(encoded)
    assert png_bytes.startswith(b"\x89PNG")


def test_ac033_share_creates_a_clinician_invite_bound_to_the_persona(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)

    result = services.share_case(db_session, persona)

    token = result.share_url.rsplit("/", 1)[-1]
    invite = db_session.scalars(select(Invite).where(Invite.token == token)).first()
    assert invite is not None
    assert invite.persona_id == persona.id
    assert invite.role == PersonaRole.CLINICIAN.value
    assert invite.redeemed_at is None


def test_ac033_rejects_sharing_when_the_visit_prep_summary_is_not_complete(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-04")
    # Only 4 of 7 questions answered, as TC-072/TC-116 set up.
    services.save_intake_answer(
        db_session, persona, "morning_stiffness_duration", "More than 60 minutes"
    )
    services.save_intake_answer(db_session, persona, "night_pain", "Yes")
    services.save_intake_answer(db_session, persona, "exercise_response", "Yes")
    services.save_intake_answer(db_session, persona, "nsaid_response", "Marked relief")

    with pytest.raises(HTTPException) as exc_info:
        services.share_case(db_session, persona)

    assert exc_info.value.status_code == 400
