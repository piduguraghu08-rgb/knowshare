from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user, get_current_user_optional
from ..moderation import route_status
from ..serializers import answer_out, question_out

router = APIRouter(prefix="/questions", tags=["questions"])


@router.post("", response_model=schemas.QuestionOut, status_code=201)
def create_question(
    payload: schemas.QuestionIn,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    if payload.topic_id is not None:
        topic = db.query(models.Topic).filter(models.Topic.id == payload.topic_id).first()
        if topic is None:
            raise HTTPException(status_code=404, detail="Topic not found")
    status_value, score, _ = route_status(f"{payload.title}\n{payload.body}")
    question = models.Question(
        author_id=user.id,
        topic_id=payload.topic_id,
        title=payload.title,
        body=payload.body,
        status=status_value,
        moderation_score=score,
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question_out(db, question)


@router.get("/{question_id}", response_model=schemas.QuestionOut)
def get_question(
    question_id: int,
    db: Session = Depends(get_db),
    user: models.User | None = Depends(get_current_user_optional),
):
    question = db.query(models.Question).filter(models.Question.id == question_id).first()
    if question is None or question.status == "removed":
        raise HTTPException(status_code=404, detail="Question not found")
    if question.status == "pending_review" and (user is None or (user.id != question.author_id and not user.is_moderator)):
        raise HTTPException(status_code=404, detail="Question not found")
    # Reading history: a logged-in view is recorded as an event, which the
    # personalized feed then uses for topic affinity.
    if user is not None:
        db.add(models.Event(user_id=user.id, event_type="view", question_id=question.id))
        db.commit()
    return question_out(db, question)


@router.get("/{question_id}/answers", response_model=list[schemas.AnswerOut])
def list_answers(question_id: int, db: Session = Depends(get_db)):
    question = db.query(models.Question).filter(models.Question.id == question_id).first()
    if question is None or question.status == "removed":
        raise HTTPException(status_code=404, detail="Question not found")
    answers = (
        db.query(models.Answer)
        .filter(models.Answer.question_id == question_id, models.Answer.status == "published")
        .order_by(models.Answer.created_at)
        .all()
    )
    return [answer_out(db, a) for a in answers]


@router.post("/{question_id}/answers", response_model=schemas.AnswerOut, status_code=201)
def create_answer(
    question_id: int,
    payload: schemas.AnswerIn,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    question = db.query(models.Question).filter(models.Question.id == question_id).first()
    if question is None or question.status != "published":
        raise HTTPException(status_code=404, detail="Question not found")
    status_value, score, _ = route_status(payload.body)
    answer = models.Answer(
        question_id=question_id,
        author_id=user.id,
        body=payload.body,
        status=status_value,
        moderation_score=score,
    )
    db.add(answer)
    db.commit()
    db.refresh(answer)
    return answer_out(db, answer)
