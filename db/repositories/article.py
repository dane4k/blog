from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models import (
    Article,
    ArticleStatus,
    ArticleView,
    Sentiment,
)


@dataclass(frozen=True, slots=True)
class ArticleFilters:
    page: int = 1
    size: int = 20
    category_id: int | None = None
    author_id: int | None = None
    status: ArticleStatus | None = None
    sentiment: Sentiment | None = None
    age_limit: int | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    search: str | None = None
    only_published: bool = True


class ArticleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _base_query(self):
        return (
            select(Article)
            .options(
                selectinload(Article.author),
                selectinload(Article.category),
                selectinload(Article.likes),
                selectinload(Article.comments),
                selectinload(Article.views),
            )
            .execution_options(populate_existing=True)
        )

    def _apply_filters(self, query, filters: ArticleFilters):
        if filters.only_published:
            query = query.where(Article.status == ArticleStatus.published)
        if filters.status is not None:
            query = query.where(Article.status == filters.status)
        if filters.category_id is not None:
            query = query.where(Article.category_id == filters.category_id)
        if filters.author_id is not None:
            query = query.where(Article.author_id == filters.author_id)
        if filters.sentiment is not None:
            query = query.where(Article.sentiment == filters.sentiment)
        if filters.age_limit is not None:
            query = query.where(Article.age_limit == filters.age_limit)
        if filters.date_from is not None:
            query = query.where(Article.published_at >= filters.date_from)
        if filters.date_to is not None:
            query = query.where(Article.published_at <= filters.date_to)
        if filters.search:
            term = filters.search.strip()
            query = query.where(
                or_(
                    Article.title.icontains(term, autoescape=True),
                    Article.summary.icontains(term, autoescape=True),
                    Article.content.icontains(term, autoescape=True),
                )
            )
        return query

    async def get(self, article_id: int) -> Article | None:
        return await self.session.scalar(self._base_query().where(Article.id == article_id))

    async def list(
        self,
        filters: ArticleFilters,
    ) -> tuple[list[Article], int]:
        count_query = self._apply_filters(
            select(func.count(Article.id)).select_from(Article),
            filters,
        )
        list_query = self._apply_filters(self._base_query(), filters)
        list_query = (
            list_query.order_by(Article.published_at.desc(), Article.id.desc())
            .offset((filters.page - 1) * filters.size)
            .limit(filters.size)
        )

        total = await self.session.scalar(count_query) or 0
        articles = list(await self.session.scalars(list_query))
        return articles, total

    async def create(self, **values) -> Article:
        article = Article(**values)
        self.session.add(article)
        await self.session.flush()
        return article

    async def record_view(self, article: Article) -> None:
        article.views.append(ArticleView())
        await self.session.commit()

    async def delete(self, article: Article) -> None:
        await self.session.delete(article)

    async def count(self, status: ArticleStatus | None = None) -> int:
        query = select(func.count(Article.id))
        if status is not None:
            query = query.where(Article.status == status)
        return await self.session.scalar(query) or 0
