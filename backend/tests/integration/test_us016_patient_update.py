"""Integration tests for the patient-facing post-workup update (US-016).

Proves that GET /personas/{id}/patient-update returns a plain-language, non-alarming
update with no risk score once a clinician has recorded a post-workup outcome
(AC-035), that a request for an unknown persona is rejected as not found, and that a
request with no bearer token is rejected as unauthenticated.
"""

import time

import pytest
from fastapi.testclient import TestClient

from app import services

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30

# Fields that must never appear in a patient-facing update (NFR-006): risk tiers and
# the disease name the clinician side may consider.
_FORBIDDEN_TERMS = [
    "High",
    "Moderate",
    "Low",
    "Insufficient history",
    "axSpA",
    "ankylosing spondylitis",
]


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


def _set_up_negative_outcome(
    client: TestClient, auth_client: TestClient, monkeypatch: pytest.MonkeyPatch, persona_id: str
) -> dict:
    """Ingest, complete intake and record a negative workup outcome for a persona.

    The hosted imaging LLM is an outside service the check sandbox cannot reach: stand
    in for it so the DR-SI-01 report ("sclerosis present on the iliac side only; no
    erosions seen") is read as counter-evidence, which keeps the combined tier at
    Moderate before the outcome is recorded, matching TC-170's set-up.
    """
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

    outcome_response = auth_client.post(
        f"/personas/{persona_id}/workup-outcome",
        json={
            "outcome": "negative",
            "details": "HLA-B27 negative; CRP normal; MRI sacroiliac joints negative",
        },
    )
    assert outcome_response.status_code == 200, outcome_response.text
    return outcome_response.json()


def test_tc189_patient_update_available_after_negative_outcome_recorded(
    client: TestClient, auth_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona_id = "synth-hero-01"
    _set_up_negative_outcome(client, auth_client, monkeypatch, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/patient-update")

    assert response.status_code == 200, response.text
    body = response.json()
    update_text = body["updateText"]
    assert update_text
    for term in _FORBIDDEN_TERMS:
        assert term not in update_text, update_text


def test_tc190_patient_update_for_unknown_persona_returns_404(auth_client: TestClient) -> None:
    response = auth_client.get("/personas/persona-does-not-exist/patient-update")

    assert response.status_code == 404, response.text


def test_tc191_patient_update_without_session_is_rejected(
    client: TestClient, auth_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona_id = "synth-hero-01"
    _set_up_negative_outcome(client, auth_client, monkeypatch, persona_id)

    response = client.get(f"/personas/{persona_id}/patient-update")

    assert response.status_code == 401, response.text


def test_tc175_patient_update_reflects_recorded_negative_outcome(
    client: TestClient, auth_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona_id = "synth-hero-01"
    outcome_body = _set_up_negative_outcome(client, auth_client, monkeypatch, persona_id)
    assert outcome_body["riskTier"] == "Low", outcome_body

    response = auth_client.get(f"/personas/{persona_id}/patient-update")

    assert response.status_code == 200, response.text
    update_text = response.json()["updateText"]
    assert update_text
    for term in _FORBIDDEN_TERMS:
        assert term not in update_text, update_text


def test_tc176_patient_update_for_unknown_persona_fails(auth_client: TestClient) -> None:
    response = auth_client.get("/personas/persona-does-not-exist/patient-update")

    assert response.status_code == 404, response.text


def test_tc178_viewing_patient_update_without_sign_in_is_rejected(client: TestClient) -> None:
    persona_id = "synth-hero-01"

    response = client.get(f"/personas/{persona_id}/patient-update")

    assert response.status_code == 401, response.text


def test_tc211_negative_outcome_lowers_tier_and_produces_non_alarming_update(
    client: TestClient, auth_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona_id = "synth-hero-01"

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
    assert before_response.json()["riskTier"] == "Moderate", before_response.json()

    outcome_response = auth_client.post(
        f"/personas/{persona_id}/workup-outcome",
        json={
            "outcome": "negative",
            "details": "HLA-B27 negative; CRP normal; MRI sacroiliac joints negative",
        },
    )
    assert outcome_response.status_code == 200, outcome_response.text
    outcome_body = outcome_response.json()
    assert outcome_body["saved"] is True, outcome_body
    assert outcome_body["riskTier"] == "Low", outcome_body

    update_response = auth_client.get(f"/personas/{persona_id}/patient-update")

    assert update_response.status_code == 200, update_response.text
    update_text = update_response.json()["updateText"]
    assert update_text
    for term in _FORBIDDEN_TERMS:
        assert term not in update_text, update_text
