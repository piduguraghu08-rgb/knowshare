from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user
from ..serializers import vote_count

router = APIRouter(prefix="/votes", tags=["votes"])


@router.post("", response_model=schemas.VoteOut)
def cast_vote(
    payload: schemas.VoteIn,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    if payload.target_type not in ("question", "answer"):
        raise HTTPException(status_code=422, detail="target_type must be 'question' or 'answer'")
    model = models.Question if payload.target_type == "question" else models.Answer
    target = db.query(model).filter(model.id == payload.target_id).first()
    if target is None or target.status == "removed":
        raise HTTPException(status_code=404, detail="Target not found")

    existing = (
        db.query(models.Vote)
        .filter(
            models.Vote.user_id == user.id,
            models.Vote.target_type == payload.target_type,
            models.Vote.target_id == payload.target_id,
        )
        .first()
    )
    if existing:
        # Voting again toggles the upvote off.
        db.delete(existing)
        voted = False
    else:
        db.add(
            models.Vote(
                user_id=user.id,
                target_type=payload.target_type,
                target_id=payload.target_id,
                value=1,
            )
        )
        voted = True
    db.add(
        models.Event(
            user_id=user.id,
            event_type="vote",
            question_id=payload.target_id if payload.target_type == "question" else target.question_id,
            answer_id=payload.target_id if payload.target_type == "answer" else None,
        )
    )
    db.commit()
    return {
        "target_type": payload.target_type,
        "target_id": payload.target_id,
        "vote_count": vote_count(db, payload.target_type, payload.target_id),
        "voted": voted,
    }
