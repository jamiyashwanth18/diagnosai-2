"""Integration tests for US-013 (axSpA condition logic kept as configuration).

These exercise the existing GET /personas/{id}/case-summary and
POST/GET ingestion endpoints to evidence that the tier and ASAS/SPARTAN criteria
returned are axSpA-specific and driven by configured thresholds, and that no
generic multi-condition selector is required anywhere in the contract (AC-029,
AC-030). Full structural separation of the condition configuration from the
ingestion, timeline and UI code is confirmed by code/config inspection, not by
these API tests.
"""

import time

from fastapi.testclient import TestClient

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30

_OTHER_DISEASE_TERMS = (
    "rheumatoid arthritis",
    "psoriatic arthritis",
    "lupus",
    "fibromyalgia",
    "osteoarthritis",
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


def _find_criterion(criteria: list[dict], keyword: str) -> dict:
    """The one criterion whose key or label contains the keyword, case-insensitive."""
    matches = [
        criterion
        for criterion in criteria
        if keyword.lower() in f"{criterion.get('key', '')} {criterion.get('label', '')}".lower()
    ]
    assert len(matches) == 1, (keyword, criteria)
    return matches[0]


def test_tc080_case_summary_returns_axspa_specific_tier_and_criteria(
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

    _poll_ingest_summary_stable(auth_client, persona_id)

    summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    body = summary_response.json()

    assert body["riskTier"] == "high"

    criteria = body["criteria"]
    assert criteria

    back_pain_criterion = _find_criterion(criteria, "back pain")
    assert back_pain_criterion["met"] is True

    hla_criterion = _find_criterion(criteria, "HLA-B27")
    assert hla_criterion["met"] is True

    nsaid_criterion = _find_criterion(criteria, "NSAID")
    assert nsaid_criterion["met"] is True

    family_history_criterion = _find_criterion(criteria, "family history")
    assert family_history_criterion["met"] is True

    imaging_criterion = _find_criterion(criteria, "imaging")
    assert imaging_criterion["met"] is False

    for criterion in criteria:
        text = f"{criterion.get('key', '')} {criterion.get('label', '')}".lower()
        for other_disease in _OTHER_DISEASE_TERMS:
            assert other_disease not in text, criterion

    # Post-condition: the stored data is unchanged by these read calls.
    repeat_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat_response.status_code == 200, repeat_response.text
    repeat_body = repeat_response.json()
    assert repeat_body["riskTier"] == "high"
    assert repeat_body["criteria"] == criteria


def test_tc082_no_condition_type_parameter_is_required(auth_client: TestClient) -> None:
    persona_id = "synth-hero-01"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    ingest_body = ingest_response.json()
    assert ingest_body["status"] == "queued"
    assert ingest_body["jobId"]
    assert "conditionId" not in ingest_body
    assert "diseaseType" not in ingest_body

    summary = _poll_ingest_summary_stable(auth_client, persona_id)
    assert "conditionId" not in summary
    assert "diseaseType" not in summary
    assert "conditionType" not in summary
    assert all(
        "condition" not in resource_type.lower() and "disease" not in resource_type.lower()
        for resource_type in summary["byResourceType"]
    ), summary["byResourceType"]

    case_summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert case_summary_response.status_code == 200, case_summary_response.text
    case_summary_body = case_summary_response.json()

    assert case_summary_body["riskTier"]
    assert "conditionId" not in case_summary_body
    assert "diseaseType" not in case_summary_body
    for criterion in case_summary_body["criteria"]:
        assert "conditionId" not in criterion
        assert "diseaseType" not in criterion
