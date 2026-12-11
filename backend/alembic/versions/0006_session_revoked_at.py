"""Adds sessions.revoked_at, set once a session is ended by sign-out (AC-061). A
revoked session is refused exactly like an expired one (AC-060).

Revision ID: 0006
Revises: 0007
"""

import sqlalchemy as sa
from alembic import op

revision: str = "01dac8754a6e"
down_revision: str | None = "0007"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("sessions", sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("sessions", "revoked_at")
