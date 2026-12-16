from datetime import datetime

from fastapi import BackgroundTasks, Query

from api.di import (
    ArticleServiceDep,
    AuthorUser,
    CurrentUser,
    EventsDep,
    OptionalUser,
    PositiveIntPath,
)
from db.repositories.article import ArticleFilters
from models import (
    AgeLimit,
    Article,
    ArticleStatus,
    Sentiment,
)
from schemas.article import (
    ArticleCreate,
    ArticleListRead,
    ArticleStats,
    ArticleUpdate,
    LikeStatus,
)
from schemas.common import Page


async def list_articles(
    service: ArticleServiceDep,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    category_id: int | None = Query(None, gt=0),
    author_id: int | None = Query(None, gt=0),
    sentiment: Sentiment | None = None,
    age_limit: AgeLimit | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    search: str | None = Query(None, min_length=1, max_length=100),
) -> Page[ArticleListRead]:
    filters = ArticleFilters(
        page=page,
        size=size,
        category_id=category_id,
        author_id=author_id,
        sentiment=sentiment,
        age_limit=int(age_limit) if age_limit is not None else None,
        date_from=date_from,
        date_to=date_to,
        search=search,
        only_published=True,
    )
    return await service.list_articles(filters)


async def list_my_articles(
    user: AuthorUser,
    service: ArticleServiceDep,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status_filter: ArticleStatus | None = Query(None, alias="status"),
    category_id: int | None = Query(None, gt=0),
    sentiment: Sentiment | None = None,
    age_limit: AgeLimit | None = None,
) -> Page[ArticleListRead]:
    filters = ArticleFilters(
        page=page,
        size=size,
        status=status_filter,
        category_id=category_id,
        sentiment=sentiment,
        age_limit=int(age_limit) if age_limit is not None else None,
        only_published=False,
    )
    return await service.list_my(user, filters)


async def create_article(
    data: ArticleCreate,
    user: AuthorUser,
    service: ArticleServiceDep,
    background_tasks: BackgroundTasks,
    events: EventsDep,
) -> Article:
    article = await service.create(user, data)
    if article.status == ArticleStatus.published:
        background_tasks.add_task(
            events.publish,
            "article.published",
            {"article_id": article.id, "author_id": user.id},
        )
    return article


async def read_article(
    article_id: PositiveIntPath,
    viewer: OptionalUser,
    service: ArticleServiceDep,
) -> Article:
    return await service.get_article(article_id, viewer)


async def update_article(
    article_id: PositiveIntPath,
    data: ArticleUpdate,
    user: AuthorUser,
    service: ArticleServiceDep,
) -> Article:
    return await service.update(user, article_id, data)


async def delete_article(
    article_id: PositiveIntPath,
    user: AuthorUser,
    service: ArticleServiceDep,
) -> None:
    await service.delete(user, article_id)


async def publish_article(
    article_id: PositiveIntPath,
    user: AuthorUser,
    service: ArticleServiceDep,
    background_tasks: BackgroundTasks,
    events: EventsDep,
) -> Article:
    article = await service.publish(user, article_id)
    background_tasks.add_task(
        events.publish,
        "article.published",
        {"article_id": article.id, "author_id": article.author_id},
    )
    return article


async def like_article(
    article_id: PositiveIntPath,
    user: CurrentUser,
    service: ArticleServiceDep,
) -> LikeStatus:
    return await service.like(user, article_id)


async def unlike_article(
    article_id: PositiveIntPath,
    user: CurrentUser,
    service: ArticleServiceDep,
) -> LikeStatus:
    return await service.unlike(user, article_id)


async def read_article_statistics(
    article_id: PositiveIntPath,
    user: CurrentUser,
    service: ArticleServiceDep,
) -> ArticleStats:
    return await service.statistics(user, article_id)
