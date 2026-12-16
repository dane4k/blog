import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.router import api_router, health_router
from api.validation import register_validation_handler
from core.config import Settings
from db.database import create_db_engine, create_session_factory, run_migrations
from db.initial_data import add_default_categories, create_admin_from_env
from db.redis import create_redis


@asynccontextmanager
async def lifespan(app: FastAPI):
    """запуск БД и Redis + graceful shutdown"""
    settings: Settings = app.state.settings

    if settings.run_migrations:
        await asyncio.to_thread(run_migrations, settings)

    engine = create_db_engine(settings)
    session_factory = create_session_factory(engine)
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.redis = await create_redis(settings.redis_url)

    if settings.create_default_data:
        async with session_factory() as session:
            await add_default_categories(session)
            await create_admin_from_env(session, settings)

    try:
        yield
    finally:
        redis = app.state.redis
        if redis is not None:
            await redis.aclose()
        await engine.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    """создание инстанса приложения"""
    settings = settings or Settings()
    app = FastAPI(
        title=settings.project_name,
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.engine = None
    app.state.session_factory = None
    app.state.redis = None

    register_validation_handler(app)
    app.include_router(health_router)
    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
