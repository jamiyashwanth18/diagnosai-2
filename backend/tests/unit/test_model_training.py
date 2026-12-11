"""Unit tests for model training (app/services.py, AC-018)."""

from sqlalchemy.orm import Session

from app import services
from app.models import ModelArtifact


def test_ac018_trains_a_boosted_tree_model_and_produces_an_artifact(db_session: Session) -> None:
    response = services.train_model(db_session, "v0.1")

    assert response.version == "v0.1"
    assert response.feature_count > 0
    assert response.artifact_id

    artifact = db_session.get(ModelArtifact, response.artifact_id)
    assert artifact is not None
    assert artifact.dataset_version == "v0.1"
    assert artifact.feature_count == response.feature_count
    assert artifact.artifact_blob


def test_ac018_uses_tabular_features_only(db_session: Session) -> None:
    response = services.train_model(db_session, "v0.1")

    assert response.feature_count == len(services.FEATURE_COLUMNS)


def test_ac018_each_training_run_produces_its_own_artifact(db_session: Session) -> None:
    first = services.train_model(db_session, "v0.1")
    second = services.train_model(db_session, "v0.1")

    assert first.artifact_id != second.artifact_id
