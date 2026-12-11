"""Invite redeem and persona pick: turns an invite link or a persona choice into a
server-side session, returned as an opaque token.

Separate from app/auth.py, which is the scaffold's email/password login kept for the
test kit and the smoke check.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.errors import INVITE_INVALID
from app.schemas import RedeemRequest, RedeemResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/redeem",
    responses={INVITE_INVALID.status_code: {"description": INVITE_INVALID.detail}},
)
def redeem(body: RedeemRequest, db: Annotated[Session, Depends(get_db)]) -> RedeemResponse:
    response = services.redeem(db, body)
    db.commit()
    return response
