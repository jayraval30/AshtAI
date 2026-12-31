"""
Open-Meteo Geocoding API async client with 24-hour in-memory LRU cache.

Free, keyless geocoding endpoint:
  https://geocoding-api.open-meteo.com/v1/search?name=<q>&count=10&language=en&format=json
"""
from __future__ import annotations

from typing import Any, Dict, List

import httpx
from cachetools import TTLCache

OPEN_METEO_GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
GEOCODING_TIMEOUT_SECONDS = 5.0
GEOCODING_CACHE_TTL_SECONDS = 86400  # 24 hours
GEOCODING_CACHE_MAXSIZE = 2048

# 24h in-memory LRU+TTL cache keyed by lowercased query string
_geocode_cache: TTLCache[str, List[Dict[str, Any]]] = TTLCache(
    maxsize=GEOCODING_CACHE_MAXSIZE,
    ttl=GEOCODING_CACHE_TTL_SECONDS,
)


def clear_geocoding_cache() -> None:
    """Clear the in-memory Open-Meteo geocoding cache (primarily for tests)."""
    _geocode_cache.clear()


def _create_http_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=GEOCODING_TIMEOUT_SECONDS)


async def fetch_open_meteo_places(
    query: str,
    *,
    count: int = 10,
) -> List[Dict[str, Any]]:
    """
    Query Open-Meteo Geocoding API asynchronously with a 5s timeout and
    cache successful responses in memory (LRU, 24h) keyed by lowercased query.

    Returns normalized place dicts with:
      id, name, admin1, country, latitude, longitude, timezone
    Raises httpx.HTTPError / ValueError on transport, HTTP, or payload errors.
    """
    cleaned = query.strip()
    if not cleaned:
        return []

    cache_key = cleaned.lower()
    cached = _geocode_cache.get(cache_key)
    if cached is not None:
        return [dict(item) for item in cached[:count]]

    params: Dict[str, Any] = {
        "name": cleaned,
        "count": max(1, min(count, 20)),
        "language": "en",
        "format": "json",
    }

    async with _create_http_client() as client:
        resp = await client.get(OPEN_METEO_GEOCODING_URL, params=params)
        resp.raise_for_status()
        payload = resp.json()

    if not isinstance(payload, dict):
        raise ValueError("Unexpected Open-Meteo geocoding payload type")

    raw_results = payload.get("results") or []
    if not isinstance(raw_results, list):
        raise ValueError("Unexpected Open-Meteo geocoding 'results' field")

    normalized: List[Dict[str, Any]] = []
    for item in raw_results:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        lat = item.get("latitude")
        lon = item.get("longitude")
        if not name or lat is None or lon is None:
            continue
        normalized.append(
            {
                "id": item.get("id"),
                "name": name,
                "admin1": str(item["admin1"]).strip() if item.get("admin1") else None,
                "country": str(item.get("country") or "").strip(),
                "latitude": float(lat),
                "longitude": float(lon),
                "timezone": str(item["timezone"]).strip() if item.get("timezone") else "",
            }
        )

    _geocode_cache[cache_key] = normalized
    return [dict(item) for item in normalized[:count]]
