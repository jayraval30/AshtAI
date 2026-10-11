"""
Panchang calculation core module.
Calculates Tithi (1-30), Vara (weekday), Nakshatra (1-27), Yoga (1-27), and Karana (1-60).
"""
from typing import Dict, Any
import datetime

# TODO: Implement accurate Surya/Chandra relative distance for Tithi and Karana

def compute_panchang_limbs(utc_dt: datetime.datetime, lat: float, lon: float) -> Dict[str, Any]:
    """
    Computes all five limbs of Panchang at given time and location.
    """
    # TODO: Connect with swe_calc_ut for Sun and Moon longitudes
    return {
        "tithi": "Shukla Pratipada",
        "vara": "Sunday",
        "nakshatra": "Ashwini",
        "yoga": "Vishkambha",
        "karana": "Kimstughna"
    }
