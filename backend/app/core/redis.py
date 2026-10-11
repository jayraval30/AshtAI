"""
Optional Redis connection and client manager.
Initializes Redis connection only when REDIS_URL is explicitly configured.
Default setup runs 100% in-process without Redis.
"""
from typing import Optional
import logging
from app.config import settings

logger = logging.getLogger(__name__)

# Global async redis client
redis_client = None

async def init_redis():
    """Initializes async Redis client if REDIS_URL is provided."""
    global redis_client
    if not settings.redis_url or not settings.redis_url.strip():
        logger.info("REDIS_URL is not set. Operating in memory-only mode without Redis.")
        redis_client = None
        return

    try:
        import redis.asyncio as aioredis
        redis_client = aioredis.from_url(settings.redis_url.strip(), decode_responses=True)
        # Test connection
        await redis_client.ping()
        logger.info("Connected to Redis at %s", settings.redis_url)
    except Exception as e:
        logger.warning("Redis connection failed (%s). Falling back to in-memory cache.", e)
        redis_client = None

async def close_redis():
    """Closes Redis connection if open."""
    global redis_client
    if redis_client:
        try:
            await redis_client.close()
        except Exception:
            pass
        redis_client = None

def get_redis():
    """Returns active Redis client or None."""
    return redis_client
