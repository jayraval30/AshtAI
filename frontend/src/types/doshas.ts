/**
 * TypeScript types matching backend DoshasResponse schema.
 */

export type DoshaBadgeStatus = 'present' | 'partial' | 'cancelled' | 'not_present';

export interface DoshaEvidenceRow {
  planet: string;
  sign: string;
  sign_index: number;
  house: number;
  role: string;
  note: string;
}

export interface MangalReferenceCheck {
  method: 'lagna' | 'moon' | 'venus';
  reference_sign: string;
  reference_sign_index: number;
  mars_sign: string;
  mars_sign_index: number;
  house: number;
  is_manglik: boolean;
}

export interface MangalDoshaResult {
  status: DoshaBadgeStatus;
  manglik_status: 'non_manglik' | 'anshik_manglik' | 'manglik' | 'cancelled';
  is_manglik: boolean;
  effective_manglik: boolean;
  cancelled: boolean;
  method_used: string;
  triggered_methods: Array<'lagna' | 'moon' | 'venus'>;
  references: Record<'lagna' | 'moon' | 'venus', MangalReferenceCheck>;
  cancellation_notes: string[];
  other_malefics_in_manglik_houses: string[];
  evidence: DoshaEvidenceRow[];
}

export interface KaalSarpDoshaResult {
  status: 'present' | 'partial' | 'not_present';
  is_full: boolean;
  is_partial: boolean;
  kaal_sarp_type: string | null;
  rahu_house: number;
  ketu_house: number;
  rahu_sign: string;
  rahu_sign_index: number;
  ketu_sign: string;
  ketu_sign_index: number;
  arc_direction: 'rahu_to_ketu' | 'ketu_to_rahu';
  planets_inside_arc: string[];
  planets_outside_arc: string[];
  evidence: DoshaEvidenceRow[];
}

export interface SadeSatiPhaseInterval {
  phase: 'rising' | 'peak' | 'setting';
  house_from_moon: 12 | 1 | 2;
  saturn_sign: string;
  saturn_sign_index: number;
  start_date: string;
  end_date: string;
  is_retrograde_reentry: boolean;
}

export interface SadeSatiCycle {
  cycle_number: number;
  start_date: string;
  end_date: string;
  includes_retrograde_reentry: boolean;
  phases: SadeSatiPhaseInterval[];
}

export interface SadeSatiDhaiyaResult {
  status: 'present' | 'not_present';
  active_type: 'sade_sati' | 'dhaiya' | 'none';
  evaluation_date: string;
  natal_moon_sign: string;
  natal_moon_sign_index: number;
  natal_moon_house: number;
  saturn_sign: string;
  saturn_sign_index: number;
  saturn_deg_in_sign: number;
  saturn_retrograde: boolean;
  saturn_house_from_moon: number;
  sade_sati_active: boolean;
  sade_sati_phase: 'rising' | 'peak' | 'setting' | null;
  dhaiya_active: boolean;
  dhaiya_house: 4 | 8 | null;
  timeline_start_date: string;
  timeline_end_date: string;
  cycles: SadeSatiCycle[];
  evidence: DoshaEvidenceRow[];
}

export interface DoshasResponse {
  profile_id: string;
  chart_snapshot_id: string;
  engine_version: string;
  chart_hash: string;
  evaluation_date: string;
  method: string;
  cached: boolean;
  computed_at: string;
  mangal: MangalDoshaResult;
  kaal_sarp: KaalSarpDoshaResult;
  sade_sati: SadeSatiDhaiyaResult;
}
