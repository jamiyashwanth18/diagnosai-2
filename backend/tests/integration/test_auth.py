"""Sign-in, proved on the test database. Part of the scaffold's test kit.

The `auth_client` fixture (tests/conftest.py) signs in the same way, so a failure here
explains a failure in every test that uses it.
"""

import secrets
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user
from app.seed import seed


def test_a_signed_in_user_reads_their_profile(auth_client: TestClient) -> None:
    response = auth_client.get("/auth/me")

    assert response.status_code == 200
    assert response.json()["role"] == USER_ROLE


def test_without_a_token_the_profile_is_refused(client: TestClient) -> None:
    assert client.get("/auth/me").status_code == 401


def _email() -> str:
    """A new address per test: the database may already hold users the app seeded."""
    return f"kit-{uuid4().hex[:12]}@example.com"


def test_a_wrong_password_is_refused(client: TestClient, db_session: Session) -> None:
    email = _email()
    ensure_user(db_session, email=email, password=secrets.token_urlsafe(), role=USER_ROLE)

    response = client.post(
        "/auth/login", json={"email": email, "password": secrets.token_urlsafe()}
    )

    assert response.status_code == 401


def test_the_seed_makes_its_users_once(db_session: Session) -> None:
    settings = {
        "BOOTSTRAP_ADMIN_EMAIL": _email(),
        "BOOTSTRAP_ADMIN_PASSWORD": secrets.token_urlsafe(),
        "SMOKE_TEST_EMAIL": _email(),
        "SMOKE_TEST_PASSWORD": secrets.token_urlsafe(),
    }

    assert seed(db_session, settings) == 2
    assert seed(db_session, settings) == 0


def test_tc015_redeem_a_valid_clinician_invite_link(client: TestClient) -> None:
    """An unused, unexpired clinician invite token has been issued for synth-hero-02."""
    response = client.post("/auth/redeem", json={"inviteToken": "inv-tok-7F3K9Q"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["role"] == "clinician"
    assert body["personaId"] == "synth-hero-02"
    assert body["token"]
    assert body["expiresAt"]


def test_tc016_redeem_a_valid_patient_invite_link(client: TestClient) -> None:
    """An unused, unexpired patient invite token has been issued for synth-hero-04."""
    response = client.post("/auth/redeem", json={"inviteToken": "inv-tok-9X2M1Z"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["role"] == "patient"
    assert body["personaId"] == "synth-hero-04"
    assert body["token"]
    assert body["expiresAt"]


def test_tc017_reject_an_expired_invite_link(client: TestClient) -> None:
    """Invite token inv-tok-EXPIRED01 was issued for synth-hero-01 but expired on 1 Dec 2026."""
    response = client.post("/auth/redeem", json={"inviteToken": "inv-tok-EXPIRED01"})

    assert response.status_code == 400, response.text


def test_tc018_reject_a_redeem_request_with_no_identifying_field(client: TestClient) -> None:
    response = client.post("/auth/redeem", json={})

    assert response.status_code == 422, response.text


def test_tc022_reject_reuse_of_an_already_redeemed_invite_token(client: TestClient) -> None:
    """An unused, unexpired clinician invite token has been issued for synth-hero-01."""
    first = client.post("/auth/redeem", json={"inviteToken": "inv-tok-4R8P2Y"})

    assert first.status_code == 200, first.text
    body = first.json()
    assert body["role"] == "clinician"
    assert body["personaId"] == "synth-hero-01"
    assert body["token"]
    assert body["expiresAt"]

    second = client.post("/auth/redeem", json={"inviteToken": "inv-tok-4R8P2Y"})

    assert second.status_code == 400, second.text


def test_tc025_redeem_a_persona_pick_as_patient(client: TestClient) -> None:
    response = client.post("/auth/redeem", json={"personaId": "synth-hero-03", "role": "patient"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["role"] == "patient"
    assert body["personaId"] == "synth-hero-03"
    assert body["token"]
    assert body["expiresAt"]


def test_tc026_redeem_a_persona_pick_as_clinician(client: TestClient) -> None:
    response = client.post("/auth/redeem", json={"personaId": "synth-hero-05", "role": "clinician"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["role"] == "clinician"
    assert body["personaId"] == "synth-hero-05"
    assert body["token"]
    assert body["expiresAt"]


def test_tc027_reject_a_persona_pick_with_an_unknown_persona_id(client: TestClient) -> None:
    response = client.post("/auth/redeem", json={"personaId": "synth-hero-99", "role": "patient"})

    assert response.status_code == 422, response.text


def test_tc030_no_payment_fields_in_session_response(client: TestClient) -> None:
    response = client.post("/auth/redeem", json={"personaId": "synth-hero-01", "role": "patient"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body.keys()) == {"token", "role", "personaId", "expiresAt"}
