from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import require_moderator
from ..moderation import score_text

router = APIRouter(prefix="/moderation", tags=["moderation"])


def _queue_items(db: Session):
    items = []
    questions = (
        db.query(models.Question)
        .filter(models.Question.status == "pending_review")
        .order_by(models.Question.created_at)
        .all()
    )
    for q in questions:
        _, reasons = score_text(f"{q.title}\n{q.body}")
        items.append(
            {
                "item_type": "question",
                "item_id": q.id,
                "author_id": q.author_id,
                "author_name": q.author.name if q.author else "",
                "title": q.title,
                "body": q.body,
                "moderation_score": q.moderation_score,
                "moderation_reasons": reasons,
                "created_at": q.created_at,
            }
        )
    answers = (
        db.query(models.Answer)
        .filter(models.Answer.status == "pending_review")
        .order_by(models.Answer.created_at)
        .all()
    )
    for a in answers:
        _, reasons = score_text(a.body)
        items.append(
            {
                "item_type": "answer",
                "item_id": a.id,
                "author_id": a.author_id,
                "author_name": a.author.name if a.author else "",
                "title": None,
                "body": a.body,
                "moderation_score": a.moderation_score,
                "moderation_reasons": reasons,
                "created_at": a.created_at,
            }
        )
    items.sort(key=lambda item: item["created_at"] or 0)
    return items


@router.get("/queue", response_model=list[schemas.ModerationItemOut])
def moderation_queue(
    db: Session = Depends(get_db),
    moderator: models.User = Depends(require_moderator),
):
    return _queue_items(db)


@router.post("/{item_type}/{item_id}", response_model=schemas.ModerationItemOut)
def moderate_item(
    item_type: str,
    item_id: int,
    payload: schemas.ModerationActionIn,
    db: Session = Depends(get_db),
    moderator: models.User = Depends(require_moderator),
):
    if item_type not in ("question", "answer"):
        raise HTTPException(status_code=422, detail="item_type must be 'question' or 'answer'")
    if payload.action not in ("approve", "remove"):
        raise HTTPException(status_code=422, detail="action must be 'approve' or 'remove'")
    model = models.Question if item_type == "question" else models.Answer
    item = db.query(model).filter(model.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    item.status = "published" if payload.action == "approve" else "removed"
    db.commit()
    db.refresh(item)
    text = f"{item.title}\n{item.body}" if item_type == "question" else item.body
    _, reasons = score_text(text)
    return {
        "item_type": item_type,
        "item_id": item.id,
        "author_id": item.author_id,
        "author_name": item.author.name if item.author else "",
        "title": getattr(item, "title", None),
        "body": item.body,
        "moderation_score": item.moderation_score,
        "moderation_reasons": reasons,
        "created_at": item.created_at,
    }
