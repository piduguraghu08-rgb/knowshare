from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..ai_assist import get_provider
from ..database import get_db
from ..deps import get_current_user
from ..similarity import find_similar_answers

router = APIRouter(prefix="/assist", tags=["assist"])


@router.post("/answer-outline", response_model=schemas.AssistOut)
def answer_outline(
    payload: schemas.AssistIn,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    question_text = (payload.question_text or "").strip()
    question = None
    if payload.question_id is not None:
        question = db.query(models.Question).filter(models.Question.id == payload.question_id).first()
        if question is None:
            raise HTTPException(status_code=404, detail="Question not found")
        if not question_text:
            question_text = f"{question.title}\n{question.body}"
    if not question_text:
        raise HTTPException(status_code=422, detail="Provide question_id or question_text")

    # Retrieve similar past answers: published answers paired with the
    # title of the question they belong to.
    rows = (
        db.query(models.Answer, models.Question.title)
        .join(models.Question, models.Answer.question_id == models.Question.id)
        .filter(models.Answer.status == "published")
        .all()
    )
    if question is not None:
        rows = [(a, t) for a, t in rows if a.question_id != question.id] or rows
    similar = find_similar_answers(question_text, rows, limit=3)

    provider = get_provider()
    outline, draft = provider.draft_outline(question_text, similar)

    # Starting an answer with AI help is an experiment event.
    db.add(
        models.Event(
            user_id=user.id,
            event_type="answer_start",
            question_id=question.id if question else None,
        )
    )
    db.commit()

    return {
        "outline": outline,
        "draft": draft,
        "similar_answers": [
            {
                "answer_id": s["answer_id"],
                "question_id": s["question_id"],
                "question_title": s["question_title"],
                "snippet": s["body"][:240],
                "similarity": s["similarity"],
            }
            for s in similar
        ],
        "provider": provider.name,
    }
