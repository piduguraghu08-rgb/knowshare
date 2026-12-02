import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user_optional

router = APIRouter(prefix="/events", tags=["events"])

ALLOWED_EVENT_TYPES = {"view", "click", "vote", "answer_start"}


@router.post("", response_model=schemas.EventOut, status_code=201)
def log_event(
    payload: schemas.EventIn,
    db: Session = Depends(get_db),
    user: models.User | None = Depends(get_current_user_optional),
):
    if payload.event_type not in ALLOWED_EVENT_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"event_type must be one of {sorted(ALLOWED_EVENT_TYPES)}",
        )
    event = models.Event(
        user_id=user.id if user else None,
        event_type=payload.event_type,
        question_id=payload.question_id,
        answer_id=payload.answer_id,
        event_metadata=json.dumps(payload.metadata or {}),
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get("", response_model=list[schemas.EventOut])
def list_events(
    db: Session = Depends(get_db),
    user: models.User | None = Depends(get_current_user_optional),
    limit: int = 50,
):
    query = db.query(models.Event).order_by(models.Event.id.desc())
    if user is not None:
        query = query.filter(models.Event.user_id == user.id)
    return query.limit(limit).all()
