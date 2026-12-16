from fastapi import Query

from api.di import (
    AdminServiceDep,
    AdminUser,
    PositiveIntPath,
    UserServiceDep,
)
from models import User, UserRole
from schemas.common import Page
from schemas.user import (
    AdminStats,
    UserAdminRead,
    UserRoleUpdate,
)


async def list_users(
    _admin: AdminUser,
    service: UserServiceDep,
    search: str | None = Query(None, min_length=1, max_length=100),
    role: UserRole | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> Page[UserAdminRead]:
    return await service.list_users(search, role, page, size)


async def change_user_role(
    user_id: PositiveIntPath,
    data: UserRoleUpdate,
    admin: AdminUser,
    service: UserServiceDep,
) -> User:
    return await service.change_role(admin, user_id, data)


async def read_statistics(
    _admin: AdminUser,
    service: AdminServiceDep,
) -> AdminStats:
    return await service.statistics()
