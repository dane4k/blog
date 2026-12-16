from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from models import ArticleStatus, Sentiment
from schemas.category import CategoryRead
from schemas.user import UserBrief
from schemas.validator import (
    non_empty_text,
    optional_non_empty_text,
    optional_text,
)


class ArticleCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=10, max_length=50000)
    summary: str | None = Field(default=None, max_length=500)
    category_id: int = Field(gt=0)
    status: ArticleStatus = ArticleStatus.draft

    _validate_title = field_validator("title")(non_empty_text)
    _validate_content = field_validator("content")(non_empty_text)

    @field_validator("summary")
    @classmethod
    def validate_summary(cls, value: str | None) -> str | None:
        return optional_text(value)


class ArticleUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    content: str | None = Field(default=None, min_length=10, max_length=50000)
    summary: str | None = Field(default=None, max_length=500)
    category_id: int | None = Field(default=None, gt=0)

    _validate_title = field_validator("title")(optional_non_empty_text)
    _validate_content = field_validator("content")(optional_non_empty_text)

    @field_validator("summary")
    @classmethod
    def validate_summary(cls, value: str | None) -> str | None:
        return optional_text(value)


class ArticleListRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    summary: str | None
    category: CategoryRead
    author: UserBrief
    status: ArticleStatus
    sentiment: Sentiment
    sentiment_score: float
    age_limit: int
    views_count: int
    likes_count: int
    comments_count: int
    published_at: datetime | None
    created_at: datetime


class ArticleRead(ArticleListRead):
    content: str
    updated_at: datetime


class ArticleStats(BaseModel):
    article_id: int
    views_count: int
    likes_count: int
    comments_total: int
    comments_approved: int
    comments_pending: int
    sentiment: Sentiment
    sentiment_score: float
    age_limit: int


class LikeStatus(BaseModel):
    liked: bool
    likes_count: int
