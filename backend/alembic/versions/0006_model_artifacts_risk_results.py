"""Model artifacts (AC-018) and the per-persona risk results their scoring produces
(AC-019).

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "model_artifacts",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("version", sa.String(50), nullable=False),
        sa.Column("dataset_version", sa.String(50), nullable=False),
        sa.Column("feature_count", sa.Integer(), nullable=False),
        sa.Column("artifact_blob", sa.LargeBinary(), nullable=False),
        sa.Column("trained_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "risk_results",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("persona_id", sa.String(64), sa.ForeignKey("personas.id"), nullable=False),
        sa.Column(
            "model_artifact_id",
            sa.String(36),
            sa.ForeignKey("model_artifacts.id"),
            nullable=False,
        ),
        sa.Column("model_score", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("risk_results")
    op.drop_table("model_artifacts")
