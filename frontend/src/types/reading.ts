/**
 * TypeScript types matching backend POST /api/v1/profiles/{id}/reading contract.
 */
import type { LanguageCode } from './user.ts';

export type ReadingFocus = 'general' | 'career' | 'relationships' | 'health_wellness';

export interface ReadingClaim {
  text: string;
  evidence: string[];
  evidence_labels?: string[];
}

export interface ChartReadingResponse {
  reading_id: string;
  profile_id: string;
  chart_snapshot_id: string;
  language: LanguageCode;
  focus: ReadingFocus;
  prompt_version: string;
  cached: boolean;
  is_fallback: boolean;
  created_at: string;
  summary: ReadingClaim;
  personality: ReadingClaim;
  current_period: ReadingClaim;
  strengths: ReadingClaim[];
  challenges: ReadingClaim[];
  suggestions: ReadingClaim[];
  disclaimer: string;
}
