"""Model training route."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import current_user
from app.database import get_db
from app.errors import NOT_SIGNED_IN
from app.schemas import TrainModelRequest, TrainModelResponse
from app.services import train_model as run_train_model

router = APIRouter(prefix="/model", tags=["Model"], dependencies=[Depends(current_user)])

_ERROR_RESPONSES = {
    NOT_SIGNED_IN.status_code: {"description": NOT_SIGNED_IN.detail},
}


@router.post("/train", responses=_ERROR_RESPONSES)
def train_model(
    body: TrainModelRequest, session: Annotated[Session, Depends(get_db)]
) -> TrainModelResponse:
    """Train a boosted-tree model server-side on the supplied labeled synthetic cohort."""
    response = run_train_model(session, body.dataset_version)
    session.commit()
    return response
