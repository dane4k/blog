from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Article, Category


class CategoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, category_id: int) -> Category | None:
        return await self.session.get(Category, category_id)

    async def get_by_name(self, name: str) -> Category | None:
        return await self.session.scalar(select(Category).where(Category.name == name))

    async def list(self) -> list[Category]:
        return list(await self.session.scalars(select(Category).order_by(Category.name)))

    async def create(
        self,
        name: str,
        description: str | None,
    ) -> Category:
        category = Category(name=name, description=description)
        self.session.add(category)
        await self.session.flush()
        return category

    async def count_articles(self, category_id: int) -> int:
        return (
            await self.session.scalar(
                select(func.count(Article.id)).where(Article.category_id == category_id)
            )
            or 0
        )

    async def count(self) -> int:
        return await self.session.scalar(select(func.count(Category.id))) or 0

    async def delete(self, category: Category) -> None:
        await self.session.delete(category)
