from sqlalchemy.ext.asyncio import AsyncSession

from db.repositories.article import ArticleRepository
from db.repositories.category import CategoryRepository
from db.repositories.comment import CommentRepository
from db.repositories.like import LikeRepository
from db.repositories.user import UserRepository
from models import ArticleStatus, CommentStatus
from schemas.user import AdminStats


class AdminService:
    def __init__(self, session: AsyncSession) -> None:
        self.users = UserRepository(session)
        self.categories = CategoryRepository(session)
        self.articles = ArticleRepository(session)
        self.comments = CommentRepository(session)
        self.likes = LikeRepository(session)

    async def statistics(self) -> AdminStats:
        return AdminStats(
            users_total=await self.users.count(),
            categories_total=await self.categories.count(),
            articles_total=await self.articles.count(),
            articles_published=await self.articles.count(ArticleStatus.published),
            comments_total=await self.comments.count(),
            comments_pending=await self.comments.count(CommentStatus.pending),
            likes_total=await self.likes.count(),
        )
