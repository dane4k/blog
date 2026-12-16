from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from models import CommentStatus
from schemas.user import UserBrief
from schemas.validator import non_empty_text


class CommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    parent_id: int | None = Field(default=None, gt=0)

    _validate_content = field_validator("content")(non_empty_text)


class CommentUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)

    _validate_content = field_validator("content")(non_empty_text)


class CommentModerate(BaseModel):
    status: CommentStatus

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: CommentStatus) -> CommentStatus:
        if value not in (CommentStatus.approved, CommentStatus.rejected):
            raise ValueError("Комментарий можно либо одобрить, либо отклонить")
        return value


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    content: str
    status: CommentStatus
    article_id: int
    author_id: int
    parent_id: int | None
    author: UserBrief
    created_at: datetime
    updated_at: datetime
