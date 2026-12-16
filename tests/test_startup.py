from dataclasses import replace

from fakeredis.aioredis import FakeRedis
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

import app.cmd.main as main_module
from app.cmd.main import create_app
from core.security import check_password
from db.initial_data import (
    DEFAULT_CATEGORIES,
    add_default_categories,
    create_admin_from_env,
)
from models import Category, User, UserRole


async def test_startup_creates_database_runs_migrations_and_adds_defaults(
    tmp_path,
    monkeypatch,
    test_settings,
):
    db_path = tmp_path / "startup.db"
    settings = replace(
        test_settings,
        database_url=f"sqlite+aiosqlite:///{db_path.as_posix()}",
        admin_username="Admin",
        admin_email="Admin@Example.com",
        admin_password="Admin12345",
        run_migrations=True,
        create_default_data=True,
    )
    fake_redis = FakeRedis(decode_responses=True)

    async def fake_create_redis(url: str) -> FakeRedis:
        return fake_redis

    monkeypatch.setattr(main_module, "create_redis", fake_create_redis)
    application = create_app(settings)

    async with application.router.lifespan_context(application):
        assert db_path.exists()
        async with application.state.session_factory() as session:
            count = await session.scalar(select(func.count(Category.id)))
            assert count == len(DEFAULT_CATEGORIES)
            admin = await session.scalar(select(User).where(User.username == "admin"))
            assert admin is not None
            assert admin.email == "admin@example.com"
            assert admin.role == UserRole.admin
            assert check_password("Admin12345", admin.password_hash)

            await add_default_categories(session)
            await create_admin_from_env(session, settings)
            repeated = await session.scalar(select(func.count(Category.id)))
            admins = await session.scalar(
                select(func.count(User.id)).where(User.role == UserRole.admin)
            )
            assert repeated == count
            assert admins == 1

        transport = ASGITransport(app=application)
        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            health = await client.get("/health")
            categories = await client.get("/api/v1/categories")
            login = await client.post(
                "/api/v1/auth/login",
                json={"login": "admin", "password": "Admin12345"},
            )

        assert health.status_code == 200
        assert health.json() == {
            "status": "ok",
            "database": "ok",
            "redis": "ok",
        }
        assert categories.status_code == 200
        assert len(categories.json()) == len(DEFAULT_CATEGORIES)
        assert login.status_code == 200


async def test_create_admin_skips_incomplete_settings(session_factory, test_settings):
    async with session_factory() as session:
        await create_admin_from_env(
            session,
            replace(test_settings, admin_username="admin", admin_password="Admin12345"),
        )
        count = await session.scalar(select(func.count(User.id)))

    assert count == 0
