"""Integration tests for case sharing by link or QR code (US-015).

Proves that a patient with a completed visit-prep summary can generate a shareable
link and QR code for their prepared case (AC-033), that sharing is rejected for an
unknown persona or an incomplete visit-prep summary, and that a clinician who redeems
a valid share link reaches the correct patient's case view with no EHR inbox or
referral-network integration involved (AC-034).
"""

import time
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30


def _poll_ingest_summary_stable(auth_client: TestClient, persona_id: str) -> dict:
    """Poll GET /personas/{id}/ingest-summary until two consecutive reads agree."""
    deadline = time.monotonic() + _POLL_TIMEOUT_SECONDS
    previous: dict | None = None
    while time.monotonic() < deadline:
        response = auth_client.get(f"/personas/{persona_id}/ingest-summary")
        assert response.status_code == 200, response.text
        current = response.json()
        if (
            previous is not None
            and current == previous
            and (current.get("recordCount") or current.get("claimCount"))
        ):
            return current
        previous = current
        time.sleep(_POLL_INTERVAL_SECONDS)
    assert previous is not None
    return previous


def _ingest_persona(auth_client: TestClient, persona_id: str) -> None:
    """Train a model (which scores the persona server-side) and ingest its bundle."""
    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    ingest_body = ingest_response.json()
    assert ingest_body["status"] == "queued"
    assert ingest_body["jobId"]

    _poll_ingest_summary_stable(auth_client, persona_id)


def _complete_full_intake(client: TestClient, auth_client: TestClient, persona_id: str) -> None:
    """Redeem a patient session and answer every symptom-pattern question, then submit."""
    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text
    assert redeem_response.json()["token"]

    answers = [
        ("morning_stiffness_duration", "More than 60 minutes"),
        ("night_pain", "Yes"),
        ("exercise_response", "Yes"),
        ("nsaid_response", "Marked relief"),
        ("alternating_buttock_pain", "Yes"),
        ("family_history", "Father has axSpA"),
        ("body_map", "Lower back and both buttocks"),
    ]
    for key, value in answers:
        answer_response = auth_client.put(
            f"/personas/{persona_id}/intake/{key}", json={"answerValue": value}
        )
        assert answer_response.status_code == 200, answer_response.text

    submit_response = auth_client.post(f"/personas/{persona_id}/intake/submit")
    assert submit_response.status_code == 200, submit_response.text


def _answer_partial_intake(client: TestClient, auth_client: TestClient, persona_id: str) -> None:
    """Redeem a patient session and answer only 4 of the 7 intake questions, no submit."""
    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text

    answers = [
        ("morning_stiffness_duration", "More than 60 minutes"),
        ("night_pain", "Yes"),
        ("exercise_response", "Yes"),
        ("nsaid_response", "Marked relief"),
    ]
    for key, value in answers:
        answer_response = auth_client.put(
            f"/personas/{persona_id}/intake/{key}", json={"answerValue": value}
        )
        assert answer_response.status_code == 200, answer_response.text


def _extract_share_token(share_url: str) -> str:
    """Pull the invite token out of a generated share link, whatever its shape."""
    parsed = urlparse(share_url)
    query = parse_qs(parsed.query)
    for key in ("token", "inviteToken", "share_token", "shareToken"):
        if query.get(key):
            return query[key][0]
    return parsed.path.rstrip("/").rsplit("/", 1)[-1]


def test_tc132_generate_share_link_and_qr_code_for_a_completed_case(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.post(f"/personas/{persona_id}/share")

    assert response.status_code == 200, response.text
    body = response.json()

    assert body["shareUrl"]
    assert body["qrPngUrl"]


def test_tc133_sharing_fails_for_a_persona_that_does_not_exist(auth_client: TestClient) -> None:
    response = auth_client.post("/personas/persona-does-not-exist/share")

    assert response.status_code == 404, response.text


def test_tc134_sharing_is_blocked_when_the_visit_prep_summary_is_not_complete(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-04"

    _answer_partial_intake(client, auth_client, persona_id)

    response = auth_client.post(f"/personas/{persona_id}/share")

    assert response.status_code == 400, response.text


def test_tc136_clinician_redeems_a_valid_share_link_and_opens_the_case_view(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    share_response = auth_client.post(f"/personas/{persona_id}/share")
    assert share_response.status_code == 200, share_response.text
    share_token = _extract_share_token(share_response.json()["shareUrl"])
    assert share_token

    redeem_response = client.post("/auth/redeem", json={"inviteToken": share_token})

    assert redeem_response.status_code == 200, redeem_response.text
    redeem_body = redeem_response.json()
    assert redeem_body["role"] == "clinician"
    assert redeem_body["personaId"] == persona_id
    tok = redeem_body["token"]
    assert tok

    case_summary_response = client.get(
        f"/personas/{persona_id}/case-summary", headers={"Authorization": f"Bearer {tok}"}
    )

    assert case_summary_response.status_code == 200, case_summary_response.text
    case_summary_body = case_summary_response.json()
    assert case_summary_body["riskTier"]
    assert "evidenceFor" in case_summary_body
    assert "evidenceAgainst" in case_summary_body
    assert "suggestedWorkup" in case_summary_body


def test_tc137_redeeming_an_invalid_share_link_is_rejected(client: TestClient) -> None:
    response = client.post("/auth/redeem", json={"inviteToken": "share-tok-invalid-0007"})

    assert response.status_code == 401, response.text
