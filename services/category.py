from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from core.time import utc_now
from db.repositories.category import CategoryRepository
from models import Category
from schemas.category import (
    CategoryCreate,
    CategoryRead,
    CategoryUpdate,
)


class CategoryService:
    """справочник категорий статей"""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.categories = CategoryRepository(session)

    async def list_categories(self) -> list[CategoryRead]:
        categories = await self.categories.list()
        return [CategoryRead.model_validate(category) for category in categories]

    async def get_category(self, category_id: int) -> Category:
        category = await self.categories.get(category_id)
        if category is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Категория не найдена",
            )
        return category

    async def create(self, data: CategoryCreate) -> Category:
        if await self.categories.get_by_name(data.name) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Категория с таким названием уже существует",
            )

        category = await self.categories.create(
            name=data.name,
            description=data.description,
        )
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Категория с таким названием уже существует",
            ) from exc

        await self.session.refresh(category)
        return category

    async def update(
        self,
        category_id: int,
        data: CategoryUpdate,
    ) -> Category:
        category = await self.get_category(category_id)
        updates = data.model_dump(exclude_unset=True)
        if "name" in updates:
            if updates["name"] is None:
                updates.pop("name")
            elif updates["name"] != category.name:
                existing = await self.categories.get_by_name(updates["name"])
                if existing is not None and existing.id != category.id:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Категория с таким названием уже существует",
                    )

        if not updates:
            return category

        for field, value in updates.items():
            setattr(category, field, value)
        category.updated_at = utc_now()
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Категория с таким названием уже существует",
            ) from exc

        await self.session.refresh(category)
        return category

    async def delete(self, category_id: int) -> None:
        category = await self.get_category(category_id)
        articles_count = await self.categories.count_articles(category_id)
        if articles_count:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Нельзя удалить категорию, в которой есть статьи",
            )

        await self.categories.delete(category)
        await self.session.commit()
