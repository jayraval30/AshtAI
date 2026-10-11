"""
Rate limiting utilities using Redis token bucket or sliding window algorithms.
"""
from typing import Optional
from app.core.redis import get_redis

# TODO: Implement token bucket decrementing logic in Redis

async def check_rate_limit(key: str, max_requests: int = 60, window_seconds: int = 60) -> bool:
    """
    Checks whether a given key has exceeded its rate limit.
    """
    redis = get_redis()
    if not redis:
        return True # Fallback if redis unavailable in local dev

    try:
        current = await redis.incr(f"ratelimit:{key}")
        if current == 1:
            await redis.expire(f"ratelimit:{key}", window_seconds)
        return current <= max_requests
    except Exception:
        return True
