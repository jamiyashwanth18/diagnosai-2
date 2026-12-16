"""Makes any stray non-model column on criteria_results nullable.

The shared test database's criteria_results table was created under an earlier,
since-renumbered revision (see 0011_bridge_revision.py, 0013_fix_stray_table_columns.py)
whose column set does not match CriteriaResult (app/models.py): it still carries at
least one extra NOT NULL column (for example criterion_key) that the current model
never writes to, so every insert through the ORM violates its not-null constraint.
This migration leaves every column the current model defines untouched and makes any
other NOT NULL column on this table nullable, so inserts succeed regardless of exactly
which stray columns that earlier run left behind.

Revision ID: 0014
Revises: 0013
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | None = None
depends_on: str | None = None

# The columns CriteriaResult (app/models.py) actually declares and writes to.
_MODEL_COLUMNS = {"id", "persona_id", "criterion_name", "status", "linked_entries", "evaluated_at"}


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    for column in inspector.get_columns("criteria_results"):
        if column["name"] not in _MODEL_COLUMNS and not column["nullable"]:
            op.alter_column("criteria_results", column["name"], nullable=True)


def downgrade() -> None:
    # The stray legacy columns are left nullable; there is nothing to restore.
    pass
