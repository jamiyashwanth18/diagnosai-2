"""Integration tests for evidence sourcing on the case summary (US-010).

Proves that GET /personas/{id}/case-summary lists evidence for and against axSpA with
each item naming a dated source timeline entry (AC-022), and that the one-click
drill-down at GET /personas/{id}/evidence/{evidence_id}/source returns the exact source
timeline entry an evidence item names, rejecting an unknown persona or evidence item.
"""

import time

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


def test_tc124_case_summary_lists_evidence_for_and_against_with_source_and_date(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body.get("riskTier")

    evidence_for = body.get("evidenceFor", [])
    evidence_against = body.get("evidenceAgainst", [])
    assert evidence_for, body
    assert evidence_against, body

    for item in evidence_for + evidence_against:
        assert item.get("date"), item
        assert item.get("source"), item


def test_tc125_evidence_item_drill_down_matches_its_named_source_entry(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    evidence_for = summary_response.json().get("evidenceFor", [])
    assert evidence_for, summary_response.text

    first_item = evidence_for[0]
    assert first_item.get("id")
    assert first_item.get("date")
    assert first_item.get("source")
    evidence_id = first_item["id"]

    source_response = auth_client.get(f"/personas/{persona_id}/evidence/{evidence_id}/source")

    assert source_response.status_code == 200, source_response.text
    source_body = source_response.json()
    assert source_body["date"] == first_item["date"]
    assert source_body["description"] == first_item["source"]


def test_tc126_case_summary_for_a_persona_that_does_not_exist_is_rejected(
    auth_client: TestClient,
) -> None:
    response = auth_client.get("/personas/persona-does-not-exist/case-summary")

    assert response.status_code == 404


def test_tc128_case_summary_for_an_ingested_but_not_yet_scored_persona_is_rejected(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-06"

    _complete_full_intake(client, auth_client, persona_id)

    # A model has been trained (infrastructure precondition for ingest to be accepted
    # at all, AC-019), but synth-hero-06 itself has not yet been scored: the ingest job
    # is only just enqueued, with no poll for it to settle, so the case summary must
    # reject the request rather than return a tier or evidence lists.
    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 400, response.text
    body = response.json()
    assert "scored" in str(body.get("detail", "")).lower(), body
    assert "riskTier" not in body
    assert "evidenceFor" not in body
    assert "evidenceAgainst" not in body


def test_tc130_drill_down_into_a_non_existent_evidence_item_is_rejected(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)

    response = auth_client.get(
        f"/personas/{persona_id}/evidence/evidence-does-not-exist-123/source"
    )

    assert response.status_code == 404
