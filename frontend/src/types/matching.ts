/**
 * TypeScript types matching backend POST /api/v1/matching.
 */
import type { ReadingClaim } from './reading.ts';
import type { LanguageCode } from './user.ts';

export interface KootaScore {
  key: string;
  name: string;
  max_points: number;
  obtained_points: number;
  partner_a_value: string;
  partner_b_value: string;
  has_dosha: boolean;
  description?: string | null;
}

export interface DoshaDetail {
  dosha_type: 'nadi' | 'bhakoot' | 'gana';
  name: string;
  present: boolean;
  cancelled: boolean;
  status: 'none' | 'active' | 'cancelled';
  cancellation_reasons: string[];
  details: string;
}

export interface ManglikReferenceCheck {
  method: 'lagna' | 'moon' | 'venus';
  reference_sign: string;
  reference_sign_index: number;
  mars_sign: string;
  mars_sign_index: number;
  house: number;
  is_manglik: boolean;
}

export interface PartnerManglikStatus {
  is_manglik: boolean;
  effective_manglik: boolean;
  status: 'non_manglik' | 'anshik_manglik' | 'manglik' | 'cancelled';
  method_used: string;
  triggered_methods: Array<'lagna' | 'moon' | 'venus'>;
  references: Record<'lagna' | 'moon' | 'venus', ManglikReferenceCheck>;
  cancelled: boolean;
  cancellation_notes: string[];
  other_malefics_in_manglik_houses: string[];
}

export interface MatchingManglikReport {
  partner_a: PartnerManglikStatus;
  partner_b: PartnerManglikStatus;
  mutual_cancellation: boolean;
  mutual_notes: string[];
}

export interface MoonSummary {
  nakshatra_index: number;
  nakshatra: string;
  pada?: number | null;
  rashi_index: number;
  rashi: string;
  rashi_lord: string;
}

export interface MatchingNarrativeContent {
  overview: ReadingClaim;
  strengths: ReadingClaim[];
  considerations: ReadingClaim[];
  suggestions: ReadingClaim[];
  disclaimer: string;
}

export interface MatchingResponse {
  match_id: string;
  profile_a_id: string;
  profile_b_id: string;
  profile_a_name: string;
  profile_b_name: string;
  snapshot_a_id: string;
  snapshot_b_id: string;
  engine_version: string;
  language: LanguageCode;
  cached: boolean;
  total_points: number;
  obtained_points: number;
  percentage: number;
  compatibility_band: 'low' | 'acceptable' | 'very_good' | 'excellent';
  partner_a_moon: MoonSummary;
  partner_b_moon: MoonSummary;
  kootas: KootaScore[];
  doshas: DoshaDetail[];
  active_doshas: string[];
  manglik: MatchingManglikReport;
  narrative: MatchingNarrativeContent | null;
  narrative_cached: boolean;
  is_fallback: boolean;
  prompt_version?: string | null;
  created_at: string;
}
