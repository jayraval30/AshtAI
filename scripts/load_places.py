"""
Offline GeoNames Places Ingestion Script.
Populates the Postgres 'places' table from an offline GeoNames cities file (e.g. cities15000.txt, cities500.txt)
or seeds standard world and Indian cities if no file path is provided.
Usage:
    python scripts/load_places.py [path_to_geonames_cities.txt]
"""
import sys
import os
import asyncio
from typing import List, Dict, Any

# Ensure backend app is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, func
from app.config import settings
from app.models.place import Place

SEED_CITIES: List[Dict[str, Any]] = [
    {"name": "Ahmedabad", "state": "Gujarat", "country": "India", "lat": 23.0225, "long": 72.5714, "timezone": "Asia/Kolkata"},
    {"name": "Surat", "state": "Gujarat", "country": "India", "lat": 21.1702, "long": 72.8311, "timezone": "Asia/Kolkata"},
    {"name": "Vadodara", "state": "Gujarat", "country": "India", "lat": 22.3072, "long": 73.1812, "timezone": "Asia/Kolkata"},
    {"name": "Rajkot", "state": "Gujarat", "country": "India", "lat": 22.3039, "long": 70.8022, "timezone": "Asia/Kolkata"},
    {"name": "Bhavnagar", "state": "Gujarat", "country": "India", "lat": 21.7645, "long": 72.1519, "timezone": "Asia/Kolkata"},
    {"name": "Jamnagar", "state": "Gujarat", "country": "India", "lat": 22.4707, "long": 70.0577, "timezone": "Asia/Kolkata"},
    {"name": "Junagadh", "state": "Gujarat", "country": "India", "lat": 21.5222, "long": 70.4579, "timezone": "Asia/Kolkata"},
    {"name": "Gandhinagar", "state": "Gujarat", "country": "India", "lat": 23.2156, "long": 72.6369, "timezone": "Asia/Kolkata"},
    {"name": "Mumbai", "state": "Maharashtra", "country": "India", "lat": 19.0760, "long": 72.8777, "timezone": "Asia/Kolkata"},
    {"name": "Pune", "state": "Maharashtra", "country": "India", "lat": 18.5204, "long": 73.8567, "timezone": "Asia/Kolkata"},
    {"name": "Nagpur", "state": "Maharashtra", "country": "India", "lat": 21.1458, "long": 79.0882, "timezone": "Asia/Kolkata"},
    {"name": "New Delhi", "state": "Delhi", "country": "India", "lat": 28.6139, "long": 77.2090, "timezone": "Asia/Kolkata"},
    {"name": "Bengaluru", "state": "Karnataka", "country": "India", "lat": 12.9716, "long": 77.5946, "timezone": "Asia/Kolkata"},
    {"name": "Hyderabad", "state": "Telangana", "country": "India", "lat": 17.3850, "long": 78.4867, "timezone": "Asia/Kolkata"},
    {"name": "Chennai", "state": "Tamil Nadu", "country": "India", "lat": 13.0827, "long": 80.2707, "timezone": "Asia/Kolkata"},
    {"name": "Kolkata", "state": "West Bengal", "country": "India", "lat": 22.5726, "long": 88.3639, "timezone": "Asia/Kolkata"},
    {"name": "Jaipur", "state": "Rajasthan", "country": "India", "lat": 26.9124, "long": 75.7873, "timezone": "Asia/Kolkata"},
    {"name": "Lucknow", "state": "Uttar Pradesh", "country": "India", "lat": 26.8467, "long": 80.9462, "timezone": "Asia/Kolkata"},
    {"name": "Varanasi", "state": "Uttar Pradesh", "country": "India", "lat": 25.3176, "long": 82.9739, "timezone": "Asia/Kolkata"},
    {"name": "Ujjain", "state": "Madhya Pradesh", "country": "India", "lat": 23.1765, "long": 75.7885, "timezone": "Asia/Kolkata"},
    {"name": "London", "state": "England", "country": "United Kingdom", "lat": 51.5074, "long": -0.1278, "timezone": "Europe/London"},
    {"name": "New York", "state": "New York", "country": "United States", "lat": 40.7128, "long": -74.0060, "timezone": "America/New_York"},
    {"name": "Toronto", "state": "Ontario", "country": "Canada", "lat": 43.6532, "long": -79.3832, "timezone": "America/Toronto"},
    {"name": "Dubai", "state": "Dubai", "country": "United Arab Emirates", "lat": 25.2048, "long": 55.2708, "timezone": "Asia/Dubai"},
    {"name": "Singapore", "state": "Singapore", "country": "Singapore", "lat": 1.3521, "long": 103.8198, "timezone": "Asia/Singapore"},
]

async def parse_geonames_tsv(file_path: str) -> List[Dict[str, Any]]:
    """
    Parses a tab-delimited GeoNames cities export (e.g. cities15000.txt).
    Standard GeoNames format:
    0: geonameid, 1: name, 2: asciiname, 3: alternatenames, 4: latitude, 5: longitude,
    8: country code, 10: admin1 code, 17: timezone
    """
    places = []
    with open(file_path, "r", encoding="utf-8") as fp:
        for line in fp:
            parts = line.strip().split("\t")
            if len(parts) >= 18:
                try:
                    places.append({
                        "name": parts[1],
                        "state": parts[10] or None,
                        "country": parts[8],
                        "lat": float(parts[4]),
                        "long": float(parts[5]),
                        "timezone": parts[17] or "UTC",
                    })
                except ValueError:
                    continue
    return places

async def load_places():
    file_path = sys.argv[1] if len(sys.argv) > 1 else None
    if file_path and os.path.exists(file_path):
        print(f"Loading GeoNames places from file: {file_path}")
        records = await parse_geonames_tsv(file_path)
    else:
        print("No GeoNames TSV file supplied. Seeding standard built-in cities list...")
        records = SEED_CITIES

    engine = create_async_engine(settings.database_url, echo=False)
    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

    async with session_maker() as session:
        count = await session.scalar(select(func.count(Place.id)))
        print(f"Current places in database: {count}")
        
        batch_size = 500
        total_inserted = 0
        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]
            place_objs = [
                Place(
                    name=r["name"],
                    state=r["state"],
                    country=r["country"],
                    lat=r["lat"],
                    long=r["long"],
                    timezone=r["timezone"]
                )
                for r in batch
            ]
            session.add_all(place_objs)
            await session.commit()
            total_inserted += len(place_objs)

        print(f"Successfully loaded {total_inserted} places into database.")

    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(load_places())
