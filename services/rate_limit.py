import logging

from redis.asyncio import Redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)


class RateLimiter:
    def __init__(self, redis: Redis | None) -> None:
        self.redis = redis

    async def incr(self, key: str, ttl: int) -> int:
        if self.redis is None:
            return 0
        try:
            async with self.redis.pipeline(transaction=True) as pipe:
                pipe.incr(key)
                pipe.expire(key, ttl)
                result = await pipe.execute()
            return int(result[0])
        except RedisError:
            logger.warning("Не удалось увеличить счётчик Redis: %s", key)
            return 0

    async def delete(self, key: str) -> None:
        if self.redis is None:
            return
        try:
            await self.redis.delete(key)
        except RedisError:
            logger.warning("Не удалось удалить ключ Redis: %s", key)
