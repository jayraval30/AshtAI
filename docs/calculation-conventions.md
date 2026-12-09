# Calculation Conventions

This document describes every formula and convention used by `backend/app/engine`.
All defaults are recorded in every chart result so outputs are always reproducible.

---

## 1. Default Settings

| Parameter | Default | Alternatives |
|-----------|---------|--------------|
| Ayanamsa | **Lahiri** (Chitrapaksha, SEMOD_LAHIRI) | Raman, Krishnamurti |
| House system | **Whole Sign** | Placidus, Equal |
| Node | **Mean Rahu** | True (osculating) node |
| Dasha | **Vimshottari**, 120-year cycle | — |
| Dasha year | **365.25 days** | Configurable |
| Ephemeris | **Moshier built-in** (no data files) | Swiss binary files |

A `settings_id` string is computed as:

```
{ayanamsa}|{house_system}|{node_type}|{dasha_system}|{dasha_year_days}|{ephemeris_mode}
```

Example: `lahiri|whole_sign|mean|vimshottari|365.25|moshier`

---

## 2. Sidereal Longitude

All planetary longitudes are **sidereal** (corrected for precession via the
Lahiri ayanamsa by default):

```
sidereal_longitude = tropical_longitude − ayanamsa
```

The ayanamsa value used is returned in every chart response
(`ayanamsa_value`, in degrees).

---

## 3. Nakshatra and Pada

There are 27 nakshatras, each spanning **13°20' (= 40/3 degrees)**:

```
nakshatra_index = floor(sidereal_longitude / (360/27))   # 0-based, 0 = Ashwini
```

Each nakshatra is divided into 4 padas of **3°20' (= 10/3 degrees)**:

```
deg_in_nakshatra = sidereal_longitude − nakshatra_index × (360/27)
pada = floor(deg_in_nakshatra / (360/108)) + 1           # 1–4
```

Nakshatra lords follow the Vimshottari order starting with Ashwini (Ketu):
Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury — repeating every 9.

---

## 4. Signs

The 12 signs (rashis) each span **30°**:

```
sign_index = floor(sidereal_longitude / 30)   # 0-based, 0 = Aries
deg_in_sign = sidereal_longitude − sign_index × 30
```

---

## 5. Whole-Sign Houses

House 1 is the zodiac sign containing the ascendant.
House N is the Nth sign counting from house 1 in direct (zodiacal) order:

```
house_sign_index(N) = (ascendant_sign_index + N − 1) mod 12
```

A planet belongs to house N if its sidereal sign index equals
`(ascendant_sign_index + N − 1) mod 12`.

**Polar latitude guard**: Houses are undefined when |latitude| > 66°.
The engine raises `ValueError` for such inputs.

---

## 6. Navamsa (D9)

Each of the 12 signs is divided into 9 equal parts of 3°20'.
The starting sign for the navamsa depends on the *quality* of the natal sign:

| Sign quality | Signs | D9 starting sign |
|---|---|---|
| Movable (Chara) | Aries, Cancer, Libra, Capricorn | Aries (index 0) |
| Fixed (Sthira) | Taurus, Leo, Scorpio, Aquarius | Capricorn (index 9) |
| Dual (Dwiswabhava) | Gemini, Virgo, Sagittarius, Pisces | Cancer (index 3) |

```
segment = floor(deg_in_sign / (30/9))     # 0–8
d9_sign_index = (start_index + segment) mod 12
```

D10 (Dashamsha) is planned but not yet implemented.

---

## 7. Nodes (Rahu and Ketu)

**Rahu** is computed from the Swiss Ephemeris as either the **mean node**
(default) or the true (osculating) node, depending on `node_type`.

**Ketu** is always derived as:

```
ketu_longitude = (rahu_longitude + 180) mod 360
```

Both nodes are always shown as retrograde in the output (convention).

---

## 8. Vimshottari Dasha

### Dasha order and years

| Lord | Years |
|------|-------|
| Ketu | 7 |
| Venus | 20 |
| Sun | 6 |
| Moon | 10 |
| Mars | 7 |
| Rahu | 18 |
| Jupiter | 16 |
| Saturn | 19 |
| Mercury | 17 |
| **Total** | **120** |

### Balance at birth

The balance of the first mahadasha is determined by the Moon's position within
its nakshatra:

```
progress = deg_in_nakshatra / (360/27)       # fraction of nakshatra elapsed
balance_years = (1 − progress) × first_lord_years
balance_days = balance_years × dasha_year_days
```

### Antardasha duration

Within each mahadasha of length `M` years, the antardasha for sub-lord `S` lasts:

```
antardasha_years = M × S_years / 120
```

where `S_years` is the full mahadasha length for planet `S`.

Antardashas run in the same Vimshottari order starting with the mahadasha lord.

### Date arithmetic

All dasha dates are computed by adding `round(days)` to the previous period's
end date, using Python's `datetime.timedelta`.  The `dasha_year_days` parameter
(default 365.25) multiplies fractional years to get days.

---

## 9. Ephemeris: Moshier vs Swiss Files

The Moshier built-in approximation is used by default — it requires no external
data files and is accurate to within a few arcseconds for dates from
−2999 to +3000 CE.

If the environment variable `EPHE_PATH` is set and points to a directory
containing the Swiss Ephemeris binary files (`.se1` etc.), those files are used
instead.  The ephemeris mode is always recorded in the chart output
(`ephemeris_mode`).

If `swiss_files` is requested but the path is missing, the engine silently falls
back to Moshier and adds a warning to the response.

---

## 10. Timezone Handling

Input: local civil date, local time (HH:MM or HH:MM:SS), IANA timezone name.

1. The local time is attached to the IANA zone using Python `zoneinfo`.
2. **DST gaps** (spring-forward): the pre-transition offset is used (fold=0).
   A warning is added.
3. **DST folds** (fall-back): the first occurrence (DST active, fold=0) is used.
   A warning is added.
4. **India Wartime 1942-09-01 to 1945-10-15**: UTC+06:30 (IWT) is applied
   instead of the standard UTC+05:30 (IST).  A warning is added.
5. All calculations use the resulting UTC datetime.  The UTC offset used is
   recorded in the response.

The rule is: **never guess silently**.  Any non-standard situation produces a
warning in the `warnings` list of the response.

---

## 11. Birth-Time Accuracy and Reliability

The `birth_time_accuracy` input field controls reliability flags on
time-sensitive output fields:

| Accuracy | Ascendant / Houses / D9 / Moon Nakshatra |
|----------|-------------------------------------------|
| `exact` | `high` |
| `approximate_15m` or `approximate_1h` | `medium` |
| `unknown` | `low` (+ warning added) |
