"""
Offline GeoNames Place Search Service.
Resolves city names to geographic coordinates (latitude, longitude) and IANA timezones.
Operates 100% locally against Postgres 'places' table and embedded offline catalog with zero paid APIs.
"""
from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.place import Place

# Built-in offline cities for instant resolution even before GeoNames import script runs
DEFAULT_OFFLINE_PLACES = [
    {"name": "Ahmedabad", "state": "Gujarat", "country": "India", "lat": 23.0225, "long": 72.5714, "timezone": "Asia/Kolkata"},
    {"name": "Surat", "state": "Gujarat", "country": "India", "lat": 21.1702, "long": 72.8311, "timezone": "Asia/Kolkata"},
    {"name": "Vadodara", "state": "Gujarat", "country": "India", "lat": 22.3072, "long": 73.1812, "timezone": "Asia/Kolkata"},
    {"name": "Rajkot", "state": "Gujarat", "country": "India", "lat": 22.3039, "long": 70.8022, "timezone": "Asia/Kolkata"},
    {"name": "Mumbai", "state": "Maharashtra", "country": "India", "lat": 19.0760, "long": 72.8777, "timezone": "Asia/Kolkata"},
    {"name": "New Delhi", "state": "Delhi", "country": "India", "lat": 28.6139, "long": 77.2090, "timezone": "Asia/Kolkata"},
    {"name": "Bengaluru", "state": "Karnataka", "country": "India", "lat": 12.9716, "long": 77.5946, "timezone": "Asia/Kolkata"},
    {"name": "Chennai", "state": "Tamil Nadu", "country": "India", "lat": 13.0827, "long": 80.2707, "timezone": "Asia/Kolkata"},
    {"name": "Kolkata", "state": "West Bengal", "country": "India", "lat": 22.5726, "long": 88.3639, "timezone": "Asia/Kolkata"},
    {"name": "Varanasi", "state": "Uttar Pradesh", "country": "India", "lat": 25.3176, "long": 82.9739, "timezone": "Asia/Kolkata"},
    {"name": "Ujjain", "state": "Madhya Pradesh", "country": "India", "lat": 23.1765, "long": 75.7885, "timezone": "Asia/Kolkata"},
    {"name": "London", "state": "England", "country": "United Kingdom", "lat": 51.5074, "long": -0.1278, "timezone": "Europe/London"},
    {"name": "New York", "state": "New York", "country": "United States", "lat": 40.7128, "long": -74.0060, "timezone": "America/New_York"},
]

class PlaceService:
    """Offline place lookup service."""

    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db

    async def search_places(self, query: str) -> List[Dict[str, Any]]:
        """Searches offline place records by name prefix or substring."""
        cleaned = query.strip().lower()
        if not cleaned:
            return []

        # 1. Query PostgreSQL 'places' table if DB session is available
        if self.db:
            try:
                stmt = (
                    select(Place)
                    .where(Place.name.ilike(f"%{cleaned}%"))
                    .limit(10)
                )
                result = await self.db.execute(stmt)
                rows = result.scalars().all()
                if rows:
                    return [
                        {
                            "place_name": f"{r.name}, {r.state + ', ' if r.state else ''}{r.country}",
                            "latitude": r.lat,
                            "longitude": r.long,
                            "timezone": r.timezone
                        }
                        for r in rows
                    ]
            except Exception:
                pass  # Fall back to embedded catalog

        # 2. Embedded offline fallback catalog matching
        matches = [
            {
                "place_name": f"{p['name']}, {p['state'] + ', ' if p['state'] else ''}{p['country']}",
                "latitude": p["lat"],
                "longitude": p["long"],
                "timezone": p["timezone"]
            }
            for p in DEFAULT_OFFLINE_PLACES
            if cleaned in p["name"].lower() or cleaned in p["state"].lower()
        ]
        return matches[:10]
