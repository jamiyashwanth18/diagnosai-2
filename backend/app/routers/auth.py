"""Invite redeem and persona pick: turns an invite link or a persona choice into a
server-side session, returned as an opaque token.

Separate from app/auth.py, which is the scaffold's email/password login kept for the
test kit and the smoke check.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.errors import INVITE_INVALID, NOT_SIGNED_IN
from app.schemas import LogoutResponse, RedeemRequest, RedeemResponse

router = APIRouter(prefix="/auth", tags=["Auth"])

_bearer = HTTPBearer(auto_error=False)


@router.post(
    "/redeem",
    responses={INVITE_INVALID.status_code: {"description": INVITE_INVALID.detail}},
)
def redeem(body: RedeemRequest, db: Annotated[Session, Depends(get_db)]) -> RedeemResponse:
    response = services.redeem(db, body)
    db.commit()
    return response


@router.post(
    "/logout",
    responses={NOT_SIGNED_IN.status_code: {"description": NOT_SIGNED_IN.detail}},
)
def logout(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> LogoutResponse:
    """Revoke the current session token so protected views cannot be reached again."""
    if credentials is None or not services.revoke_session(db, credentials.credentials):
        raise HTTPException(*NOT_SIGNED_IN)
    db.commit()
    return LogoutResponse(revoked=True)
