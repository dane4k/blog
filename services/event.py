import json
import logging
from datetime import UTC, datetime
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)

EVENTS_CHANNEL = "blog:events"


class EventProducer:
    def __init__(self, redis: Redis | None) -> None:
        self.redis = redis

    async def publish(self, event_type: str, payload: dict[str, Any]) -> None:
        if self.redis is None:
            return
        message = {
            "type": event_type,
            "occurred_at": datetime.now(UTC).isoformat(),
            "payload": payload,
        }
        try:
            await self.redis.publish(
                EVENTS_CHANNEL,
                json.dumps(message, ensure_ascii=False),
            )
        except RedisError:
            logger.warning("Не удалось отправить событие %s", event_type)
