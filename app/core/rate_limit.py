"""Simple fixed-window rate limiter backed by Redis.

If Redis is unreachable the limiter fails open (logs a warning and lets the
request through) so an infrastructure problem never locks every user out.
"""

import contextlib
import logging

from redis.exceptions import RedisError

from app.core.config import settings
from app.core.exceptions import TooManyRequestsError
from app.core.redis import redis_client

logger = logging.getLogger("app.rate_limit")


async def hit(key: str, limit: int, window_seconds: int) -> None:
    if not settings.RATE_LIMIT_ENABLED:
        return
    try:
        pipe = redis_client.pipeline()
        pipe.incr(key)
        pipe.expire(key, window_seconds, nx=True)
        count, _ = await pipe.execute()
    except RedisError:
        logger.warning("Rate limiter unavailable (Redis error); allowing request")
        return
    if count > limit:
        raise TooManyRequestsError("Too many login attempts, try again later")


async def reset(key: str) -> None:
    if not settings.RATE_LIMIT_ENABLED:
        return
    with contextlib.suppress(RedisError):
        await redis_client.delete(key)
