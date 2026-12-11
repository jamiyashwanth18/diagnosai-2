"""Invites and sessions for invite redeem and persona pick, and the persona-pick
screen's fields (cohort_code, display_name, is_synthetic) added to the personas table
migration 0002 created for FHIR ingestion.

synth-hero-01 and synth-hero-02 already exist (seeded by 0002, each with a bundle
file); this migration fills in their pick-screen fields and adds synth-hero-03..06,
which have no bundle to ingest.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | None = None
depends_on: str | None = None

# cohort_code and display_name are flavor text for the persona-pick screen; the ids are
# the ones the API contract fixes (synth-hero-01..06).
_PICK_FIELDS = {
    f"synth-hero-{n:02d}": {
        "cohort_code": f"axspa-cohort-{n:02d}",
        "display_name": f"Synthetic Hero {n:02d}",
        "is_synthetic": True,
    }
    for n in range(1, 7)
}


def upgrade() -> None:
    # Existing rows (synth-hero-01, synth-hero-02) need their bundle column to stay as
    # it is; the new rows (synth-hero-03..06) have no bundle, so it must allow null.
    op.alter_column("personas", "bundle_file", existing_type=sa.String(255), nullable=True)

    op.add_column("personas", sa.Column("cohort_code", sa.String(100), nullable=True))
    op.add_column("personas", sa.Column("display_name", sa.String(255), nullable=True))
    op.add_column("personas", sa.Column("is_synthetic", sa.Boolean(), nullable=True))

    personas = sa.table(
        "personas",
        sa.column("id", sa.String),
        sa.column("bundle_file", sa.String),
        sa.column("ingested_at", sa.DateTime(timezone=True)),
        sa.column("skipped_resource_counts", sa.JSON),
        sa.column("cohort_code", sa.String),
        sa.column("display_name", sa.String),
        sa.column("is_synthetic", sa.Boolean),
    )

    connection = op.get_bind()
    for persona_id, fields in _PICK_FIELDS.items():
        existing = connection.execute(
            sa.select(personas.c.id).where(personas.c.id == persona_id)
        ).first()
        if existing is None:
            connection.execute(
                personas.insert().values(
                    id=persona_id,
                    bundle_file=None,
                    ingested_at=None,
                    skipped_resource_counts={},
                    **fields,
                )
            )
        else:
            connection.execute(
                personas.update().where(personas.c.id == persona_id).values(**fields)
            )

    op.alter_column("personas", "cohort_code", existing_type=sa.String(100), nullable=False)
    op.alter_column("personas", "display_name", existing_type=sa.String(255), nullable=False)
    op.alter_column("personas", "is_synthetic", existing_type=sa.Boolean(), nullable=False)

    op.create_table(
        "invites",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("token", sa.String(100), nullable=False, unique=True),
        sa.Column("persona_id", sa.String(50), nullable=False),
        sa.Column("role", sa.String(50), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("redeemed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_invites_token", "invites", ["token"], unique=True)

    op.create_table(
        "sessions",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("token", sa.String(100), nullable=False, unique=True),
        sa.Column("persona_id", sa.String(50), nullable=False),
        sa.Column("role", sa.String(50), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_sessions_token", "sessions", ["token"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_sessions_token", table_name="sessions")
    op.drop_table("sessions")
    op.drop_index("ix_invites_token", table_name="invites")
    op.drop_table("invites")

    op.drop_column("personas", "is_synthetic")
    op.drop_column("personas", "display_name")
    op.drop_column("personas", "cohort_code")
    op.alter_column("personas", "bundle_file", existing_type=sa.String(255), nullable=False)
