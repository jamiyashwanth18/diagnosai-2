"""Integration tests for claims ingestion and summary counts (US-002).

Proves that POST /personas/{id}/ingest also loads a persona's supplied claims file
alongside its FHIR bundle, that GET /personas/{id}/ingest-summary confirms the loaded
claim count, skips a malformed claim line instead of storing it, and counts
record-sourced and claim-sourced entries separately.
"""

import time

from fastapi.testclient import TestClient

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30


def _poll_until_stable(auth_client: TestClient, persona_id: str) -> dict:
    """Poll GET /personas/{id}/ingest-summary until two consecutive reads agree.

    The job runs asynchronously, so the counts climb as it works through the bundle
    and the claims file; once they stop changing between two polls, the job has
    finished.
    """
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


def test_tc009_malformed_claim_line_is_skipped_and_excluded_from_the_confirmed_count(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-05"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")

    assert ingest_response.status_code == 200, ingest_response.text
    ingest_body = ingest_response.json()
    assert ingest_body["status"] == "queued"
    assert ingest_body["jobId"]

    summary = _poll_until_stable(auth_client, persona_id)

    assert summary["claimCount"] == 8
    assert any(
        "claim" in item["resourceType"].lower() and item["count"] == 1
        for item in summary["skipped"]
    ), summary["skipped"]

    # The skipped malformed line is still reported on a repeat summary call.
    repeat = auth_client.get(f"/personas/{persona_id}/ingest-summary")
    assert repeat.status_code == 200, repeat.text
    repeat_body = repeat.json()
    assert repeat_body["claimCount"] == 8
    assert any(
        "claim" in item["resourceType"].lower() and item["count"] == 1
        for item in repeat_body["skipped"]
    ), repeat_body["skipped"]


def test_tc010_loading_an_unknown_persona_fails(auth_client: TestClient) -> None:
    response = auth_client.post("/personas/synth-hero-99/ingest")

    assert response.status_code == 404


def test_tc012_record_sourced_and_claim_sourced_entries_are_counted_separately(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-03"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")

    assert ingest_response.status_code == 200, ingest_response.text
    ingest_body = ingest_response.json()
    assert ingest_body["status"] == "queued"
    assert ingest_body["jobId"]

    summary = _poll_until_stable(auth_client, persona_id)

    assert summary["recordCount"] == 20
    assert summary["claimCount"] == 10

    # A repeat call still returns both counts, unchanged.
    repeat = auth_client.get(f"/personas/{persona_id}/ingest-summary")
    assert repeat.status_code == 200, repeat.text
    repeat_body = repeat.json()
    assert repeat_body["recordCount"] == 20
    assert repeat_body["claimCount"] == 10


def test_tc013_ingestion_summary_for_an_unknown_persona_fails(auth_client: TestClient) -> None:
    response = auth_client.get("/personas/synth-hero-98/ingest-summary")

    assert response.status_code == 404
