"""Seeds two more demo invite links (AC-062), so the integration tests can redeem a
session and prove the response carries no password in any form, whether the
account behind the invite has a real password hash or still has the
<set-at-first-login> placeholder (NFR-005). Canned demo data, like 0005.

Revision ID: 0007
Revises: 0006
"""

from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "64989b2b80b8"
down_revision: str | None = "01dac8754a6e"
branch_labels: str | None = None
depends_on: str | None = None

_CREATED_AT = datetime(2026, 11, 1, tzinfo=UTC)
_FAR_FUTURE = datetime(2099, 1, 1, tzinfo=UTC)

_INVITES = (
    {
        "id": "00000000-0000-0000-0000-00000000a005",
        "token": "invite-clinician-901",
        "persona_id": "synth-hero-02",
        "role": "clinician",
        "expires_at": _FAR_FUTURE,
        "redeemed_at": None,
    },
    {
        "id": "00000000-0000-0000-0000-00000000a006",
        "token": "invite-clinician-902",
        "persona_id": "synth-hero-02",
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
