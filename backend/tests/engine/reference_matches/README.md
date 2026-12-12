# Reference Kundli Matches

Reference matches let us verify `app.engine.ashtakoota` against trusted AstroSage Kundli Milan outputs.

## How to verify

1. Fill in the 3 placeholder entries in `reference_matches.json` with Partner A & Partner B birth details (and expected Ashtakoota koota scores, total `/36`, doshas, and Manglik status from AstroSage).
2. Set `"verified": true` for each completed entry.
3. Run `backend/.venv/Scripts/python.exe -m pytest backend/tests/engine/reference_matches -q`.
