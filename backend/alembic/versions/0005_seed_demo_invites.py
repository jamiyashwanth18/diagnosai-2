"""Seeds the fixed demo invite links the invite-redeem integration tests exercise
(AC-057): one per clinician/patient case, plus one already expired.

These are canned demo links, not something the app creates at runtime (an invite is
only ever redeemed, never issued, in this PoC), so they are seed data like the
synthetic personas (0003), not rows a test or a request creates.

Revision ID: 0005
Revises: 0004
"""

from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | None = None
depends_on: str | None = None

_CREATED_AT = datetime(2026, 11, 1, tzinfo=UTC)
_FAR_FUTURE = datetime(2099, 1, 1, tzinfo=UTC)
_EXPIRED_AT = datetime(2026, 12, 1, tzinfo=UTC)

_INVITES = (
    {
        "id": "00000000-0000-0000-0000-00000000a001",
        "token": "inv-tok-7F3K9Q",
        "persona_id": "synth-hero-02",
        "role": "clinician",
        "expires_at": _FAR_FUTURE,
        "redeemed_at": None,
    },
    {
        "id": "00000000-0000-0000-0000-00000000a002",
        "token": "inv-tok-9X2M1Z",
        "persona_id": "synth-hero-04",
        "role": "patient",
        "expires_at": _FAR_FUTURE,
        "redeemed_at": None,
    },
    {
        "id": "00000000-0000-0000-0000-00000000a003",
        "token": "inv-tok-EXPIRED01",
        "persona_id": "synth-hero-01",
        "role": "clinician",
        "expires_at": _EXPIRED_AT,
        "redeemed_at": None,
    },
    {
        "id": "00000000-0000-0000-0000-00000000a004",
        "token": "inv-tok-4R8P2Y",
        "persona_id": "synth-hero-01",
        "role": "clinician",
        "expires_at": _FAR_FUTURE,
        "redeemed_at": None,
    },
)

_INVITES_TABLE = sa.table(
    "invites",
    sa.column("id", sa.String),
    sa.column("token", sa.String),
    sa.column("persona_id", sa.String),
    sa.column("role", sa.String),
    sa.column("expires_at", sa.DateTime(timezone=True)),
    sa.column("redeemed_at", sa.DateTime(timezone=True)),
    sa.column("created_at", sa.DateTime(timezone=True)),
)


def upgrade() -> None:
    op.bulk_insert(
        _INVITES_TABLE,
        [{**row, "created_at": _CREATED_AT} for row in _INVITES],
    )


def downgrade() -> None:
    connection = op.get_bind()
    tokens = [row["token"] for row in _INVITES]
    connection.execute(_INVITES_TABLE.delete().where(_INVITES_TABLE.c.token.in_(tokens)))
