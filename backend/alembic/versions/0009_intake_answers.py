"""Adds the intake_answers table (AC-012, AC-013).

One row per persona per answered symptom intake question, so the patient's saved
answers are retained across visits and the first unanswered question can be found to
resume at.

Revision ID: 0009
Revises: 0008
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "intake_answers",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "persona_id",
            sa.String(length=64),
            sa.ForeignKey("personas.id"),
            nullable=False,
        ),
        sa.Column("question_key", sa.String(length=100), nullable=False),
        sa.Column("answer_value", sa.String(length=1000), nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_intake_answers_persona_question",
        "intake_answers",
        ["persona_id", "question_key"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_intake_answers_persona_question", table_name="intake_answers")
    op.drop_table("intake_answers")
