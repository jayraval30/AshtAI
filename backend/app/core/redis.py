"""
Redis connection and cache manager.
Supports session caching, transit computation cache, and rate limit tracking.
"""
from typing import Optional
import redis.asyncio as aioredis
from app.config import settings

# Global async redis connection pool
redis_client: Optional[aioredis.Redis] = None

async def init_redis():
    """Initializes async Redis client."""
    global redis_client
    # TODO: Add connection error handling and retry policy
    redis_client = aioredis.from_url(settings.redis_url, decode_responses=True)

async def close_redis():
    """Closes Redis connection."""
    global redis_client
    if redis_client:
        await redis_client.close()

def get_redis() -> Optional[aioredis.Redis]:
    """Returns active Redis client."""
    return redis_client
