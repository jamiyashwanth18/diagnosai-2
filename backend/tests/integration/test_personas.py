"""The persona-pick screen's list of synthetic demo personas."""

from fastapi.testclient import TestClient


def test_tc024_list_the_six_synthetic_personas_with_no_payment_fields(
    auth_client: TestClient,
) -> None:
    """Six synthetic personas synth-hero-01 through synth-hero-06 exist."""
    response = auth_client.get("/personas")

    assert response.status_code == 200, response.text
    body = response.json()

    expected_ids = {f"synth-hero-0{i}" for i in range(1, 7)}
    actual_ids = {persona["id"] for persona in body}
    assert actual_ids == expected_ids

    for persona in body:
        assert persona["isSynthetic"] is True
        assert set(persona.keys()) == {"id", "cohortCode", "displayName", "isSynthetic"}
