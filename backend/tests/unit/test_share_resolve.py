"""Unit tests for resolving a share link to the clinician case view (US-015.2,
AC-034) in app/services.py.
"""

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app import services
from app.models import Persona
from app.schemas import PersonaRole, RedeemRequest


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


def test_ac034_redeeming_a_share_link_opens_a_clinician_session_for_the_right_persona(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    share = services.share_case(db_session, persona)
    token = share.share_url.rsplit("/", 1)[-1]

    response = services.redeem(db_session, RedeemRequest(invite_token=token))

    assert response.role == PersonaRole.CLINICIAN
    assert response.persona_id.value == persona.id
    assert response.token


def test_ac034_rejects_an_invalid_share_token(db_session: Session) -> None:
    with pytest.raises(HTTPException) as exc_info:
        services.redeem(db_session, RedeemRequest(invite_token="share-tok-never-issued"))

    assert exc_info.value.status_code == 400


def test_ac034_a_redeemed_share_link_cannot_be_reused(db_session: Session) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    share = services.share_case(db_session, persona)
    token = share.share_url.rsplit("/", 1)[-1]

    services.redeem(db_session, RedeemRequest(invite_token=token))

    with pytest.raises(HTTPException) as exc_info:
        services.redeem(db_session, RedeemRequest(invite_token=token))

    assert exc_info.value.status_code == 400
