/**
 * TypeScript types matching backend GET /api/v1/panchang and /profiles/{id}/daily.
 */
import type { ReadingClaim } from './reading.ts';
import type { LanguageCode } from './user.ts';

export interface PanchangPeriod {
  start: string;
  end: string;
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
