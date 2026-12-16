from api.di import (
    AdminUser,
    CategoryServiceDep,
    PositiveIntPath,
)
from models import Category
from schemas.category import (
    CategoryCreate,
    CategoryRead,
    CategoryUpdate,
)


async def list_categories(
    service: CategoryServiceDep,
) -> list[CategoryRead]:
    return await service.list_categories()


async def read_category(
    category_id: PositiveIntPath,
    service: CategoryServiceDep,
) -> Category:
    return await service.get_category(category_id)


async def create_category(
    data: CategoryCreate,
    _admin: AdminUser,
    service: CategoryServiceDep,
) -> Category:
    return await service.create(data)


async def update_category(
    category_id: PositiveIntPath,
    data: CategoryUpdate,
    _admin: AdminUser,
    service: CategoryServiceDep,
) -> Category:
    return await service.update(category_id, data)


async def delete_category(
    category_id: PositiveIntPath,
    _admin: AdminUser,
    service: CategoryServiceDep,
) -> None:
    await service.delete(category_id)
