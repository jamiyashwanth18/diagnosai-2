"""Unit tests for session expiry and sign-out enforcement (app/services.py,
app/auth.py): AC-060 and AC-061.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app import services
from app.auth import current_user
from app.errors import NOT_SIGNED_IN
from app.models import Session as SessionModel
from app.schemas import PersonaId, PersonaRole, RedeemRequest


def _issue(db_session: Session) -> str:
    response = services.redeem(
        db_session,
        RedeemRequest(persona_id=PersonaId.SYNTH_HERO_01, role=PersonaRole.PATIENT),
    )
    return response.token


def _make_session(
    db_session: Session, *, expires_at: datetime, revoked_at: datetime | None = None
) -> str:
    token = f"sess-tok-{uuid4().hex[:8]}"
    db_session.add(
        SessionModel(
            id=str(uuid4()),
            token=token,
            persona_id=PersonaId.SYNTH_HERO_01.value,
            role=PersonaRole.PATIENT.value,
            expires_at=expires_at,
            created_at=datetime.now(UTC),
            revoked_at=revoked_at,
        )
    )
    db_session.flush()
    return token


def _credentials(token: str) -> HTTPAuthorizationCredentials:
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def test_ac060_an_active_session_is_found(db_session: Session) -> None:
    token = _issue(db_session)

    record = services.get_active_session(db_session, token)

    assert record is not None
    assert record.persona_id == PersonaId.SYNTH_HERO_01.value


def test_ac060_an_expired_session_is_rejected(db_session: Session) -> None:
    token = _make_session(db_session, expires_at=datetime.now(UTC) - timedelta(hours=1))

    assert services.get_active_session(db_session, token) is None


def test_ac060_an_expired_session_cannot_reach_a_protected_view(db_session: Session) -> None:
    token = _make_session(db_session, expires_at=datetime.now(UTC) - timedelta(hours=1))

    with pytest.raises(Exception) as excinfo:
        current_user(_credentials(token), db_session)

    assert excinfo.value.status_code == NOT_SIGNED_IN.status_code


def test_ac060_an_active_session_reaches_a_protected_view(db_session: Session) -> None:
    token = _issue(db_session)

    user = current_user(_credentials(token), db_session)

    assert user.role == PersonaRole.PATIENT.value


def test_ac061_signing_out_revokes_the_session(db_session: Session) -> None:
    token = _issue(db_session)

    assert services.revoke_session(db_session, token) is True
    assert services.get_active_session(db_session, token) is None


def test_ac061_a_revoked_session_cannot_reach_a_protected_view(db_session: Session) -> None:
    token = _issue(db_session)
    services.revoke_session(db_session, token)

    with pytest.raises(Exception) as excinfo:
        current_user(_credentials(token), db_session)

    assert excinfo.value.status_code == NOT_SIGNED_IN.status_code


def test_ac061_revoking_an_already_revoked_session_reports_nothing_to_revoke(
    db_session: Session,
) -> None:
    token = _issue(db_session)
    services.revoke_session(db_session, token)

    assert services.revoke_session(db_session, token) is False


def test_ac061_revoking_an_unknown_token_reports_nothing_to_revoke(db_session: Session) -> None:
    assert services.revoke_session(db_session, "no-such-token") is False
