"""Integration tests for the suggested workup on the case summary (US-021).

Proves that GET /personas/{id}/case-summary returns a suggested workup list with
reasoning for each item for a scored patient who is not in the Insufficient history
state (AC-042), that an unknown persona is rejected with 404, that a patient in the
Insufficient history state gets no meaningful suggested workup, and that every
suggested workup item is advisory only, carrying no ordering, scheduling or billing
data (AC-043).
"""

import time

import pytest
from fastapi.testclient import TestClient

from app import services

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30

_ACTION_KEYWORDS = (
    "order",
    "schedul",
    "appointment",
    "bill",
    "payment",
    "invoice",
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


def test_tc163_case_summary_returns_suggested_workup_with_reasoning_for_a_scored_patient(
    client: TestClient, auth_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona_id = "synth-hero-01"

    # The hosted imaging LLM is an outside service: stand in for it so the DR-SI-01
    # report ("sclerosis present on the iliac side only; no erosions seen") is read as
    # counter-evidence, which downgrades the combined tier below High to Moderate per
    # AC-021, the same as the configured hosted LLM would in production.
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

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    assert body.get("riskTier") == "Moderate", body

    suggested_workup = body.get("suggestedWorkup", [])
    assert len(suggested_workup) > 1, suggested_workup
    for item in suggested_workup:
        assert item.get("item"), item
        assert item.get("reasoning"), item


def test_tc164_case_summary_for_a_persona_that_does_not_exist_is_rejected(
    auth_client: TestClient,
) -> None:
    response = auth_client.get("/personas/persona-does-not-exist/case-summary")

    assert response.status_code == 404, response.text


def test_tc165_case_summary_for_an_insufficient_history_patient_does_not_present_a_suggested_workup(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-06"

    _ingest_persona(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    assert body.get("riskTier") == "Insufficient history", body
    assert body.get("suggestedWorkup", []) == [], body


def test_tc168_suggested_workup_items_carry_only_descriptive_reasoning_no_action_data(
    client: TestClient, auth_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona_id = "synth-hero-03"

    # Stand in for the hosted imaging LLM (an outside service the check sandbox cannot
    # reach) so this persona is scored the same way it would be in production, rather
    # than through the no-key fallback.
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

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    suggested_workup = body.get("suggestedWorkup", [])
    assert suggested_workup, body

    for item in suggested_workup:
        assert set(item.keys()) == {"item", "reasoning"}, item
        assert item.get("item"), item
        assert item.get("reasoning"), item
        combined = f"{item['item']} {item['reasoning']}".lower()
        for keyword in _ACTION_KEYWORDS:
            assert keyword not in combined, item
