# Calc Service

Stateless, deterministic calculation engine for Vedic astrology powered by Python 3.12, FastAPI, and Swiss Ephemeris (`pyswisseph`).

## Responsibilities
- Planetary positions, longitudes, speeds, retrograde status
- House cusps (Whole Sign default) and Ascendant (Lagna)
- Nakshatras and padas
- Vimshottari Dasha periods (Mahadasha, Antardasha, Pratyantardasha)
- Transits and planetary aspects (Drishti)
- Divisional charts (D1, D9 Navamsha, D10 Dashamsha)
- Panchang: Tithi, Vara, Nakshatra, Yoga, Karana
- Ashtakoota compatibility matching (36 gunas)
- Rectification helpers and historical Indian timezone handling

## Running Locally

1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Run the service:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
   ```

3. Health check:
   ```bash
   curl http://localhost:8001/health
   ```

4. Run tests:
   ```bash
   pytest
   ```
