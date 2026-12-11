/**
 * TypeScript types matching backend ChartResult and ChartSnapshot schemas.
 */

export interface AscendantOut {
  longitude: number;
  sign_index: number;
  sign: string;
  sign_sa: string;
  deg_in_sign: number;
  nakshatra: string;
  nakshatra_sa: string;
  nakshatra_gu: string;
  nakshatra_hi: string;
  pada: number;
  nakshatra_lord: string;
  reliability: 'high' | 'medium' | 'low';
}

export interface PlanetOut {
  name: string;
  longitude: number;
  sign_index: number;
  sign: string;
  sign_sa: string;
  deg_in_sign: number;
  nakshatra: string;
  nakshatra_sa: string;
  nakshatra_gu: string;
  nakshatra_hi: string;
  pada: number;
  nakshatra_lord: string;
  retrograde: boolean;
  speed: number;
  house: number;
  dignity?: string | null;
  combust?: boolean;
}

export interface HouseOut {
  house: number;
  sign: string;
  sign_index: number;
}

export interface DivisionalBodyOut {
  d1_longitude: number;
  d1_sign: string;
  d1_sign_sa: string;
  d1_deg_in_sign: number;
  d1_nakshatra: string;
  d1_pada: number;
  d9_sign_index: number;
  d9_sign: string;
  d9_sign_sa: string;
}

export interface VargaBodyOut {
  name: string;
  sign_index: number;
  sign: string;
  sign_sa: string;
  house: number;
}

export interface VargaChartOut {
  code: string;
  name: string;
  ascendant_sign_index: number;
  ascendant_sign: string;
  houses: HouseOut[];
  bodies: Record<string, VargaBodyOut>;
}

export interface VargasResponse {
  profile_id: string;
  chart_snapshot_id: string;
  engine_version: string;
  vargas: Record<string, VargaChartOut>;
}

export interface DashaPeriodOut {
  lord: string;
  level: number;
  start: string;
  end: string;
  years: number;
}

export interface DashaSummaryOut {
  moon_nakshatra: string;
  moon_nakshatra_lord: string;
  balance_days: number;
  first_mahadasha_lord: string;
  mahadashas: DashaPeriodOut[];
  antardashas: DashaPeriodOut[];
  current_mahadasha: DashaPeriodOut | null;
  current_antardasha: DashaPeriodOut | null;
}

export interface ChartResult {
  engine_version: string;
  settings: Record<string, unknown>;
  settings_id: string;
  ephemeris_mode: string;
  ayanamsa_value: number;
  input: Record<string, unknown>;
  utc_time: string;
  utc_offset_used: string;
  warnings: string[];
  ascendant: AscendantOut;
  planets: Record<string, PlanetOut>;
  houses: HouseOut[];
  d1: Record<string, DivisionalBodyOut>;
  d9: Record<string, DivisionalBodyOut>;
  vargas?: Record<string, VargaChartOut>;
  dasha: DashaSummaryOut;
  houses_reliability: 'high' | 'medium' | 'low';
  d9_reliability: 'high' | 'medium' | 'low';
  moon_nakshatra_reliability: 'high' | 'medium' | 'low';
}

export interface ChartSnapshot {
  id: string;
  profile_id: string;
  settings_id: string | null;
  engine_version: string;
  chart_data: ChartResult;
  created_at: string;
}
