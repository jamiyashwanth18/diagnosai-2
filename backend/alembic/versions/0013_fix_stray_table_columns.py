"""Adds columns the models declare that a stray earlier run left missing.

0010_criteria_results.py only created the criteria_results table when the table
itself did not already exist on the shared test database (it was created there
earlier under a since-renumbered revision, see 0011_bridge_revision.py), so when
that stray table lacked criterion_name and linked_entries, those columns, and
the persona/criterion unique index, were never added. 0010_imaging_findings.py
has the same problem for imaging_findings.fhir_resource_id: the shared database
was stamped past that revision without ever running its create_table. This
migration adds whatever of those is still missing, leaving a database that
already has them untouched.

Revision ID: 0013
Revises: 0012
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())

    criteria_columns = {c["name"] for c in inspector.get_columns("criteria_results")}
    if "criterion_name" not in criteria_columns:
        op.add_column(
            "criteria_results",
            sa.Column("criterion_name", sa.String(length=100), nullable=False, server_default=""),
        )
        op.alter_column("criteria_results", "criterion_name", server_default=None)
    if "linked_entries" not in criteria_columns:
        op.add_column(
            "criteria_results",
            sa.Column("linked_entries", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        )
        op.alter_column("criteria_results", "linked_entries", server_default=None)
    criteria_indexes = {ix["name"] for ix in inspector.get_indexes("criteria_results")}
    if "ix_criteria_results_persona_criterion" not in criteria_indexes:
        op.create_index(
            "ix_criteria_results_persona_criterion",
            "criteria_results",
            ["persona_id", "criterion_name"],
            unique=True,
        )

    imaging_columns = {c["name"] for c in inspector.get_columns("imaging_findings")}
    if "fhir_resource_id" not in imaging_columns:
        op.add_column(
            "imaging_findings",
            sa.Column(
                "fhir_resource_id",
                sa.String(length=36),
                sa.ForeignKey("fhir_resources.id"),
                nullable=True,
            ),
        )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    imaging_columns = {c["name"] for c in inspector.get_columns("imaging_findings")}
    if "fhir_resource_id" in imaging_columns:
        op.drop_column("imaging_findings", "fhir_resource_id")

    criteria_indexes = {ix["name"] for ix in inspector.get_indexes("criteria_results")}
    if "ix_criteria_results_persona_criterion" in criteria_indexes:
        op.drop_index("ix_criteria_results_persona_criterion", table_name="criteria_results")

    criteria_columns = {c["name"] for c in inspector.get_columns("criteria_results")}
    if "linked_entries" in criteria_columns:
        op.drop_column("criteria_results", "linked_entries")
    if "criterion_name" in criteria_columns:
        op.drop_column("criteria_results", "criterion_name")
