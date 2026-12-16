"""Integration tests for the Insufficient history state (US-011).

Proves that a persona whose reachable history is too short or sparse to score
confidently (synth-hero-06, 10 months of records, intake not completed) is scored
Insufficient history and never Low (AC-024), and that its case summary carries a
clear 'what we need' list naming concrete missing items such as completing the
intake and supplying older records (AC-025).
"""

import time

from fastapi.testclient import TestClient

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30

_PERSONA_ID = "synth-hero-06"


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


def test_tc120_sparse_history_persona_returns_insufficient_history_tier_and_what_we_need_list(
    auth_client: TestClient,
) -> None:
    _ingest_persona(auth_client, _PERSONA_ID)

    response = auth_client.get(f"/personas/{_PERSONA_ID}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    assert body["riskTier"] == "Insufficient history", body
    assert body["riskTier"] != "Low", body

    what_we_need = body.get("whatWeNeed", [])
    assert what_we_need, body
    lowered = [item.lower() for item in what_we_need]
    assert any("intake" in item for item in lowered), what_we_need
    assert any("record" in item or "history" in item for item in lowered), what_we_need

    # Post-condition: a repeat call still shows Insufficient history with the same list.
    repeat = auth_client.get(f"/personas/{_PERSONA_ID}/case-summary")
    assert repeat.status_code == 200, repeat.text
    repeat_body = repeat.json()
    assert repeat_body["riskTier"] == "Insufficient history", repeat_body
    assert repeat_body.get("whatWeNeed", []) == what_we_need


def test_tc122_insufficient_history_personas_case_summary_names_concrete_what_we_need_items(
    auth_client: TestClient,
) -> None:
    _ingest_persona(auth_client, _PERSONA_ID)

    response = auth_client.get(f"/personas/{_PERSONA_ID}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    what_we_need = body.get("whatWeNeed", [])
    lowered = [item.lower() for item in what_we_need]

    intake_items = [item for item in lowered if "intake" in item]
    older_records_items = [
        item for item in lowered if "record" in item or "history" in item or "january" in item
    ]
    assert intake_items, what_we_need
    assert older_records_items, what_we_need
    assert len(what_we_need) >= 2, what_we_need

    # Post-condition: a repeat call returns the same concrete items unchanged.
    repeat = auth_client.get(f"/personas/{_PERSONA_ID}/case-summary")
    assert repeat.status_code == 200, repeat.text
    assert repeat.json().get("whatWeNeed", []) == what_we_need
