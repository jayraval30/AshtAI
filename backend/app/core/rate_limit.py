"""
In-Memory and Redis Pluggable Rate Limiter.
Uses in-memory window counters by default with zero dependencies.
Automatically switches to Redis token/window counter when REDIS_URL is configured.
Supports max_requests <= 0 as unlimited.
"""
import time
from typing import Dict, Tuple

from app.core.redis import get_redis

# In-memory tracking: key -> (current_count, reset_timestamp)
_memory_counters: Dict[str, Tuple[int, float]] = {}


async def peek_rate_limit(
    key: str,
    max_requests: int = 60,
    window_seconds: int = 60,
) -> bool:
    """
    Checks whether a given key is still below its rate limit WITHOUT incrementing it.
    Returns True if allowed (including when max_requests <= 0), False if limit reached.
    """
    if max_requests <= 0:
        return True

    redis = get_redis()
    if redis:
        try:
            raw = await redis.get(f"ratelimit:{key}")
            current = int(raw) if raw is not None else 0
            return current < max_requests
        except Exception:
            pass  # Fall back to in-memory counter

    now = time.time()
    counter_info = _memory_counters.get(key)
    if not counter_info or now > counter_info[1]:
        return True

    current_count, _ = counter_info
    return current_count < max_requests


async def increment_rate_limit(key: str, window_seconds: int = 60) -> int:
    """
    Increments the rate limit counter for a key after a billable/quota-consuming action succeeds.
    """
    redis = get_redis()
    if redis:
        try:
            current = await redis.incr(f"ratelimit:{key}")
            if current == 1:
                await redis.expire(f"ratelimit:{key}", window_seconds)
            return int(current)
        except Exception:
            pass  # Fall back to in-memory counter

    now = time.time()
    counter_info = _memory_counters.get(key)
    if not counter_info or now > counter_info[1]:
        _memory_counters[key] = (1, now + window_seconds)
        return 1

    current_count, reset_time = counter_info
    new_count = current_count + 1
    _memory_counters[key] = (new_count, reset_time)
    return new_count


async def check_rate_limit(
    key: str,
    max_requests: int = 60,
    window_seconds: int = 60,
) -> bool:
    """
    Checks and increments a key's rate limit atomically.
    Returns True if allowed (including when max_requests <= 0), False if limit exceeded.
    """
    if max_requests <= 0:
        return True

    redis = get_redis()
    if redis:
        try:
            current = await redis.incr(f"ratelimit:{key}")
            if current == 1:
                await redis.expire(f"ratelimit:{key}", window_seconds)
            return current <= max_requests
        except Exception:
            pass  # Fall back to in-memory counter

    now = time.time()
    counter_info = _memory_counters.get(key)

    if not counter_info or now > counter_info[1]:
        _memory_counters[key] = (1, now + window_seconds)
        return True

    current_count, reset_time = counter_info
    if current_count < max_requests:
        _memory_counters[key] = (current_count + 1, reset_time)
        return True

    return False
