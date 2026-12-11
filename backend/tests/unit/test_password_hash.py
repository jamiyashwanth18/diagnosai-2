"""Unit tests for stored password hashing (app/auth.py): AC-062, NFR-005."""

from uuid import uuid4

from sqlalchemy.orm import Session

from app.auth import PLACEHOLDER_CREDENTIAL, ensure_user, find_user, hash_password, verify_password
from tests.helpers import strong_password


def _email() -> str:
    return f"pwtest-{uuid4().hex[:12]}@example.com"


def test_ac062_a_stored_password_is_kept_only_as_a_hash(db_session: Session) -> None:
    email = _email()
    pw = strong_password()

    ensure_user(db_session, email=email, password=pw, role="clinician")

    user = find_user(db_session, email)
    assert user is not None
    assert user.password_hash != pw
    assert verify_password(pw, user.password_hash)


def test_ac062_an_account_with_no_password_gets_the_placeholder(db_session: Session) -> None:
    email = _email()

    ensure_user(db_session, email=email, password=None, role="clinician")

    user = find_user(db_session, email)
    assert user is not None
    assert user.password_hash == PLACEHOLDER_CREDENTIAL


def test_ac062_the_placeholder_never_verifies_as_a_real_password() -> None:
    assert verify_password("anything-at-all", PLACEHOLDER_CREDENTIAL) is False


def test_ac062_hash_password_never_returns_the_plaintext() -> None:
    pw = strong_password()

    hashed = hash_password(pw)

    assert hashed != pw
    assert verify_password(pw, hashed) is True
