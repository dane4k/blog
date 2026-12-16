from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.time import utc_now
from db.repositories.article import ArticleRepository
from db.repositories.comment import CommentRepository
from models import (
    ArticleStatus,
    Comment,
    CommentStatus,
    User,
)
from schemas.comment import (
    CommentCreate,
    CommentModerate,
    CommentRead,
    CommentUpdate,
)
from schemas.common import Page, make_page
from services.permission import can_moderate, can_view_draft


class CommentService:
    """комментарии к статьям и их модерация"""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.comments = CommentRepository(session)
        self.articles = ArticleRepository(session)

    async def create(
        self,
        user: User,
        article_id: int,
        data: CommentCreate,
    ) -> Comment:
        article = await self.articles.get(article_id)
        if article is None or article.status != ArticleStatus.published:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Статья не найдена",
            )

        if data.parent_id is not None:
            parent = await self.comments.get(data.parent_id)
            if parent is None or parent.article_id != article.id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Родительский комментарий не найден",
                )
            if parent.status != CommentStatus.approved:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Ответить можно только на одобренный комментарий",
                )

        comment = await self.comments.create(
            content=data.content,
            article_id=article.id,
            author_id=user.id,
            parent_id=data.parent_id,
        )
        await self.session.commit()
        comment = await self.comments.get(comment.id)
        return comment

    async def list_for_article(
        self,
        article_id: int,
        viewer: User | None,
        page: int,
        size: int,
    ) -> Page[CommentRead]:
        article = await self.articles.get(article_id)
        if article is None or not can_view_draft(article, viewer):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Статья не найдена",
            )

        viewer_is_moderator = viewer is not None and can_moderate(viewer)
        comments, total = await self.comments.list_for_article(
            article_id=article_id,
            viewer_id=viewer.id if viewer is not None else None,
            viewer_is_moderator=viewer_is_moderator,
            page=page,
            size=size,
        )
        items = [CommentRead.model_validate(comment) for comment in comments]
        return make_page(items, total, page, size)

    async def get_comment(
        self,
        comment_id: int,
        viewer: User | None,
    ) -> Comment:
        comment = await self.comments.get(comment_id)
        if comment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Комментарий не найден",
            )
        if comment.status == CommentStatus.approved:
            return comment
        if viewer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Комментарий не найден",
            )
        if can_moderate(viewer) or viewer.id == comment.author_id:
            return comment

        article = await self.articles.get(comment.article_id)
        if article is not None and article.author_id == viewer.id:
            return comment
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Комментарий не найден",
        )

    async def update(
        self,
        user: User,
        comment_id: int,
        data: CommentUpdate,
    ) -> Comment:
        comment = await self.comments.get(comment_id)
        if comment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Комментарий не найден",
            )
        if comment.author_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Можно редактировать только свои комментарии",
            )

        comment.content = data.content
        comment.status = CommentStatus.pending
        comment.updated_at = utc_now()
        await self.session.commit()
        comment = await self.comments.get(comment.id)
        return comment

    async def delete(self, user: User, comment_id: int) -> None:
        comment = await self.comments.get(comment_id)
        if comment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Комментарий не найден",
            )
        article = await self.articles.get(comment.article_id)
        is_article_author = article is not None and article.author_id == user.id
        if not (can_moderate(user) or comment.author_id == user.id or is_article_author):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для удаления комментария",
            )

        await self.comments.delete(comment)
        await self.session.commit()

    async def moderate(
        self,
        moderator: User,
        comment_id: int,
        data: CommentModerate,
    ) -> Comment:
        if not can_moderate(moderator):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для модерации",
            )
        comment = await self.comments.get(comment_id)
        if comment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Комментарий не найден",
            )
        if comment.status == data.status:
            return comment

        comment.status = data.status
        comment.updated_at = utc_now()
        await self.session.commit()
        comment = await self.comments.get(comment.id)
        return comment

    async def list_moderation(
        self,
        moderator: User,
        article_id: int | None,
        status_filter: CommentStatus | None,
        page: int,
        size: int,
    ) -> Page[CommentRead]:
        if not can_moderate(moderator):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для модерации",
            )
        if article_id is not None:
            article = await self.articles.get(article_id)
            if article is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Статья не найдена",
                )

        comments, total = await self.comments.list_moderation(
            article_id=article_id,
            status=status_filter,
            page=page,
            size=size,
        )
        items = [CommentRead.model_validate(comment) for comment in comments]
        return make_page(items, total, page, size)
