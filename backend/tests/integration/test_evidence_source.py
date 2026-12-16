"""Integration tests for drilling down from an evidence item to its source timeline
entry (US-019).

Proves that GET /personas/{id}/evidence/{evidence_id}/source resolves a real evidence
item to its exact source timeline entry, showing its date, description and provenance
tag (AC-040), and that the endpoint rejects an unknown evidence item, an unknown
persona, and a request with no session.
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


def test_tc154_drill_down_to_source_timeline_entry_succeeds_for_a_valid_evidence_item(
    client: TestClient, auth_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona_id = "synth-hero-01"

    # The sandbox this check runs in has no ANTHROPIC_API_KEY and no network, so
    # report entry DR-SI-01's text would otherwise never be interpreted into an
    # imaging finding (AC-027/NFR-009 fallback) and no DR-SI-01 evidence item would
    # exist to drill down into. Stand in for the hosted LLM: configure the key so the
    # ingestion pipeline takes the interpret path, and replace the call itself so it
    # returns the same interpretation the precondition describes for DR-SI-01
    # (sclerosis present on the iliac side only; no erosions; no bone marrow edema),
    # without a real network call.
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-placeholder-key")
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

    summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    body = summary_response.json()

    evidence = body.get("evidenceFor", []) + body.get("evidenceAgainst", [])
    matching = [
        item
        for item in evidence
        if "DR-SI-01" in str(item.get("source", ""))
        and "sclerosis" in str(item.get("description", "")).lower()
        and "iliac" in str(item.get("description", "")).lower()
    ]
    assert matching, body
    evidence_item = matching[0]
    evidence_id = evidence_item["id"]

    response = auth_client.get(f"/personas/{persona_id}/evidence/{evidence_id}/source")

    assert response.status_code == 200, response.text
    source_body = response.json()
    assert source_body.get("id")
    assert source_body["date"] == evidence_item["date"]
    assert "sacroiliac" in source_body["description"].lower()
    assert "sclerosis" in source_body["description"].lower()
    assert "iliac" in source_body["description"].lower()
    assert source_body["provenance"] == "Record"


def test_tc155_drill_down_fails_when_the_evidence_item_does_not_exist(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)

    response = auth_client.get(
        f"/personas/{persona_id}/evidence/evidence-does-not-exist-123/source"
    )

    assert response.status_code == 404, response.text


def test_tc156_drill_down_fails_when_the_persona_does_not_exist(
    auth_client: TestClient,
) -> None:
    response = auth_client.get("/personas/persona-does-not-exist/evidence/ev-check-01/source")

    assert response.status_code == 404, response.text


def test_tc157_drill_down_fails_without_a_signed_in_session(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)

    response = client.get(f"/personas/{persona_id}/evidence/ev-radiology-DR-SI-01/source")

    assert response.status_code == 401, response.text
