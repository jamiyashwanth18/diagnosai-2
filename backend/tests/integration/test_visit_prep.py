"""Integration tests for the patient visit-prep summary (US-014).

Proves that GET /personas/{id}/visit-prep returns a plain-language timeline story, the
patterns worth raising and the questions to ask the clinician (AC-031), and that no risk
tier, risk score or named likely disease ever appears anywhere in the response, even for
a persona that has been scored server-side (AC-032, NFR-006).
"""

import json
import time

from fastapi.testclient import TestClient

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30

_FORBIDDEN_RISK_TERMS = (
    "risktier",
    "risk tier",
    "riskscore",
    "risk score",
    "asas",
    "spartan",
    "criterion",
    "criteria",
    "evidencefor",
    "evidenceagainst",
    "evidence for",
    "evidence against",
    "ankylosing spondylitis",
    "spondyloarthritis",
)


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


def _assert_no_risk_or_disease_leak(body: dict) -> None:
    text = json.dumps(body).lower()
    for forbidden in _FORBIDDEN_RISK_TERMS:
        assert forbidden not in text, text


def test_tc113_visit_prep_returns_plain_language_story_patterns_and_questions(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/visit-prep")

    assert response.status_code == 200, response.text
    body = response.json()

    assert isinstance(body["timelineStory"], str)
    assert body["timelineStory"].strip()
    assert body["patternsToRaise"]
    assert body["questionsToAsk"]

    _assert_no_risk_or_disease_leak(body)


def test_tc114_visit_prep_for_unknown_persona_is_rejected(auth_client: TestClient) -> None:
    response = auth_client.get("/personas/does-not-exist-99/visit-prep")

    assert response.status_code == 404, response.text


def test_tc115_visit_prep_without_a_session_token_is_rejected(client: TestClient) -> None:
    response = client.get("/personas/synth-hero-01/visit-prep")

    assert response.status_code == 401, response.text


def test_tc116_visit_prep_rejected_when_intake_is_not_yet_completed(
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

    response = auth_client.get(f"/personas/{persona_id}/visit-prep")

    assert response.status_code == 400, response.text


def test_tc118_visit_prep_never_leaks_risk_tier_score_or_disease_for_a_scored_persona(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    # synth-hero-01 has been scored server-side by the training/ingest above (as in
    # TC-058); the internal score and tier must never surface through this endpoint.
    case_summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert case_summary_response.status_code == 200, case_summary_response.text
    assert case_summary_response.json().get("riskTier"), case_summary_response.text

    response = auth_client.get(f"/personas/{persona_id}/visit-prep")

    assert response.status_code == 200, response.text
    body = response.json()

    _assert_no_risk_or_disease_leak(body)
