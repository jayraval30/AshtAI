"""
Pluggable Cache Manager.
Provides an in-process memory cache as default with zero external dependencies.
Seamlessly falls back or switches to Redis when REDIS_URL is configured.
"""
import time
from typing import Any, Optional

from cachetools import TTLCache

from app.core.redis import get_redis

# Default in-process TTL cache: 5000 items, default 1 hour TTL
_memory_cache: TTLCache = TTLCache(maxsize=5000, ttl=3600)
_expiry_tracker = {}

async def cache_get(key: str) -> Optional[Any]:
    """Retrieves value from Redis if available, otherwise from in-process memory."""
    redis = get_redis()
    if redis:
        try:
            return await redis.get(key)
        except Exception:
            pass

    # Check in-memory cache
    if key in _memory_cache:
        # Check custom expiry if set
        if key in _expiry_tracker and time.time() > _expiry_tracker[key]:
            _memory_cache.pop(key, None)
            _expiry_tracker.pop(key, None)
            return None
        return _memory_cache.get(key)
    return None

async def cache_set(key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
    """Stores value in Redis if available, otherwise in in-process memory cache."""
    redis = get_redis()
    if redis:
        try:
            if ttl_seconds:
                await redis.set(key, str(value), ex=ttl_seconds)
            else:
                await redis.set(key, str(value))
            return
        except Exception:
            pass

    # Store in memory
    _memory_cache[key] = value
    if ttl_seconds:
        _expiry_tracker[key] = time.time() + ttl_seconds
    elif key in _expiry_tracker:
        _expiry_tracker.pop(key, None)

async def cache_delete(key: str) -> None:
    """Deletes key from Redis and in-process cache."""
    redis = get_redis()
    if redis:
        try:
            await redis.delete(key)
        except Exception:
            pass
    _memory_cache.pop(key, None)
    _expiry_tracker.pop(key, None)
