"""Invites, sessions and the persona-pick fields.

Superseded: migration 0003 (invites_sessions_persona_pick_fields) already creates the
invites and sessions tables and adds the persona-pick fields to personas, after this
file's revision id was renumbered to chain in after 0003 (to resolve a duplicate "0002"
revision id). Kept in the chain, but empty, so `alembic upgrade head` does not try to
create the same tables twice.

Revision ID: f37fbbd42d6e
Revises: 0003
"""

revision: str = "f37fbbd42d6e"
down_revision: str | None = "0003"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
