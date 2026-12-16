"""Bridges the migration chain to revision 0011.

The shared test database was already stamped at revision 0011 by an earlier run whose
migration file is no longer in the repository. This migration makes no schema change;
it only lets Alembic resolve the already-applied history so `upgrade head` can proceed
past it. Never edit an applied migration: add a new one instead.

Revision ID: 0011
Revises: 0010
"""

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
