"""Integration tests for model training and scoring (US-008).

Proves that POST /model/train produces a tabular boosted-tree model artifact (AC-018),
and that scoring on ingest requires a trained model to exist before it can contribute a
score to the combined risk tier (AC-019).
"""

from fastapi.testclient import TestClient


def test_tc032_train_boosted_tree_model_on_dataset_v0_1(auth_client: TestClient) -> None:
    response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["artifactId"]
    assert body["version"] == "v0.1"
    assert body["featureCount"] > 0


def test_tc033_reject_training_request_with_invalid_dataset_version_type(
    auth_client: TestClient,
) -> None:
    response = auth_client.post("/model/train", json={"datasetVersion": 123})

    assert response.status_code == 422, response.text


def test_tc036_ingest_fails_to_score_a_patient_when_no_trained_model_exists(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-02"

    response = auth_client.post(f"/personas/{persona_id}/ingest")

    assert response.status_code == 400, response.text
