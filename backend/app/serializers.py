from sqlalchemy.orm import Session

from . import models


def vote_count(db: Session, target_type: str, target_id: int) -> int:
    return (
        db.query(models.Vote)
        .filter(models.Vote.target_type == target_type, models.Vote.target_id == target_id)
        .count()
    )


def question_out(db: Session, question: models.Question, feed_score: float | None = None) -> dict:
    return {
        "id": question.id,
        "author_id": question.author_id,
        "author_name": question.author.name if question.author else "",
        "topic_id": question.topic_id,
        "topic_name": question.topic.name if question.topic else None,
        "title": question.title,
        "body": question.body,
        "status": question.status,
        "moderation_score": question.moderation_score,
        "vote_count": vote_count(db, "question", question.id),
        "answer_count": db.query(models.Answer)
        .filter(
            models.Answer.question_id == question.id,
            models.Answer.status == "published",
        )
        .count(),
        "feed_score": feed_score,
        "created_at": question.created_at,
    }


def answer_out(db: Session, answer: models.Answer) -> dict:
    return {
        "id": answer.id,
        "question_id": answer.question_id,
        "author_id": answer.author_id,
        "author_name": answer.author.name if answer.author else "",
        "body": answer.body,
        "status": answer.status,
        "moderation_score": answer.moderation_score,
        "vote_count": vote_count(db, "answer", answer.id),
        "created_at": answer.created_at,
    }
