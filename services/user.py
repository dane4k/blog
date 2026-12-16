from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.time import utc_now
from db.repositories.user import UserRepository
from models import User, UserRole
from schemas.common import Page, make_page
from schemas.user import (
    UserAdminRead,
    UserRoleUpdate,
    UserUpdate,
)


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def get_public(self, user_id: int) -> User:
        user = await self.users.get(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Пользователь не найден",
            )
        return user

    async def update_me(self, user: User, data: UserUpdate) -> User:
        updates = data.model_dump(exclude_unset=True)
        for field in ("first_name", "last_name"):
            if field in updates and updates[field] is None:
                updates.pop(field)

        if not updates:
            return user

        for field, value in updates.items():
            setattr(user, field, value)
        user.updated_at = utc_now()
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def list_users(
        self,
        search: str | None,
        role: UserRole | None,
        page: int,
        size: int,
    ) -> Page[UserAdminRead]:
        users, total = await self.users.list(
            search=search,
            role=role,
            offset=(page - 1) * size,
            limit=size,
        )
        items = [UserAdminRead.model_validate(user) for user in users]
        return make_page(items, total, page, size)

    async def change_role(
        self,
        admin: User,
        user_id: int,
        data: UserRoleUpdate,
    ) -> User:
        target = await self.users.get(user_id)
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Пользователь не найден",
            )
        if target.id == admin.id and data.role != UserRole.admin:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Администратор не может снять роль с себя",
            )

        target.role = data.role
        target.updated_at = utc_now()
        await self.session.commit()
        await self.session.refresh(target)
        return target
