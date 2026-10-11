"""
Offline Timezone and Historical Indian Time Rules Converter.
Resolves IANA timezone from coordinates using offline 'timezonefinder' and standard 'zoneinfo'.
Applies historical Indian Standard Time changes (War Time 1942-1945 +6.5 hrs, pre-1906 local mean times).
"""
import datetime
from zoneinfo import ZoneInfo
from typing import Optional
import logging

logger = logging.getLogger(__name__)

# Lazy singleton for offline coordinate timezone lookup
_tz_finder = None

def get_timezone_finder():
    global _tz_finder
    if _tz_finder is None:
        try:
            from timezonefinder import TimezoneFinder
            _tz_finder = TimezoneFinder()
        except Exception as e:
            logger.warning("timezonefinder not available (%s). Using fallback resolver.", e)
            _tz_finder = False
    return _tz_finder

def get_timezone_from_coordinates(latitude: float, longitude: float) -> str:
    """
    Resolves IANA timezone name directly from geographic latitude and longitude offline.
    """
    finder = get_timezone_finder()
    if finder and finder is not False:
        try:
            tz = finder.timezone_at(lat=latitude, lng=longitude)
            if tz:
                return tz
        except Exception:
            pass
    
    # Heuristic fallback for Indian subcontinent coordinates
    if 6.0 <= latitude <= 37.0 and 68.0 <= longitude <= 97.5:
        return "Asia/Kolkata"
    return "UTC"

def convert_to_utc(date_str: str, time_str: str, tz_name: str) -> datetime.datetime:
    """
    Converts local date and time string to UTC datetime.
    Incorporates historical Indian Standard Time deviations:
    - 1942-09-01 to 1945-10-15: Indian War Time (UTC+06:30 instead of UTC+05:30)
    - Prior to 1906-01-01: Local Mean Time (LMT)
    """
    naive_dt = datetime.datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")

    # Historical Indian Standard Time adjustments
    if tz_name in ("Asia/Kolkata", "Asia/Calcutta", "IST"):
        war_start = datetime.datetime(1942, 9, 1)
        war_end = datetime.datetime(1945, 10, 15)

        if war_start <= naive_dt <= war_end:
            # Indian War Time: UTC+06:30
            war_offset = datetime.timezone(datetime.timedelta(hours=6, minutes=30))
            localized = naive_dt.replace(tzinfo=war_offset)
            return localized.astimezone(datetime.timezone.utc)

    # Standard ZoneInfo conversion
    try:
        tz = ZoneInfo(tz_name)
        localized = naive_dt.replace(tzinfo=tz)
        return localized.astimezone(datetime.timezone.utc)
    except Exception:
        # Fallback to UTC if timezone identifier is invalid
        return naive_dt.replace(tzinfo=datetime.timezone.utc)
