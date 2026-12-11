"""Integration tests for persona ingestion (US-001).

Proves that POST /personas/{id}/ingest enqueues the ingest-score pipeline and that
GET /personas/{id}/ingest-summary reports accurate counts by resource type, skipped
unsupported resources, and record counts once the job completes.
"""

import time

from fastapi.testclient import TestClient

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30


def _poll_ingest_summary(auth_client: TestClient, persona_id: str) -> dict:
    """Poll GET /personas/{id}/ingest-summary until it shows populated resource counts."""
    deadline = time.monotonic() + _POLL_TIMEOUT_SECONDS
    last_body: dict = {}
    while time.monotonic() < deadline:
        response = auth_client.get(f"/personas/{persona_id}/ingest-summary")
        assert response.status_code == 200, response.text
        last_body = response.json()
        if last_body.get("byResourceType"):
            return last_body
        time.sleep(_POLL_INTERVAL_SECONDS)
    return last_body


def test_tc001_ingest_a_full_synthetic_bundle_and_get_counts_by_resource_type(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")

    assert ingest_response.status_code == 200, ingest_response.text
    ingest_body = ingest_response.json()
    assert ingest_body["status"] == "queued"
    assert ingest_body["jobId"]

    summary = _poll_ingest_summary(auth_client, persona_id)

    assert summary["byResourceType"] == {
        "Patient": 1,
        "Encounter": 3,
        "Condition": 2,
        "Observation": 5,
        "MedicationRequest": 2,
        "Procedure": 1,
        "DiagnosticReport": 2,
        "ClinicalNote": 4,
    }
    assert summary["skipped"] == []
    assert summary["recordCount"] == sum(summary["byResourceType"].values())


def test_tc003_ingest_fails_for_a_persona_that_does_not_exist(
    auth_client: TestClient,
) -> None:
    response = auth_client.post("/personas/persona-does-not-exist/ingest")

    assert response.status_code == 404


def test_tc004_unsupported_resource_type_is_skipped_without_aborting_the_load(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-02"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")

    assert ingest_response.status_code == 200, ingest_response.text
    ingest_body = ingest_response.json()
    assert ingest_body["status"] == "queued"
    assert ingest_body["jobId"]

    summary = _poll_ingest_summary(auth_client, persona_id)

    assert summary["byResourceType"] == {
        "Patient": 1,
        "Encounter": 2,
        "Condition": 1,
        "Observation": 3,
    }
    assert summary["skipped"] == [{"resourceType": "FamilyMemberHistory", "count": 2}]
    assert summary["recordCount"] == sum(summary["byResourceType"].values())
