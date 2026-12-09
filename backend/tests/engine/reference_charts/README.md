# How to Add a Reference Chart

Reference charts let us verify the engine output against a trusted external tool.

## Steps

1. **Compute the chart in a trusted tool** with exactly these settings:
   - Ayanamsa: **Lahiri** (Chitrapaksha)
   - House system: **Whole Sign**
   - Node: **Mean Rahu / Ketu**
   - Ephemeris: Swiss Ephemeris (SE) or Jagannatha Hora with SE

2. **Record the results** for at least:
   - Ascendant sign and degrees within sign
   - Each of the 9 planets: sign, degrees within sign, nakshatra, pada
   - The first Vimshottari mahadasha lord and its start date

3. **Add an entry to `reference_charts.json`** following the schema below.
   Set `"verified": false` initially.

4. **Run the tests** with `pytest backend/tests/engine -q` and check the output
   for this chart.  The test will skip unverified entries — you are comparing
   visually for now.

5. **When you are satisfied** that the engine matches the reference tool (within
   the stated tolerances), set `"verified": true`.  The test suite will now
   enforce the comparison on every run.

## Schema

```json
{
  "name": "Person name or identifier",
  "verified": false,
  "source": "Jagannatha Hora 8.0, Lahiri, whole sign, mean node",
  "input": {
    "date": "YYYY-MM-DD",
    "time": "HH:MM",
    "lat": 0.0,
    "lon": 0.0,
    "tz": "Asia/Kolkata"
  },
  "expected": {
    "ascendant": { "sign": "Aries", "deg_in_sign": 12.34 },
    "planets": {
      "Sun":  { "sign": "Leo",   "deg_in_sign": 5.67, "nakshatra": "Magha",    "pada": 2 },
      "Moon": { "sign": "Libra", "deg_in_sign": 3.21, "nakshatra": "Chitra",   "pada": 1 }
    },
    "dasha": { "mahadasha_lord": "Venus", "mahadasha_start": "2020-06-10" }
  }
}
```

## Tolerances enforced by the test

| Field | Tolerance |
|-------|-----------|
| Degrees (planets, ascendant) | ±0.05° |
| Sign name | Exact |
| Nakshatra name | Exact |
| Pada | Exact |
| Mahadasha lord | Exact |
| Mahadasha start date | ±1 day |
