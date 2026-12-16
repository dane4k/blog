from fastapi import Request
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from api.di import DbSession
from schemas.common import HealthStatus


async def health_check(request: Request, db: DbSession):
    """health check бд и редиса"""
    database_state = "ok"
    redis_state = "disabled"

    try:
        await db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        database_state = "error"

    redis = request.app.state.redis
    if redis is not None:
        try:
            await redis.ping()
            redis_state = "ok"
        except RedisError:
            redis_state = "error"

    payload = HealthStatus(
        status="ok" if database_state == "ok" else "error",
        database=database_state,
        redis=redis_state,
    )
    if database_state != "ok":
        return JSONResponse(
            status_code=503,
            content=payload.model_dump(),
        )
    return payload
