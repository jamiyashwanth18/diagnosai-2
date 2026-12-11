"""Unit tests for the invite-redeem and persona-pick logic in app/services.py."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app import services
from app.models import Invite
from app.schemas import PersonaId, PersonaRole, RedeemRequest, RedeemResponse


def _make_invite(
    db_session: Session,
    *,
    token: str,
    persona_id: str,
    role: str,
    expires_at: datetime,
    redeemed_at: datetime | None = None,
) -> Invite:
    invite = Invite(
        id=str(uuid4()),
        token=token,
        persona_id=persona_id,
        role=role,
        expires_at=expires_at,
        redeemed_at=redeemed_at,
        created_at=datetime.now(UTC),
    )
    db_session.add(invite)
    db_session.flush()
    return invite


def test_ac057_redeems_a_valid_clinician_invite_link(db_session: Session) -> None:
    token = f"inv-tok-{uuid4().hex[:8]}"
    _make_invite(
        db_session,
        token=token,
        persona_id=PersonaId.SYNTH_HERO_02.value,
        role=PersonaRole.CLINICIAN.value,
        expires_at=datetime.now(UTC) + timedelta(hours=1),
    )

    response = services.redeem(db_session, RedeemRequest(invite_token=token))

    assert response.token
    assert response.role == PersonaRole.CLINICIAN
    assert response.persona_id == PersonaId.SYNTH_HERO_02
    assert response.expires_at > datetime.now(UTC)


def test_ac057_redeems_a_valid_patient_invite_link(db_session: Session) -> None:
    token = f"inv-tok-{uuid4().hex[:8]}"
    _make_invite(
        db_session,
        token=token,
        persona_id=PersonaId.SYNTH_HERO_04.value,
        role=PersonaRole.PATIENT.value,
        expires_at=datetime.now(UTC) + timedelta(hours=1),
    )

    response = services.redeem(db_session, RedeemRequest(invite_token=token))

    assert response.role == PersonaRole.PATIENT
    assert response.persona_id == PersonaId.SYNTH_HERO_04


def test_ac057_rejects_an_expired_invite_link(db_session: Session) -> None:
    token = f"inv-tok-{uuid4().hex[:8]}"
    _make_invite(
        db_session,
        token=token,
        persona_id=PersonaId.SYNTH_HERO_01.value,
        role=PersonaRole.CLINICIAN.value,
        expires_at=datetime.now(UTC) - timedelta(days=1),
    )

    with pytest.raises(HTTPException) as excinfo:
        services.redeem(db_session, RedeemRequest(invite_token=token))

    assert excinfo.value.status_code == 400


def test_ac057_rejects_reuse_of_an_already_redeemed_invite(db_session: Session) -> None:
    token = f"inv-tok-{uuid4().hex[:8]}"
    _make_invite(
        db_session,
        token=token,
        persona_id=PersonaId.SYNTH_HERO_01.value,
        role=PersonaRole.CLINICIAN.value,
        expires_at=datetime.now(UTC) + timedelta(hours=1),
    )

    services.redeem(db_session, RedeemRequest(invite_token=token))

    with pytest.raises(HTTPException) as excinfo:
        services.redeem(db_session, RedeemRequest(invite_token=token))

    assert excinfo.value.status_code == 400


def test_ac057_rejects_an_unknown_invite_token(db_session: Session) -> None:
    with pytest.raises(HTTPException) as excinfo:
        services.redeem(db_session, RedeemRequest(invite_token="inv-tok-unknown00"))

    assert excinfo.value.status_code == 400


def test_ac057_rejects_a_request_with_no_identifying_field() -> None:
    with pytest.raises(ValueError):
        RedeemRequest()


def test_ac058_redeems_a_persona_pick_as_patient(db_session: Session) -> None:
    response = services.redeem(
        db_session,
        RedeemRequest(persona_id=PersonaId.SYNTH_HERO_03, role=PersonaRole.PATIENT),
    )

    assert response.role == PersonaRole.PATIENT
    assert response.persona_id == PersonaId.SYNTH_HERO_03
    assert response.token


def test_ac058_redeems_a_persona_pick_as_clinician(db_session: Session) -> None:
    response = services.redeem(
        db_session,
        RedeemRequest(persona_id=PersonaId.SYNTH_HERO_05, role=PersonaRole.CLINICIAN),
    )

    assert response.role == PersonaRole.CLINICIAN
    assert response.persona_id == PersonaId.SYNTH_HERO_05


def test_ac058_rejects_a_persona_pick_with_no_role() -> None:
    with pytest.raises(ValueError):
        RedeemRequest(persona_id=PersonaId.SYNTH_HERO_03)


def test_ac058_rejects_an_unknown_persona_id() -> None:
    with pytest.raises(ValueError):
        RedeemRequest.model_validate({"personaId": "synth-hero-99", "role": "patient"})


def test_ac059_redeem_response_has_only_token_role_persona_and_expiry() -> None:
    assert set(RedeemResponse.model_fields.keys()) == {
        "token",
        "role",
        "persona_id",
        "expires_at",
    }
