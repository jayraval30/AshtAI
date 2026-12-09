"""
In-Memory and Redis Pluggable Rate Limiter.
Uses in-memory window counters by default with zero dependencies.
Automatically switches to Redis token/window counter when REDIS_URL is configured.
"""
import time
from typing import Dict, Tuple

from app.core.redis import get_redis

# In-memory tracking: key -> (current_count, reset_timestamp)
_memory_counters: Dict[str, Tuple[int, float]] = {}

async def check_rate_limit(key: str, max_requests: int = 60, window_seconds: int = 60) -> bool:
    """
    Checks whether a given key has exceeded its rate limit.
    Uses Redis if available, else in-memory sliding window.
    """
    redis = get_redis()
    if redis:
        try:
            current = await redis.incr(f"ratelimit:{key}")
            if current == 1:
                await redis.expire(f"ratelimit:{key}", window_seconds)
            return current <= max_requests
        except Exception:
            pass  # Fall back to in-memory counter

    # In-memory counter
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
