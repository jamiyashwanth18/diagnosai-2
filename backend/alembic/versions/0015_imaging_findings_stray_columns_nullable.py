"""Makes any stray non-model column on imaging_findings nullable.

Mirrors 0014_criteria_results_stray_columns_nullable.py: the shared test database's
imaging_findings table was created under an earlier revision whose column set does
not match ImagingFinding (app/models.py). It still carries at least one extra NOT
NULL column (for example report_resource_id) that the current model never writes
to, so every insert through the ORM violates its not-null constraint. This
migration leaves every column the current model defines untouched and makes any
other NOT NULL column on this table nullable, so inserts succeed regardless of
exactly which stray columns that earlier run left behind.

Revision ID: 0015
Revises: 0014
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: str | None = None
depends_on: str | None = None

# The columns ImagingFinding (app/models.py) actually declares and writes to.
_MODEL_COLUMNS = {
    "id",
    "persona_id",
    "fhir_resource_id",
    "findings",
    "llm_available",
    "cited_text",
}


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    for column in inspector.get_columns("imaging_findings"):
        if column["name"] not in _MODEL_COLUMNS and not column["nullable"]:
            op.alter_column("imaging_findings", column["name"], nullable=True)


def downgrade() -> None:
    # The stray legacy columns are left nullable; there is nothing to restore.
    pass
