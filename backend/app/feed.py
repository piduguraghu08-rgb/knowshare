"""Personalized home feed ranking.

Score inputs, all computed from real rows in the database:
- votes on the question
- whether the question's topic is one the user follows
- reading-history affinity: topics of questions the user has viewed before
- recency

Two ranking variants exist for the A/B experiment (see flags.py):
- control:   votes first, then follow boost, then recency
- treatment: reading-history affinity and recency weigh more, votes less

New users (no follows, no history) get the sensible default: the control
weights, which surface the most-voted recent questions.
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from . import models


def _question_votes(db: Session, question_id: int) -> int:
    return (
        db.query(models.Vote)
        .filter(
            models.Vote.target_type == "question",
            models.Vote.target_id == question_id,
        )
        .count()
    )


def rank_questions(db: Session, user: models.User | None, variant: str, limit: int = 20):
    questions = (
        db.query(models.Question)
        .filter(models.Question.status == "published")
        .all()
    )

    followed_topic_ids: set[int] = set()
    history_topic_ids: set[int] = set()
    if user is not None:
        followed_topic_ids = {
            f.topic_id
            for f in db.query(models.Follow).filter(models.Follow.user_id == user.id).all()
        }
        viewed_question_ids = {
            e.question_id
            for e in db.query(models.Event)
            .filter(models.Event.user_id == user.id, models.Event.event_type == "view")
            .all()
            if e.question_id
        }
        if viewed_question_ids:
            history_topic_ids = {
                q.topic_id
                for q in db.query(models.Question)
                .filter(models.Question.id.in_(viewed_question_ids))
                .all()
                if q.topic_id
            }

    now = datetime.now(timezone.utc)
    scored = []
    for question in questions:
        votes = _question_votes(db, question.id)
        created = question.created_at
        if created is not None and created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        age_hours = max((now - created).total_seconds() / 3600.0, 0.0) if created else 9999.0
        recency = 24.0 / (24.0 + age_hours)  # 1.0 when brand new, decays with age
        follow_boost = 1.0 if question.topic_id in followed_topic_ids else 0.0
        affinity = 1.0 if question.topic_id in history_topic_ids else 0.0

        if variant == "treatment":
            score = votes * 1.0 + follow_boost * 2.0 + affinity * 3.0 + recency * 4.0
        else:  # control (also the new-user default)
            score = votes * 2.0 + follow_boost * 2.0 + affinity * 1.0 + recency * 2.0

        scored.append((round(score, 3), votes, question))

    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[:limit]
