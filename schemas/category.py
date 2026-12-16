from pydantic import BaseModel, ConfigDict, Field, field_validator

from schemas.validator import (
    non_empty_text,
    optional_non_empty_text,
    optional_text,
)


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)

    _validate_name = field_validator("name")(non_empty_text)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return optional_text(value)


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)

    _validate_name = field_validator("name")(optional_non_empty_text)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return optional_text(value)


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
