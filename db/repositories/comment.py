from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models import Comment, CommentStatus


class CommentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, comment_id: int) -> Comment | None:
        return await self.session.scalar(
            select(Comment).options(selectinload(Comment.author)).where(Comment.id == comment_id)
        )

    async def list_for_article(
        self,
        article_id: int,
        viewer_id: int | None,
        viewer_is_moderator: bool,
        page: int,
        size: int,
    ) -> tuple[list[Comment], int]:
        filters = [Comment.article_id == article_id]
        if not viewer_is_moderator:
            if viewer_id is None:
                filters.append(Comment.status == CommentStatus.approved)
            else:
                filters.append(
                    or_(
                        Comment.status == CommentStatus.approved,
                        Comment.author_id == viewer_id,
                    )
                )

        count_query = select(func.count(Comment.id)).where(*filters)
        list_query = (
            select(Comment)
            .options(selectinload(Comment.author))
            .where(*filters)
            .order_by(Comment.created_at.asc(), Comment.id.asc())
            .offset((page - 1) * size)
            .limit(size)
        )
        total = await self.session.scalar(count_query) or 0
        comments = list(await self.session.scalars(list_query))
        return comments, total

    async def list_moderation(
        self,
        article_id: int | None,
        status: CommentStatus | None,
        page: int,
        size: int,
    ) -> tuple[list[Comment], int]:
        filters = []
        if article_id is not None:
            filters.append(Comment.article_id == article_id)
        if status is not None:
            filters.append(Comment.status == status)

        count_query = select(func.count(Comment.id))
        list_query = select(Comment).options(selectinload(Comment.author))
        if filters:
            count_query = count_query.where(*filters)
            list_query = list_query.where(*filters)

        total = await self.session.scalar(count_query) or 0
        comments = list(
            await self.session.scalars(
                list_query.order_by(Comment.created_at.asc(), Comment.id.asc())
                .offset((page - 1) * size)
                .limit(size)
            )
        )
        return comments, total

    async def create(self, **values) -> Comment:
        comment = Comment(**values)
        self.session.add(comment)
        await self.session.flush()
        return comment

    async def count_for_article(
        self,
        article_id: int,
        status: CommentStatus | None = None,
    ) -> int:
        query = select(func.count(Comment.id)).where(Comment.article_id == article_id)
        if status is not None:
            query = query.where(Comment.status == status)
        return await self.session.scalar(query) or 0

    async def count(self, status: CommentStatus | None = None) -> int:
        query = select(func.count(Comment.id))
        if status is not None:
            query = query.where(Comment.status == status)
        return await self.session.scalar(query) or 0

    async def delete(self, comment: Comment) -> None:
        await self.session.delete(comment)
