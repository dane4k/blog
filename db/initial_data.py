import asyncio

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import Settings
from core.security import hash_password
from models import Category, User, UserRole

DEFAULT_CATEGORIES = (
    ("Технологии", "Компьютеры, гаджеты и IT"),
    ("Наука", "Наука и исследования"),
    ("Культура", "Книги, музыка, кино"),
    ("Путешествия", "Поездки и маршруты"),
    ("Здоровье", "Здоровье и привычки"),
)


async def add_default_categories(session: AsyncSession) -> None:
    count = await session.scalar(select(func.count(Category.id)))
    if count:
        return

    session.add_all(
        Category(name=name, description=description) for name, description in DEFAULT_CATEGORIES
    )
    await session.commit()


async def create_admin_from_env(session: AsyncSession, settings: Settings) -> None:
    username = settings.admin_username.strip().lower()
    email = settings.admin_email.strip().lower()
    password = settings.admin_password
    if not (username and email and password):
        return

    existing = await session.scalar(
        select(User).where(or_(User.username == username, User.email == email))
    )
    if existing is not None:
        return

    password_hash = await asyncio.to_thread(hash_password, password)
    session.add(
        User(
            first_name="Администратор",
            last_name="Пользователь",
            username=username,
            email=email,
            password_hash=password_hash,
            role=UserRole.admin,
        )
    )
    await session.commit()
