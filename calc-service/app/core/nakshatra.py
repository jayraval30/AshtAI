"""
Nakshatra, Pada, and Lordship calculations.
Maps a 360-degree zodiac longitude into 27 Nakshatras of 13°20' each and 4 Padas of 3°20' each.
"""
from typing import Dict, Any

# TODO: Map nakshatra lords (Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury)

def get_nakshatra_info(longitude: float) -> Dict[str, Any]:
    """
    Computes Nakshatra name, number (1-27), Pada (1-4), and ruling planet.
    """
    # TODO: Perform modular arithmetic: int(lon / (13 + 1/3))
    return {
        "nakshatra_number": 1,
        "nakshatra_name": "Ashwini",
        "pada": 1,
        "lord": "Ketu",
        "progress_percentage": 0.0
    }
