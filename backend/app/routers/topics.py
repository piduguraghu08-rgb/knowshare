import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user, get_current_user_optional

router = APIRouter(prefix="/topics", tags=["topics"])


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


@router.get("", response_model=list[schemas.TopicOut])
def list_topics(
    db: Session = Depends(get_db),
    user: models.User | None = Depends(get_current_user_optional),
):
    followed = set()
    if user is not None:
        followed = {
            f.topic_id
            for f in db.query(models.Follow).filter(models.Follow.user_id == user.id).all()
        }
    topics = db.query(models.Topic).order_by(models.Topic.name).all()
    return [
        {
            "id": t.id,
            "name": t.name,
            "slug": t.slug,
            "description": t.description or "",
            "is_followed": t.id in followed,
        }
        for t in topics
    ]


@router.post("", response_model=schemas.TopicOut, status_code=201)
def create_topic(
    payload: schemas.TopicIn,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    slug = _slugify(payload.name)
    existing = db.query(models.Topic).filter(models.Topic.slug == slug).first()
    if existing:
        raise HTTPException(status_code=409, detail="Topic already exists")
    topic = models.Topic(name=payload.name, slug=slug, description=payload.description)
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return {
        "id": topic.id,
        "name": topic.name,
        "slug": topic.slug,
        "description": topic.description or "",
        "is_followed": False,
    }


@router.post("/{topic_id}/follow")
def follow_topic(
    topic_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    topic = db.query(models.Topic).filter(models.Topic.id == topic_id).first()
    if topic is None:
        raise HTTPException(status_code=404, detail="Topic not found")
    existing = (
        db.query(models.Follow)
        .filter(models.Follow.user_id == user.id, models.Follow.topic_id == topic_id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"topic_id": topic_id, "following": False}
    db.add(models.Follow(user_id=user.id, topic_id=topic_id))
    db.commit()
    return {"topic_id": topic_id, "following": True}
