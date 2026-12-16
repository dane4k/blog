import pytest
import pytest_asyncio
from fakeredis.aioredis import FakeRedis
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.cmd.main import create_app
from core.config import Settings
from core.security import hash_password
from db.database import Base, enable_sqlite_foreign_keys
from models import Category, User, UserRole

TEST_PASSWORD = "Password123"


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        database_url="sqlite+aiosqlite://",
        redis_url="redis://localhost:6379/15",
        jwt_secret_key="test-secret-key-for-tests-only-so-bytes",
        access_token_expire_minutes=15,
        refresh_token_expire_days=7,
        login_rate_limit=5,
        login_rate_window_seconds=900,
        admin_username="",
        admin_email="",
        admin_password="",
        run_migrations=False,
        create_default_data=False,
    )


@pytest_asyncio.fixture
async def engine(test_settings):
    engine = create_async_engine(
        test_settings.database_url,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    enable_sqlite_foreign_keys(engine)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def session_factory(engine):
    return async_sessionmaker(
        engine,
        expire_on_commit=False,
        autoflush=False,
    )


@pytest_asyncio.fixture
async def app(test_settings, session_factory):
    application = create_app(test_settings)
    application.state.session_factory = session_factory
    fake_redis = FakeRedis(decode_responses=True)
    application.state.redis = fake_redis
    yield application
    await fake_redis.aclose()


@pytest_asyncio.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as http_client:
        yield http_client


@pytest.fixture
def create_user(session_factory):
    async def _create_user(
        username: str = "author",
        role: UserRole = UserRole.author,
        password: str = TEST_PASSWORD,
        email: str | None = None,
        is_active: bool = True,
    ) -> User:
        async with session_factory() as session:
            user = User(
                first_name="Иван",
                last_name="Петров",
                username=username,
                email=email or f"{username}@example.com",
                password_hash=hash_password(password),
                role=role,
                is_active=is_active,
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
            return user

    return _create_user


@pytest.fixture
def auth_headers(client):
    async def _auth_headers(
        username: str = "author",
        password: str = TEST_PASSWORD,
    ) -> dict[str, str]:
        response = await client.post(
            "/api/v1/auth/login",
            json={"login": username, "password": password},
        )
        assert response.status_code == 200, response.text
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _auth_headers


@pytest.fixture
def register_user(client):
    async def _register_user(
        username: str = "author",
        password: str = TEST_PASSWORD,
        email: str | None = None,
        first_name: str = "Иван",
        last_name: str = "Петров",
    ) -> dict:
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "first_name": first_name,
                "last_name": last_name,
                "username": username,
                "email": email or f"{username}@example.com",
                "password": password,
            },
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _register_user


@pytest.fixture
def create_category(session_factory):
    async def _create_category(
        name: str = "Технологии", description: str | None = "О технологиях"
    ) -> Category:
        async with session_factory() as session:
            category = Category(name=name, description=description)
            session.add(category)
            await session.commit()
            await session.refresh(category)
            return category

    return _create_category


@pytest.fixture
def create_article(client):
    async def _create_article(
        headers: dict[str, str],
        category_id: int,
        title: str = "Заметка",
        content: str = "Хороший материал, всё понятно.",
        status: str = "draft",
        **extra,
    ) -> dict:
        payload = {
            "title": title,
            "content": content,
            "category_id": category_id,
            "status": status,
            **extra,
        }
        response = await client.post(
            "/api/v1/articles",
            json=payload,
            headers=headers,
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create_article


@pytest.fixture
def admin_headers(create_user, auth_headers):
    async def _admin_headers() -> dict[str, str]:
        await create_user(
            username="admin",
            role=UserRole.admin,
            email="admin@example.com",
        )
        return await auth_headers("admin")

    return _admin_headers


@pytest.fixture
def moderator_headers(create_user, auth_headers):
    async def _moderator_headers() -> dict[str, str]:
        await create_user(
            username="moderator",
            role=UserRole.moderator,
            email="moderator@example.com",
        )
        return await auth_headers("moderator")

    return _moderator_headers
