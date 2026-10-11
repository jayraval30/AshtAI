# Calculation Conventions & Standards

## Default Settings

1. **Ayanamsa**:
   - Default: `Lahiri` (Chitra Paksha).
   - Version identifier: `ayanamsa_lahiri_v1`.

2. **House System**:
   - Default: `Whole Sign` (Bhava = Sign).
   - Version identifier: `house_whole_sign_v1`.

3. **Dasha System**:
   - Default: `Vimshottari Dasha` (120-year cycle based on Moon's natal nakshatra).
   - Version identifier: `dasha_vimshottari_v1`.

4. **Planetary Core**:
   - 9 Grahas: Surya (Sun), Chandra (Moon), Mangala (Mars), Budha (Mercury), Guru (Jupiter), Shukra (Venus), Shani (Saturn), Rahu (North Node, Mean or True selectable, default Mean), Ketu (South Node, 180 degrees opposite Rahu).
   - Ascendant (Lagna) computed based on local sidereal time and geographic coordinates.

5. **Divisional Charts (Vargas)**:
   - D1 (Rashi)
   - D9 (Navamsha)
   - D10 (Dashamsha)

6. **Timezone Rules**:
   - Uses IANA timezone database.
   - Historical Indian Standard Time adjustments applied when computing pre-1906 and war-time dates.
