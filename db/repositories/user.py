from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import User, UserRole


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_username(self, username: str) -> User | None:
        return await self.session.scalar(select(User).where(User.username == username))

    async def get_by_email(self, email: str) -> User | None:
        return await self.session.scalar(select(User).where(User.email == email))

    async def get_by_login(self, login: str) -> User | None:
        return await self.session.scalar(
            select(User).where(or_(User.username == login, User.email == login))
        )

    async def create(self, **values) -> User:
        user = User(**values)
        self.session.add(user)
        await self.session.flush()
        return user

    async def list(
        self,
        search: str | None,
        role: UserRole | None,
        offset: int,
        limit: int,
    ) -> tuple[list[User], int]:
        filters = []
        if search:
            term = search.strip()
            filters.append(
                or_(
                    User.username.icontains(term, autoescape=True),
                    User.email.icontains(term, autoescape=True),
                    User.first_name.icontains(term, autoescape=True),
                    User.last_name.icontains(term, autoescape=True),
                )
            )
        if role is not None:
            filters.append(User.role == role)

        count_query = select(func.count(User.id))
        list_query = select(User)
        if filters:
            count_query = count_query.where(*filters)
            list_query = list_query.where(*filters)

        total = await self.session.scalar(count_query) or 0
        users = list(
            await self.session.scalars(list_query.order_by(User.id).offset(offset).limit(limit))
        )
        return users, total

    async def count(self) -> int:
        return await self.session.scalar(select(func.count(User.id))) or 0

    async def delete(self, user: User) -> None:
        await self.session.delete(user)
