from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator
import re

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterIn(BaseModel):
    email: str
    name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        if not _EMAIL_RE.match(v):
            raise ValueError("invalid email address")
        return v.lower()


class LoginIn(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    is_moderator: bool

    class Config:
        from_attributes = True


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class TopicIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""


class TopicOut(BaseModel):
    id: int
    name: str
    slug: str
    description: str = ""
    is_followed: bool = False

    class Config:
        from_attributes = True


class QuestionIn(BaseModel):
    title: str = Field(min_length=5, max_length=300)
    body: str = ""
    topic_id: Optional[int] = None


class QuestionOut(BaseModel):
    id: int
    author_id: int
    author_name: str = ""
    topic_id: Optional[int] = None
    topic_name: Optional[str] = None
    title: str
    body: str
    status: str
    moderation_score: float
    vote_count: int = 0
    answer_count: int = 0
    feed_score: Optional[float] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AnswerIn(BaseModel):
    body: str = Field(min_length=1)


class AnswerOut(BaseModel):
    id: int
    question_id: int
    author_id: int
    author_name: str = ""
    body: str
    status: str
    moderation_score: float
    vote_count: int = 0
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class VoteIn(BaseModel):
    target_type: str  # question | answer
    target_id: int


class VoteOut(BaseModel):
    target_type: str
    target_id: int
    vote_count: int
    voted: bool


class AssistIn(BaseModel):
    question_id: Optional[int] = None
    question_text: Optional[str] = None


class SimilarAnswer(BaseModel):
    answer_id: int
    question_id: int
    question_title: str
    snippet: str
    similarity: float


class AssistOut(BaseModel):
    outline: list[str]
    draft: str
    similar_answers: list[SimilarAnswer]
    provider: str


class ModerationItemOut(BaseModel):
    item_type: str  # question | answer
    item_id: int
    author_id: int
    author_name: str = ""
    title: Optional[str] = None
    body: str
    moderation_score: float
    moderation_reasons: list[str] = []
    created_at: Optional[datetime] = None


class ModerationActionIn(BaseModel):
    action: str  # approve | remove


class EventIn(BaseModel):
    event_type: str  # view | click | vote | answer_start
    question_id: Optional[int] = None
    answer_id: Optional[int] = None
    metadata: dict = {}


class EventOut(BaseModel):
    id: int
    event_type: str
    question_id: Optional[int] = None
    answer_id: Optional[int] = None

    class Config:
        from_attributes = True


class FlagsOut(BaseModel):
    user_id: Optional[int] = None
    feed_ranking_variant: str  # control | treatment
    flags: dict
