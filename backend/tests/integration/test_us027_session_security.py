"""Session security: expiry, logout and password-hash non-exposure (US-027)."""

from fastapi.testclient import TestClient


def test_tc046_expired_session_rejected_then_persona_pick_restores_access(
    client: TestClient,
) -> None:
    """An already-expired session token exists for persona synth-hero-01 (expired-token-hero01)."""
    expired = client.get("/personas", headers={"Authorization": "Bearer expired-token-hero01"})
    assert expired.status_code == 401, expired.text

    redeemed = client.post("/auth/redeem", json={"personaId": "synth-hero-01", "role": "patient"})
    assert redeemed.status_code == 200, redeemed.text
    body = redeemed.json()
    assert body["role"] == "patient"
    assert body["personaId"] == "synth-hero-01"
    assert body["token"]
    assert body["expiresAt"]

    active = client.get("/personas", headers={"Authorization": f"Bearer {body['token']}"})
    assert active.status_code == 200, active.text
    personas = active.json()
    assert isinstance(personas, list)
    assert len(personas) > 0


def test_tc048_signing_out_revokes_session_and_blocks_protected_access(
    client: TestClient,
) -> None:
    """A signed-in session exists for persona synth-hero-02 with role clinician."""
    redeemed = client.post("/auth/redeem", json={"personaId": "synth-hero-02", "role": "clinician"})
    assert redeemed.status_code == 200, redeemed.text
    token = redeemed.json()["token"]
    assert token

    headers = {"Authorization": f"Bearer {token}"}

    working = client.get("/personas", headers=headers)
    assert working.status_code == 200, working.text

    logout = client.post("/auth/logout", headers=headers)
    assert logout.status_code == 200, logout.text
    assert logout.json()["revoked"] is True

    blocked = client.get("/personas", headers=headers)
    assert blocked.status_code == 401, blocked.text


def test_tc050_stored_account_password_never_exposed_as_plaintext(
    client: TestClient,
) -> None:
    """A seeded account clinician-901 has a password stored only as a hash (from
    'Tmp#2026Pass!'), and a valid invite token invite-clinician-901."""
    response = client.post("/auth/redeem", json={"inviteToken": "invite-clinician-901"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["role"] == "clinician"
    assert body["personaId"]
    assert body["token"]
    assert body["expiresAt"]
    assert set(body.keys()) == {"token", "role", "personaId", "expiresAt"}

    assert "password" not in response.text.lower()
    assert "Tmp#2026Pass!" not in response.text


def test_tc051_account_with_no_password_yet_never_exposes_a_real_credential(
    client: TestClient,
) -> None:
    """A seeded account clinician-902 has never had a password set (stored placeholder
    '<set-at-first-login>'), and a valid invite token invite-clinician-902."""
    response = client.post("/auth/redeem", json={"inviteToken": "invite-clinician-902"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["role"] == "clinician"
    assert body["personaId"]
    assert body["token"]
    assert body["expiresAt"]
    assert set(body.keys()) == {"token", "role", "personaId", "expiresAt"}

    assert "password" not in response.text.lower()
    assert "<set-at-first-login>" not in response.text
