"""Integration tests for the combined risk tier on the case summary (US-009).

Proves that GET /personas/{id}/case-summary returns a single combined risk tier merging
the rules engine result and the model score (AC-020), and that a look-alike patient whose
rules fire positive but whose counter-evidence weighs against axSpA never gets a High
tier, with that counter-evidence listed (AC-021).
"""

import time

from fastapi.testclient import TestClient

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30

_ALLOWED_TIERS = ("High", "Moderate", "Low", "Insufficient history")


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
    """Train a model and ingest the persona's bundle, waiting for the job to settle."""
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


def test_tc106_combined_tier_shown_for_patient_with_rules_result_and_model_score(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-03"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    assert isinstance(body["riskTier"], str), body
    assert body["riskTier"] in _ALLOWED_TIERS, body
    assert "rulesScore" not in body, body
    assert "modelScore" not in body, body


def test_tc108_insufficient_history_tier_shown_when_intake_and_data_incomplete(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-04"

    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text
    assert redeem_response.json()["token"]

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

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["riskTier"] == "Insufficient history", body


def test_tc110_case_summary_request_for_persona_that_does_not_exist_is_rejected(
    auth_client: TestClient,
) -> None:
    response = auth_client.get("/personas/synth-hero-99/case-summary")

    assert response.status_code == 404


def test_tc111_look_alike_patient_with_imaging_counter_evidence_does_not_get_high_tier(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    assert body["riskTier"] in ("Moderate", "Low", "Insufficient history"), body

    evidence_against = body.get("evidenceAgainst", [])
    matching = [
        item
        for item in evidence_against
        if "DR-SI-01" in str(item.get("source", ""))
        and "sclerosis" in str(item.get("description", "")).lower()
        and "iliac" in str(item.get("description", "")).lower()
        and "erosion" in str(item.get("description", "")).lower()
    ]
    assert matching, body
