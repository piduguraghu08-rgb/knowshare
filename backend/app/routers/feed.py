from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user_optional
from ..feed import rank_questions
from ..flags import feed_variant_for_user
from ..serializers import question_out

router = APIRouter(prefix="/feed", tags=["feed"])


@router.get("", response_model=list[schemas.QuestionOut])
def home_feed(
    limit: int = 20,
    db: Session = Depends(get_db),
    user: models.User | None = Depends(get_current_user_optional),
):
    variant = feed_variant_for_user(user.id if user else None)
    ranked = rank_questions(db, user, variant, limit=limit)
    return [question_out(db, q, feed_score=score) for score, _votes, q in ranked]
