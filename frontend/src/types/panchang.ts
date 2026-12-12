/**
 * TypeScript types matching backend GET /api/v1/panchang and /profiles/{id}/daily.
 */
import type { ReadingClaim } from './reading.ts';
import type { LanguageCode } from './user.ts';

export interface PanchangPeriod {
  start: string;
  end: string;
}

export interface PadaChangeEvent {
  body: string;
  time: string;
  from_nakshatra: string;
  from_nakshatra_gu: string;
  from_nakshatra_hi: string;
  from_pada: number;
  to_nakshatra: string;
  to_nakshatra_gu: string;
  to_nakshatra_hi: string;
  to_pada: number;
}

export interface ChandrabalamSign {
  sign_index: number;
  name: string;
  name_sa: string;
  name_gu: string;
  name_hi: string;
  house_from_natal: number;
}

export interface TarabalamNakshatra {
  index: number;
  name: string;
  name_gu: string;
  name_hi: string;
  tara_number: number;
  tara_name: string;
  tara_name_gu: string;
  tara_name_hi: string;
}

export interface PanchangResponse {
  date: string;
  place_id: string;
  place: string;
  lat: number;
  lon: number;
  timezone: string;
  sunrise: string;
  sunset: string;
  moonrise: string | null;
  moonset: string | null;
  vara: {
    weekday_index: number;
    en: string;
    sa: string;
    gu: string;
    hi: string;
  };
  tithi: {
    number: number;
    paksha: string;
    name: string;
    short_name: string;
    start: string;
    end: string;
  };
  nakshatra: {
    index: number;
    name: string;
    name_gu: string;
    name_hi: string;
    pada: number;
    lord: string;
    end: string;
  };
  yoga: {
    index: number;
    name: string;
    end: string;
  };
  karana: {
    index: number;
    name: string;
    end: string;
  };
  moon_sign: {
    sign_index: number;
    name: string;
    name_sa: string;
    name_gu: string;
    name_hi: string;
  };
  rahu_kalam: PanchangPeriod;
  gulika_kalam: PanchangPeriod;
  yamaganda: PanchangPeriod;
  abhijit_muhurta: PanchangPeriod;
  brahma_muhurta: PanchangPeriod;
  vijaya_muhurta: PanchangPeriod;
  godhuli_muhurta: PanchangPeriod;
  nishita_muhurta: PanchangPeriod;
  dur_muhurtam: PanchangPeriod[];
  bhadra: PanchangPeriod[];
  ravi_yoga: PanchangPeriod[];
  sarvartha_siddhi_yoga: PanchangPeriod[];
  chandrabalam: {
    moon_sign_index: number;
    moon_sign_name: string;
    good_signs: ChandrabalamSign[];
  };
  tarabalam: {
    moon_nakshatra_index: number;
    moon_nakshatra_name: string;
    good_nakshatras: TarabalamNakshatra[];
  };
  pada_changes: {
    moon: PadaChangeEvent[];
    sun: PadaChangeEvent[];
  };
  cached: boolean;
}

export interface DailyReadingResponse {
  reading_id: string;
  profile_id: string;
  chart_snapshot_id: string;
  date: string;
  language: LanguageCode;
  prompt_version: string;
  transits: Record<string, unknown>;
  cached: boolean;
  is_fallback: boolean;
  created_at: string;
  overview: ReadingClaim;
  emotional_mind: ReadingClaim;
  energy_focus: ReadingClaim;
  opportunities: ReadingClaim[];
  cautions: ReadingClaim[];
  suggestions: ReadingClaim[];
  disclaimer: string;
}
