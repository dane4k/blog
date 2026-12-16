from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    size: int
    pages: int


class HealthStatus(BaseModel):
    status: str
    database: str
    redis: str


def make_page(items: list[T], total: int, page: int, size: int) -> Page[T]:
    pages = (total + size - 1) // size if total else 0
    return Page(
        items=items,
        total=total,
        page=page,
        size=size,
        pages=pages,
    )
