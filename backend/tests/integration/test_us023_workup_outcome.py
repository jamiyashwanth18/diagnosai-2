"""Integration tests for recording a post-workup outcome and adjusting the tier (US-023).

Proves that POST /personas/{id}/workup-outcome saves a negative outcome and lowers the
risk tier to reflect it (AC-046), that a plain, non-alarming patient-side update becomes
available once that outcome is recorded (AC-047), that a request missing the required
outcome value fails validation, that an unknown persona is rejected as not found, and
that a request with no bearer token is rejected as unauthenticated.
"""

import time

import pytest
from fastapi.testclient import TestClient

from app import services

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


def test_tc170_recording_a_negative_workup_outcome_lowers_the_tier(
    client: TestClient, auth_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona_id = "synth-hero-01"

    # The hosted imaging LLM is an outside service the check sandbox cannot reach: stand
    # in for it so the DR-SI-01 report ("sclerosis present on the iliac side only; no
    # erosions seen") is read as counter-evidence, which keeps the combined tier at
    # Moderate (per AC-021/AC-028) the same as the configured hosted LLM would in
    # production, matching the preconditions of TC-111/TC-140.
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-llm-key")
    monkeypatch.setattr(
        services,
        "_call_imaging_llm",
        lambda api_key, report_text: {
            "sacroiliitis": False,
            "iliac_side_only_sclerosis": True,
            "erosions_present": False,
            "bone_marrow_edema": False,
        },
    )

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    before_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert before_response.status_code == 200, before_response.text
    before_body = before_response.json()
    assert before_body["riskTier"] == "Moderate", before_body

    response = auth_client.post(
        f"/personas/{persona_id}/workup-outcome",
        json={
            "outcome": "negative",
            "details": "HLA-B27 negative; CRP normal; MRI sacroiliac joints negative",
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["saved"] is True, body
    assert body["outcome"] == "negative", body
    assert body["riskTier"] == "Low", body
    assert body["patientUpdate"], body


def test_tc171_recording_an_outcome_with_no_outcome_value_is_rejected(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-02"

    response = auth_client.post(
        f"/personas/{persona_id}/workup-outcome",
        json={"details": "Workup completed, awaiting classification"},
    )

    assert response.status_code == 422, response.text


def test_tc172_recording_an_outcome_for_an_unknown_persona_fails(
    auth_client: TestClient,
) -> None:
    response = auth_client.post(
        "/personas/persona-does-not-exist/workup-outcome",
        json={"outcome": "negative"},
    )

    assert response.status_code == 404, response.text


def test_tc174_recording_an_outcome_without_being_signed_in_is_rejected(
    client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    response = client.post(
        f"/personas/{persona_id}/workup-outcome",
        json={"outcome": "negative"},
    )

    assert response.status_code == 401, response.text
