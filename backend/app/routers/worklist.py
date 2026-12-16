"""Clinician worklist route."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import current_user
from app.database import get_db
from app.errors import CLINICIAN_ONLY, NOT_SIGNED_IN
from app.models import User
from app.schemas import WorklistResponse
from app.services import get_worklist as get_worklist_rows

router = APIRouter(tags=["Worklist"])

_ERROR_RESPONSES = {
    NOT_SIGNED_IN.status_code: {"description": NOT_SIGNED_IN.detail},
    CLINICIAN_ONLY.status_code: {"description": CLINICIAN_ONLY.detail},
}


def _require_clinician(user: Annotated[User, Depends(current_user)]) -> User:
    """Gate for GET /worklist: signed in, and role clinician (AC-036)."""
    if user.role != "clinician":
        raise HTTPException(*CLINICIAN_ONLY)
    return user


@router.get("/worklist", responses=_ERROR_RESPONSES)
def get_worklist(
    user: Annotated[User, Depends(_require_clinician)],
    session: Annotated[Session, Depends(get_db)],
) -> WorklistResponse:
    """Patients sorted by risk tier, each with its one-line reason and reachable
    history (AC-036, AC-037).
    """
    return get_worklist_rows(session)
