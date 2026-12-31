# Calculation Verification Ledger

Method: **Parashari, Lahiri (Chitrapaksha), whole-sign houses, mean node (`ENGINE_VERSION = 1.4.0`)**.

Each new calculation includes a reference case marked **UNVERIFIED** until cross-checked against AstroSage or Drik Panchang.

---

## Stage 1: NatalSnapshot (`app/engine/natal.py`)

Reference birth chart:
- **Date / Time**: `1995-08-15 10:30:00` (`Asia/Kolkata`, UTC `1995-08-15T05:00:00+00:00`)
- **Location**: Ahmedabad (`23.0225° N, 72.5714° E`)

| Calculation | Status | Engine Formula / Source |
|---|---|---|
| Birth-instant Tithi (`AtBirthMoment`) | **UNVERIFIED** | `floor(((Moon_lon - Sun_lon) mod 360) / 12) + 1` at `jd_birth` |
| Birth-instant Moon Nakshatra & Pada (`AtBirthMoment`) | **UNVERIFIED** | `floor(Moon_lon / (360/27))`, `floor((Moon_lon mod (360/27)) / (360/108)) + 1` |
| Birth-instant Yoga (`AtBirthMoment`) | **UNVERIFIED** | `floor(((Sun_lon + Moon_lon) mod 360) / (360/27)) + 1` |
| Birth-instant Karana (`AtBirthMoment`) | **UNVERIFIED** | `floor(((Moon_lon - Sun_lon) mod 360) / 6) + 1` |
| Sunrise-anchored Vara (`AtSunrise`) | **UNVERIFIED** | Local Vedic day weekday from `swe.rise_trans(CALC_RISE)`; previous day if `jd_birth < jd_sunrise` |
| Local Sidereal Time (LST) | **UNVERIFIED** | `(swe.sidtime(jd_birth) + lon / 15) mod 24` |
| Birth-Time Sensitivity (`Lagna`, `Nakshatra`, `Pada`, `Dasha Lord`) | **UNVERIFIED** | Exact binary search on `swe.houses_ex(b"W", FLG_SIDEREAL)` for Lagna; `dist_deg / abs(moon_speed) * 1440` for Moon |

---

## Prior Features (Doshas `app/engine/doshas.py`)

| Calculation | Status | Engine Formula / Source |
|---|---|---|
| Mangal Dosha | **UNVERIFIED** | Houses `{1, 2, 4, 7, 8, 12}` from Lagna, Moon, Venus + classical cancellations |
| Kaal Sarp Dosha | **UNVERIFIED** | All 7 (Full) or 6/7 (Partial) planets inside `Rahu->Ketu` or `Ketu->Rahu` forward arc; 12 types from Rahu's house |
| Sade Sati & Shani Dhaiya | **UNVERIFIED** | Transiting Saturn sidereal sign vs natal Moon sign (`12,1,2` rising/peak/setting; `4,8` Dhaiya); 90y ingress scan |
