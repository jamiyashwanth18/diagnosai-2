"""Integration tests for US-013 (axSpA condition logic kept as separate configuration).

Proves that the axSpA criteria, signal codes and tier thresholds surface only on the
case-summary endpoint, never on the generic ingestion-summary or timeline endpoints
(AC-029), and that the case-summary endpoint returns the axSpA results directly with no
condition-selection step, confirming no generic multi-condition framework is needed for
the PoC (AC-030).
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


def test_tc090_axspa_criteria_and_tiers_show_only_on_case_summary_not_ingestion_or_timeline(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    # GET /personas/{id}/ingest-summary: counts by resource type, skipped entries,
    # recordCount and claimCount only -- no risk tier, score or axSpA criteria fields.
    ingest_summary_response = auth_client.get(f"/personas/{persona_id}/ingest-summary")
    assert ingest_summary_response.status_code == 200, ingest_summary_response.text
    ingest_summary_body = ingest_summary_response.json()
    assert set(ingest_summary_body.keys()) <= {
        "byResourceType",
        "skipped",
        "recordCount",
        "claimCount",
    }
    assert ingest_summary_body.get("byResourceType")
    ingest_summary_text = json.dumps(ingest_summary_body).lower()
    for forbidden in _FORBIDDEN_RISK_TERMS:
        assert forbidden not in ingest_summary_text, ingest_summary_text

    # GET /personas/{id}/timeline: only date, description, provenance and gap flag per
    # entry -- no risk tier, score or axSpA criteria fields anywhere in the response.
    timeline_response = auth_client.get(f"/personas/{persona_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    timeline_body = timeline_response.json()
    assert set(timeline_body.keys()) == {"entries"}
    entries = timeline_body["entries"]
    assert entries
    allowed_entry_fields = {"date", "description", "provenance", "isGap"}
    for entry in entries:
        assert set(entry.keys()) <= allowed_entry_fields, entry
    timeline_text = json.dumps(timeline_body).lower()
    for forbidden in _FORBIDDEN_RISK_TERMS:
        assert forbidden not in timeline_text, timeline_text

    # GET /personas/{id}/case-summary: the axSpA-specific information -- risk tier,
    # evidence for and against, and ASAS/SPARTAN criteria met and missing.
    case_summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert case_summary_response.status_code == 200, case_summary_response.text
    case_summary_body = case_summary_response.json()
    assert case_summary_body.get("riskTier"), case_summary_body
    assert case_summary_body.get("evidenceFor") or case_summary_body.get("evidenceAgainst"), (
        case_summary_body
    )
    criteria = case_summary_body.get("criteria")
    assert criteria, case_summary_body
    for criterion in criteria:
        assert criterion["status"] in ("met", "missing"), criterion


def test_tc092_case_summary_returns_axspa_results_directly_with_no_condition_selection(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    # The axSpA tier, criteria and evidence come back directly, with no field or step
    # asking which condition is in play: no generic multi-condition framework is needed.
    assert body.get("riskTier"), body
    assert body.get("criteria"), body
    assert body.get("evidenceFor") or body.get("evidenceAgainst"), body
    for key in body:
        assert "condition" not in key.lower(), body
