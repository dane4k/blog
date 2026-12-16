from datetime import datetime

from fastapi import Query

from api.di import (
    ArticleServiceDep,
    CurrentUser,
    PositiveIntPath,
    UserServiceDep,
)
from db.repositories.article import ArticleFilters
from models import AgeLimit, Sentiment, User
from schemas.article import ArticleListRead
from schemas.common import Page
from schemas.user import UserUpdate


async def read_me(user: CurrentUser) -> User:
    return user


async def update_me(
    data: UserUpdate,
    user: CurrentUser,
    service: UserServiceDep,
) -> User:
    return await service.update_me(user, data)


async def read_user(
    user_id: PositiveIntPath,
    service: UserServiceDep,
) -> User:
    return await service.get_public(user_id)


async def list_user_articles(
    user_id: PositiveIntPath,
    user_service: UserServiceDep,
    article_service: ArticleServiceDep,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    category_id: int | None = Query(None, gt=0),
    sentiment: Sentiment | None = None,
    age_limit: AgeLimit | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    search: str | None = Query(None, min_length=1, max_length=100),
) -> Page[ArticleListRead]:
    await user_service.get_public(user_id)
    filters = ArticleFilters(
        page=page,
        size=size,
        author_id=user_id,
        category_id=category_id,
        sentiment=sentiment,
        age_limit=int(age_limit) if age_limit is not None else None,
        date_from=date_from,
        date_to=date_to,
        search=search,
        only_published=True,
    )
    return await article_service.list_articles(filters)
