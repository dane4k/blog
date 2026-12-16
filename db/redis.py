import logging

from redis.asyncio import Redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)


async def create_redis(url: str) -> Redis | None:
    client = Redis.from_url(
        url,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )
    try:
        await client.ping()
    except RedisError:
        await client.aclose()
        logger.warning(
            "Redis недоступен",
        )
        return None
    return client
