"""
Place Search & Resolution Service.

Searches worldwide cities, towns, and villages via the free Open-Meteo
Geocoding API (cached in memory for 24h) and falls back to the local
PostgreSQL `places` table + embedded catalog + `timezonefinder` if the
external API fails.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

from cachetools import TTLCache
from fastapi import HTTPException, status
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from timezonefinder import TimezoneFinder

from app.models.place import Place
from app.services.geocoding import fetch_open_meteo_places

logger = logging.getLogger(__name__)

_tf_instance: Optional[TimezoneFinder] = None

# Cache resolved PlaceOut objects by place_id so Panchang / other callers
# can resolve "openmeteo:<id>" selections cleanly for 24h.
_place_by_id_cache: TTLCache[str, Dict[str, Any]] = TTLCache(maxsize=4096, ttl=86400)


def clear_place_id_cache() -> None:
    """Clear resolved place-by-id cache (primarily for tests)."""
    _place_by_id_cache.clear()


def _get_timezone_finder() -> TimezoneFinder:
    global _tf_instance
    if _tf_instance is None:
        _tf_instance = TimezoneFinder()
    return _tf_instance


def resolve_timezone(lat: float, lon: float, fallback: str = "UTC") -> str:
    """Resolves the IANA timezone for (lat, lon) offline via timezonefinder."""
    tz = _get_timezone_finder().timezone_at(lat=lat, lng=lon)
    return tz or fallback or "UTC"


class PlaceOut(BaseModel):
    id: str = ""
    name: str
    lat: float
    lon: float
    timezone: str


def _slugify_place(name: str, country: str = "", prefix: str = "offline") -> str:
    raw = f"{name}-{country}".strip().lower() if country else name.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")
    return f"{prefix}:{slug}"


# Embedded offline GeoNames city catalog (fallback when external geocoding fails)
DEFAULT_OFFLINE_PLACES: List[Dict[str, Any]] = [
    {"name": "Ahmedabad", "state": "Gujarat", "country": "India", "lat": 23.0225, "long": 72.5714, "timezone": "Asia/Kolkata"},
    {"name": "Surat", "state": "Gujarat", "country": "India", "lat": 21.1702, "long": 72.8311, "timezone": "Asia/Kolkata"},
    {"name": "Vadodara", "state": "Gujarat", "country": "India", "lat": 22.3072, "long": 73.1812, "timezone": "Asia/Kolkata"},
    {"name": "Rajkot", "state": "Gujarat", "country": "India", "lat": 22.3039, "long": 70.8022, "timezone": "Asia/Kolkata"},
    {"name": "Bhavnagar", "state": "Gujarat", "country": "India", "lat": 21.7645, "long": 72.1519, "timezone": "Asia/Kolkata"},
    {"name": "Jamnagar", "state": "Gujarat", "country": "India", "lat": 22.4707, "long": 70.0577, "timezone": "Asia/Kolkata"},
    {"name": "Junagadh", "state": "Gujarat", "country": "India", "lat": 21.5222, "long": 70.4579, "timezone": "Asia/Kolkata"},
    {"name": "Gandhinagar", "state": "Gujarat", "country": "India", "lat": 23.2156, "long": 72.6369, "timezone": "Asia/Kolkata"},
    {"name": "Anand", "state": "Gujarat", "country": "India", "lat": 22.5645, "long": 72.9289, "timezone": "Asia/Kolkata"},
    {"name": "Nadiad", "state": "Gujarat", "country": "India", "lat": 22.6916, "long": 72.8634, "timezone": "Asia/Kolkata"},
    {"name": "Bhuj", "state": "Gujarat", "country": "India", "lat": 23.2420, "long": 69.6669, "timezone": "Asia/Kolkata"},
    {"name": "Mehsana", "state": "Gujarat", "country": "India", "lat": 23.5880, "long": 72.3693, "timezone": "Asia/Kolkata"},
    {"name": "Navsari", "state": "Gujarat", "country": "India", "lat": 20.9467, "long": 72.9520, "timezone": "Asia/Kolkata"},
    {"name": "Mumbai", "state": "Maharashtra", "country": "India", "lat": 19.0760, "long": 72.8777, "timezone": "Asia/Kolkata"},
    {"name": "Pune", "state": "Maharashtra", "country": "India", "lat": 18.5204, "long": 73.8567, "timezone": "Asia/Kolkata"},
    {"name": "Nagpur", "state": "Maharashtra", "country": "India", "lat": 21.1458, "long": 79.0882, "timezone": "Asia/Kolkata"},
    {"name": "Nashik", "state": "Maharashtra", "country": "India", "lat": 19.9975, "long": 73.7898, "timezone": "Asia/Kolkata"},
    {"name": "New Delhi", "state": "Delhi", "country": "India", "lat": 28.6139, "long": 77.2090, "timezone": "Asia/Kolkata"},
    {"name": "Delhi", "state": "Delhi", "country": "India", "lat": 28.6519, "long": 77.2315, "timezone": "Asia/Kolkata"},
    {"name": "Bengaluru", "state": "Karnataka", "country": "India", "lat": 12.9716, "long": 77.5946, "timezone": "Asia/Kolkata"},
    {"name": "Mysuru", "state": "Karnataka", "country": "India", "lat": 12.2958, "long": 76.6394, "timezone": "Asia/Kolkata"},
    {"name": "Hyderabad", "state": "Telangana", "country": "India", "lat": 17.3850, "long": 78.4867, "timezone": "Asia/Kolkata"},
    {"name": "Chennai", "state": "Tamil Nadu", "country": "India", "lat": 13.0827, "long": 80.2707, "timezone": "Asia/Kolkata"},
    {"name": "Coimbatore", "state": "Tamil Nadu", "country": "India", "lat": 11.0168, "long": 76.9558, "timezone": "Asia/Kolkata"},
    {"name": "Madurai", "state": "Tamil Nadu", "country": "India", "lat": 9.9252, "long": 78.1198, "timezone": "Asia/Kolkata"},
    {"name": "Kolkata", "state": "West Bengal", "country": "India", "lat": 22.5726, "long": 88.3639, "timezone": "Asia/Kolkata"},
    {"name": "Jaipur", "state": "Rajasthan", "country": "India", "lat": 26.9124, "long": 75.7873, "timezone": "Asia/Kolkata"},
    {"name": "Udaipur", "state": "Rajasthan", "country": "India", "lat": 24.5854, "long": 73.7125, "timezone": "Asia/Kolkata"},
    {"name": "Jodhpur", "state": "Rajasthan", "country": "India", "lat": 26.2389, "long": 73.0243, "timezone": "Asia/Kolkata"},
    {"name": "Lucknow", "state": "Uttar Pradesh", "country": "India", "lat": 26.8467, "long": 80.9462, "timezone": "Asia/Kolkata"},
    {"name": "Varanasi", "state": "Uttar Pradesh", "country": "India", "lat": 25.3176, "long": 82.9739, "timezone": "Asia/Kolkata"},
    {"name": "Kanpur", "state": "Uttar Pradesh", "country": "India", "lat": 26.4499, "long": 80.3319, "timezone": "Asia/Kolkata"},
    {"name": "Agra", "state": "Uttar Pradesh", "country": "India", "lat": 27.1767, "long": 78.0081, "timezone": "Asia/Kolkata"},
    {"name": "Prayagraj", "state": "Uttar Pradesh", "country": "India", "lat": 25.4358, "long": 81.8463, "timezone": "Asia/Kolkata"},
    {"name": "Ayodhya", "state": "Uttar Pradesh", "country": "India", "lat": 26.7922, "long": 82.1998, "timezone": "Asia/Kolkata"},
    {"name": "Ujjain", "state": "Madhya Pradesh", "country": "India", "lat": 23.1765, "long": 75.7885, "timezone": "Asia/Kolkata"},
    {"name": "Indore", "state": "Madhya Pradesh", "country": "India", "lat": 22.7196, "long": 75.8577, "timezone": "Asia/Kolkata"},
    {"name": "Bhopal", "state": "Madhya Pradesh", "country": "India", "lat": 23.2599, "long": 77.4126, "timezone": "Asia/Kolkata"},
    {"name": "Patna", "state": "Bihar", "country": "India", "lat": 25.5941, "long": 85.1376, "timezone": "Asia/Kolkata"},
    {"name": "Bhubaneswar", "state": "Odisha", "country": "India", "lat": 20.2961, "long": 85.8245, "timezone": "Asia/Kolkata"},
    {"name": "Chandigarh", "state": "Chandigarh", "country": "India", "lat": 30.7333, "long": 76.7794, "timezone": "Asia/Kolkata"},
    {"name": "Amritsar", "state": "Punjab", "country": "India", "lat": 31.6340, "long": 74.8723, "timezone": "Asia/Kolkata"},
    {"name": "Ludhiana", "state": "Punjab", "country": "India", "lat": 30.9010, "long": 75.8573, "timezone": "Asia/Kolkata"},
    {"name": "Kochi", "state": "Kerala", "country": "India", "lat": 9.9312, "long": 76.2673, "timezone": "Asia/Kolkata"},
    {"name": "Thiruvananthapuram", "state": "Kerala", "country": "India", "lat": 8.5241, "long": 76.9366, "timezone": "Asia/Kolkata"},
    {"name": "Guwahati", "state": "Assam", "country": "India", "lat": 26.1445, "long": 91.7362, "timezone": "Asia/Kolkata"},
    {"name": "Ranchi", "state": "Jharkhand", "country": "India", "lat": 23.3441, "long": 85.3096, "timezone": "Asia/Kolkata"},
    {"name": "Dehradun", "state": "Uttarakhand", "country": "India", "lat": 30.3165, "long": 78.0322, "timezone": "Asia/Kolkata"},
    {"name": "Haridwar", "state": "Uttarakhand", "country": "India", "lat": 29.9457, "long": 78.1642, "timezone": "Asia/Kolkata"},
    {"name": "Visakhapatnam", "state": "Andhra Pradesh", "country": "India", "lat": 17.6868, "long": 83.2185, "timezone": "Asia/Kolkata"},
    {"name": "Panaji", "state": "Goa", "country": "India", "lat": 15.4909, "long": 73.8278, "timezone": "Asia/Kolkata"},
    {"name": "Kathmandu", "state": "Bagmati", "country": "Nepal", "lat": 27.7172, "long": 85.3240, "timezone": "Asia/Kathmandu"},
    {"name": "Colombo", "state": "Western", "country": "Sri Lanka", "lat": 6.9271, "long": 79.8612, "timezone": "Asia/Colombo"},
    {"name": "Dhaka", "state": "Dhaka", "country": "Bangladesh", "lat": 23.8103, "long": 90.4125, "timezone": "Asia/Dhaka"},
    {"name": "London", "state": "England", "country": "United Kingdom", "lat": 51.5074, "long": -0.1278, "timezone": "Europe/London"},
    {"name": "Manchester", "state": "England", "country": "United Kingdom", "lat": 53.4808, "long": -2.2426, "timezone": "Europe/London"},
    {"name": "New York", "state": "New York", "country": "United States", "lat": 40.7128, "long": -74.0060, "timezone": "America/New_York"},
    {"name": "Los Angeles", "state": "California", "country": "United States", "lat": 34.0522, "long": -118.2437, "timezone": "America/Los_Angeles"},
    {"name": "San Francisco", "state": "California", "country": "United States", "lat": 37.7749, "long": -122.4194, "timezone": "America/Los_Angeles"},
    {"name": "Chicago", "state": "Illinois", "country": "United States", "lat": 41.8781, "long": -87.6298, "timezone": "America/Chicago"},
    {"name": "Houston", "state": "Texas", "country": "United States", "lat": 29.7604, "long": -95.3698, "timezone": "America/Chicago"},
    {"name": "Toronto", "state": "Ontario", "country": "Canada", "lat": 43.6532, "long": -79.3832, "timezone": "America/Toronto"},
    {"name": "Vancouver", "state": "British Columbia", "country": "Canada", "lat": 49.2827, "long": -123.1207, "timezone": "America/Vancouver"},
    {"name": "Dubai", "state": "Dubai", "country": "United Arab Emirates", "lat": 25.2048, "long": 55.2708, "timezone": "Asia/Dubai"},
    {"name": "Abu Dhabi", "state": "Abu Dhabi", "country": "United Arab Emirates", "lat": 24.4539, "long": 54.3773, "timezone": "Asia/Dubai"},
    {"name": "Singapore", "state": "Singapore", "country": "Singapore", "lat": 1.3521, "long": 103.8198, "timezone": "Asia/Singapore"},
    {"name": "Tokyo", "state": "Tokyo", "country": "Japan", "lat": 35.6762, "long": 139.6503, "timezone": "Asia/Tokyo"},
    {"name": "Sydney", "state": "New South Wales", "country": "Australia", "lat": -33.8688, "long": 151.2093, "timezone": "Australia/Sydney"},
    {"name": "Melbourne", "state": "Victoria", "country": "Australia", "lat": -37.8136, "long": 144.9631, "timezone": "Australia/Melbourne"},
    {"name": "Paris", "state": "Ile-de-France", "country": "France", "lat": 48.8566, "long": 2.3522, "timezone": "Europe/Paris"},
    {"name": "Berlin", "state": "Berlin", "country": "Germany", "lat": 52.5200, "long": 13.4050, "timezone": "Europe/Berlin"},
    {"name": "Amsterdam", "state": "North Holland", "country": "Netherlands", "lat": 52.3676, "long": 4.9041, "timezone": "Europe/Amsterdam"},
    {"name": "Zurich", "state": "Zurich", "country": "Switzerland", "lat": 47.3769, "long": 8.5417, "timezone": "Europe/Zurich"},
    {"name": "Nairobi", "state": "Nairobi", "country": "Kenya", "lat": -1.2921, "long": 36.8219, "timezone": "Africa/Nairobi"},
]


def _format_display_name(name: str, state: Optional[str], country: str) -> str:
    parts = [name]
    if state and state.lower() != name.lower():
        parts.append(state)
    if country:
        parts.append(country)
    return ", ".join(parts)


class PlaceService:
    """Worldwide geocoding via Open-Meteo with local DB/catalog + timezonefinder fallback."""

    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db

    async def _search_local_places(self, cleaned: str, limit: int = 10) -> List[PlaceOut]:
        """Fallback search across PostgreSQL `places` table and embedded catalog."""
        cleaned_lower = cleaned.lower()
        results: List[PlaceOut] = []
        seen_keys: set[tuple[str, float, float]] = set()

        def _add_candidate(
            city_name: str,
            state: Optional[str],
            country: str,
            lat: float,
            lon: float,
            fallback_tz: str,
            place_id: Optional[str] = None,
        ) -> None:
            display_name = _format_display_name(city_name, state, country)
            dedup_key = (display_name.lower(), round(lat, 2), round(lon, 2))
            if dedup_key in seen_keys:
                return
            seen_keys.add(dedup_key)
            tz = resolve_timezone(lat, lon, fallback=fallback_tz)
            pid = place_id or _slugify_place(city_name, country)
            results.append(PlaceOut(id=pid, name=display_name, lat=lat, lon=lon, timezone=tz))

        if self.db is not None:
            try:
                stmt = (
                    select(Place)
                    .where(
                        or_(
                            Place.name.ilike(f"%{cleaned}%"),
                            Place.state.ilike(f"%{cleaned}%"),
                            Place.country.ilike(f"%{cleaned}%"),
                        )
                    )
                    .limit(limit * 2)
                )
                rows = (await self.db.execute(stmt)).scalars().all()
                rows_sorted = sorted(
                    rows,
                    key=lambda r: (
                        0 if r.name.lower().startswith(cleaned_lower) else 1,
                        r.name.lower(),
                    ),
                )
                for r in rows_sorted:
                    _add_candidate(
                        r.name, r.state, r.country, r.lat, r.long, r.timezone, place_id=str(r.id)
                    )
                    if len(results) >= limit:
                        return results
            except Exception:
                pass

        catalog_matches = [
            p
            for p in DEFAULT_OFFLINE_PLACES
            if cleaned_lower in p["name"].lower()
            or (p.get("state") and cleaned_lower in p["state"].lower())
            or cleaned_lower in p["country"].lower()
        ]
        catalog_matches.sort(
            key=lambda p: (
                0 if p["name"].lower().startswith(cleaned_lower) else 1,
                p["name"].lower(),
            )
        )
        for p in catalog_matches:
            _add_candidate(
                p["name"], p.get("state"), p["country"], p["lat"], p["long"], p["timezone"]
            )
            if len(results) >= limit:
                break

        return results[:limit]

    async def search_places(self, query: str, limit: int = 10) -> List[PlaceOut]:
        """Search places via Open-Meteo Geocoding API, falling back to local catalog on error."""
        cleaned = query.strip()
        if not cleaned:
            return []

        try:
            remote_items = await fetch_open_meteo_places(cleaned, count=limit)
            results: List[PlaceOut] = []
            seen_keys: set[tuple[str, float, float]] = set()
            for item in remote_items:
                display_name = _format_display_name(
                    item["name"], item.get("admin1"), item.get("country") or ""
                )
                lat = float(item["latitude"])
                lon = float(item["longitude"])
                dedup_key = (display_name.lower(), round(lat, 3), round(lon, 3))
                if dedup_key in seen_keys:
                    continue
                seen_keys.add(dedup_key)

                tz = item.get("timezone") or resolve_timezone(lat, lon)
                raw_id = item.get("id")
                pid = (
                    f"openmeteo:{raw_id}"
                    if raw_id is not None
                    else _slugify_place(item["name"], item.get("country") or "", prefix="openmeteo")
                )
                out = PlaceOut(id=pid, name=display_name, lat=lat, lon=lon, timezone=tz)
                _place_by_id_cache[pid] = out.model_dump()
                results.append(out)
                if len(results) >= limit:
                    break
            return results
        except Exception as exc:
            logger.warning(
                "Open-Meteo geocoding failed for %r (%s); falling back to local list",
                cleaned,
                exc,
            )
            return await self._search_local_places(cleaned, limit=limit)

    async def resolve_place(
        self,
        place_id: Optional[str] = None,
        place_query: Optional[str] = None,
    ) -> PlaceOut:
        """Resolves a DB integer place_id, cached openmeteo/offline ID, or city query."""
        if place_id:
            cleaned_id = place_id.strip()
            cached_place = _place_by_id_cache.get(cleaned_id)
            if cached_place:
                return PlaceOut.model_validate(cached_place)

            if cleaned_id.isdigit() and self.db is not None:
                row = (
                    await self.db.execute(select(Place).where(Place.id == int(cleaned_id)))
                ).scalar_one_or_none()
                if row:
                    tz = resolve_timezone(row.lat, row.long, fallback=row.timezone)
                    return PlaceOut(
                        id=str(row.id),
                        name=_format_display_name(row.name, row.state, row.country),
                        lat=row.lat,
                        lon=row.long,
                        timezone=tz,
                    )

            for item in DEFAULT_OFFLINE_PLACES:
                full_slug = _slugify_place(item["name"], item["country"])
                short_slug = _slugify_place(item["name"])
                if cleaned_id.lower() in (
                    full_slug,
                    short_slug,
                    item["name"].lower(),
                ):
                    tz = resolve_timezone(item["lat"], item["long"], fallback=item["timezone"])
                    return PlaceOut(
                        id=full_slug,
                        name=_format_display_name(item["name"], item.get("state"), item["country"]),
                        lat=item["lat"],
                        lon=item["long"],
                        timezone=tz,
                    )

            if cleaned_id.lower().startswith(("offline:", "openmeteo:")):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Place '{place_id}' not found.",
                )

            matches = await self.search_places(cleaned_id, limit=1)
            if matches:
                return matches[0]
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Place '{place_id}' not found.",
            )

        query = (place_query or "Ahmedabad").strip()
        matches = await self.search_places(query, limit=1)
        if matches:
            return matches[0]
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Place '{query}' not found.",
        )
