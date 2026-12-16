import asyncio
import json
import os

from redis.asyncio import Redis

from services.event import EVENTS_CHANNEL


async def listen() -> None:
    redis = Redis.from_url(
        os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        decode_responses=True,
    )
    pubsub = redis.pubsub()
    await pubsub.subscribe(EVENTS_CHANNEL)
    print(f"Слушаю канал {EVENTS_CHANNEL}")

    try:
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            data = json.loads(message["data"])
            print(json.dumps(data, ensure_ascii=False, indent=2))
    finally:
        await pubsub.aclose()
        await redis.aclose()


if __name__ == "__main__":
    asyncio.run(listen())
