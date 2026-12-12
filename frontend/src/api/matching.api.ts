/**
 * Kundli matching (Ashtakoota + Manglik + optional AI narrative) API methods.
 */
import type { MatchingResponse } from '../types/matching.ts';
import type { LanguageCode } from '../types/user.ts';
import { apiClient } from './client.ts';

export interface MatchingRequestPayload {
  profile_a_id: string;
  profile_b_id: string;
  language: LanguageCode;
  include_narrative?: boolean;
}

export const matchingApi = {
  match: async (payload: MatchingRequestPayload): Promise<MatchingResponse> =>
    apiClient<MatchingResponse>('/matching', {
      method: 'POST',
      body: JSON.stringify({
        profile_a_id: payload.profile_a_id,
        profile_b_id: payload.profile_b_id,
        language: payload.language,
        include_narrative: payload.include_narrative ?? false,
      }),
    }),
};
