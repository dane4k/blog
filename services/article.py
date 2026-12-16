import asyncio
from dataclasses import replace

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from core.time import to_utc, utc_now
from db.repositories.article import ArticleFilters, ArticleRepository
from db.repositories.category import CategoryRepository
from db.repositories.comment import CommentRepository
from db.repositories.like import LikeRepository
from models import (
    Article,
    ArticleStatus,
    CommentStatus,
    User,
)
from schemas.article import (
    ArticleCreate,
    ArticleListRead,
    ArticleStats,
    ArticleUpdate,
    LikeStatus,
)
from schemas.common import Page, make_page
from services.content_analysis import ContentAnalyzer
from services.permission import can_manage_article, can_view_draft


class ArticleService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.articles = ArticleRepository(session)
        self.categories = CategoryRepository(session)
        self.comments = CommentRepository(session)
        self.likes = LikeRepository(session)
        self.analyzer = ContentAnalyzer()

    async def create(self, user: User, data: ArticleCreate) -> Article:
        await self._get_category_or_404(data.category_id)
        analysis = await self._analyze(data.title, data.content)
        summary = data.summary or data.content[:200].strip()
        published_at = utc_now() if data.status == ArticleStatus.published else None
        article = await self.articles.create(
            title=data.title,
            content=data.content,
            summary=summary,
            category_id=data.category_id,
            author_id=user.id,
            status=data.status,
            sentiment=analysis.sentiment,
            sentiment_score=analysis.score,
            age_limit=analysis.age_limit,
            published_at=published_at,
        )
        await self.session.commit()
        return await self.articles.get(article.id)

    async def get_article(
        self,
        article_id: int,
        viewer: User | None,
    ) -> Article:
        article = await self.articles.get(article_id)
        if article is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Статья не найдена",
            )
        if not can_view_draft(article, viewer):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Статья не найдена",
            )

        if article.status == ArticleStatus.published:
            await self.articles.record_view(article)
        return article

    async def list_articles(
        self,
        filters: ArticleFilters,
    ) -> Page[ArticleListRead]:
        filters = self._normalize_filters(filters)
        articles, total = await self.articles.list(filters)
        items = [ArticleListRead.model_validate(article) for article in articles]
        return make_page(items, total, filters.page, filters.size)

    async def list_my(
        self,
        user: User,
        filters: ArticleFilters,
    ) -> Page[ArticleListRead]:
        own_filters = replace(
            filters,
            author_id=user.id,
            only_published=False,
        )
        return await self.list_articles(own_filters)

    async def update(
        self,
        user: User,
        article_id: int,
        data: ArticleUpdate,
    ) -> Article:
        article = await self._get_manageable_article(article_id, user)
        updates = data.model_dump(exclude_unset=True)

        if "category_id" in updates:
            if updates["category_id"] is None:
                updates.pop("category_id")
            else:
                await self._get_category_or_404(updates["category_id"])

        for field in ("title", "content"):
            if field in updates and updates[field] is None:
                updates.pop(field)

        if not updates:
            return article

        if "title" in updates or "content" in updates:
            analysis = await self._analyze(
                updates.get("title", article.title),
                updates.get("content", article.content),
            )
            article.sentiment = analysis.sentiment
            article.sentiment_score = analysis.score
            article.age_limit = analysis.age_limit

        for field, value in updates.items():
            setattr(article, field, value)
        article.updated_at = utc_now()
        await self.session.commit()
        return await self.articles.get(article.id)

    async def delete(self, user: User, article_id: int) -> None:
        article = await self._get_manageable_article(article_id, user)
        await self.articles.delete(article)
        await self.session.commit()

    async def publish(self, user: User, article_id: int) -> Article:
        article = await self._get_manageable_article(article_id, user)
        if article.status == ArticleStatus.published:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Статья уже опубликована",
            )

        analysis = await self._analyze(article.title, article.content)
        article.sentiment = analysis.sentiment
        article.sentiment_score = analysis.score
        article.age_limit = analysis.age_limit
        article.status = ArticleStatus.published
        article.published_at = utc_now()
        article.updated_at = utc_now()
        await self.session.commit()
        return await self.articles.get(article.id)

    async def like(self, user: User, article_id: int) -> LikeStatus:
        await self._get_published_article(article_id)
        existing = await self.likes.get(article_id, user.id)
        if existing is None:
            try:
                await self.likes.create(article_id, user.id)
                await self.session.commit()
            except IntegrityError:
                await self.session.rollback()

        count = await self.likes.count_for_article(article_id)
        return LikeStatus(liked=True, likes_count=count)

    async def unlike(self, user: User, article_id: int) -> LikeStatus:
        await self._get_published_article(article_id)
        existing = await self.likes.get(article_id, user.id)
        if existing is not None:
            await self.likes.delete(existing)
            await self.session.commit()

        count = await self.likes.count_for_article(article_id)
        return LikeStatus(liked=False, likes_count=count)

    async def statistics(self, user: User, article_id: int) -> ArticleStats:
        article = await self._get_manageable_article(article_id, user)
        return ArticleStats(
            article_id=article.id,
            views_count=article.views_count,
            likes_count=await self.likes.count_for_article(article.id),
            comments_total=await self.comments.count_for_article(article.id),
            comments_approved=await self.comments.count_for_article(
                article.id,
                CommentStatus.approved,
            ),
            comments_pending=await self.comments.count_for_article(
                article.id,
                CommentStatus.pending,
            ),
            sentiment=article.sentiment,
            sentiment_score=article.sentiment_score,
            age_limit=article.age_limit,
        )

    async def _get_category_or_404(self, category_id: int):
        category = await self.categories.get(category_id)
        if category is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Категория не найдена",
            )
        return category

    async def _get_manageable_article(
        self,
        article_id: int,
        user: User,
    ) -> Article:
        article = await self.articles.get(article_id)
        if article is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Статья не найдена",
            )
        if not can_manage_article(article, user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для работы со статьёй",
            )
        return article

    async def _get_published_article(self, article_id: int) -> Article:
        article = await self.articles.get(article_id)
        if article is None or article.status != ArticleStatus.published:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Статья не найдена",
            )
        return article

    async def _analyze(self, title: str, content: str):
        return await asyncio.to_thread(
            self.analyzer.analyze,
            f"{title}\n{content}",
        )

    def _normalize_filters(self, filters: ArticleFilters) -> ArticleFilters:
        date_from = to_utc(filters.date_from)
        date_to = to_utc(filters.date_to)
        if date_from and date_to and date_from > date_to:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Начальная дата не может быть позже конечной",
            )
        return replace(filters, date_from=date_from, date_to=date_to)
