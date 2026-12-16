from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Like


class LikeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, article_id: int, user_id: int) -> Like | None:
        return await self.session.scalar(
            select(Like).where(
                Like.article_id == article_id,
                Like.user_id == user_id,
            )
        )

    async def create(self, article_id: int, user_id: int) -> Like:
        like = Like(article_id=article_id, user_id=user_id)
        self.session.add(like)
        await self.session.flush()
        return like

    async def delete(self, like: Like) -> None:
        await self.session.delete(like)

    async def count_for_article(self, article_id: int) -> int:
        return (
            await self.session.scalar(
                select(func.count(Like.id)).where(Like.article_id == article_id)
            )
            or 0
        )

    async def count(self) -> int:
        return await self.session.scalar(select(func.count(Like.id))) or 0
