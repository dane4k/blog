from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from models import UserRole
from schemas.validator import optional_non_empty_text, optional_text


class UserBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    first_name: str
    last_name: str


class UserRead(UserBrief):
    role: UserRole
    bio: str | None
    created_at: datetime


class UserMe(UserRead):
    email: str
    is_active: bool
    updated_at: datetime


class UserAdminRead(UserMe):
    pass


class UserUpdate(BaseModel):
    first_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )
    last_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )
    bio: str | None = Field(default=None, max_length=500)

    _validate_first_name = field_validator("first_name")(optional_non_empty_text)
    _validate_last_name = field_validator("last_name")(optional_non_empty_text)

    @field_validator("bio")
    @classmethod
    def validate_bio(cls, value: str | None) -> str | None:
        return optional_text(value)


class UserRoleUpdate(BaseModel):
    role: UserRole


class AdminStats(BaseModel):
    users_total: int
    categories_total: int
    articles_total: int
    articles_published: int
    comments_total: int
    comments_pending: int
    likes_total: int
