from fakeredis.aioredis import FakeRedis
from redis.exceptions import RedisError

from services.rate_limit import RateLimiter


class BrokenRedis:
    async def delete(self, *keys):
        raise RedisError("Redis недоступен")

    def pipeline(self, transaction=True):
        raise RedisError("Redis недоступен")


async def test_limiter_without_redis_is_noop():
    limiter = RateLimiter(None)

    await limiter.delete("key")
    assert await limiter.incr("counter", 60) == 0


async def test_limiter_counter_and_delete():
    redis = FakeRedis(decode_responses=True)
    limiter = RateLimiter(redis)

    assert await limiter.incr("counter", 60) == 1
    assert await limiter.incr("counter", 60) == 2
    assert 0 < await redis.ttl("counter") <= 60

    await limiter.delete("counter")
    assert await limiter.incr("counter", 60) == 1

    await redis.aclose()


async def test_limiter_handles_redis_errors():
    limiter = RateLimiter(BrokenRedis())

    await limiter.delete("key")
    assert await limiter.incr("counter", 60) == 0
