/**
 * Kundali matching (Ashtakoota) API methods.
 */
import { apiClient } from './client.ts';

// TODO: Connect with matching endpoint

export const matchingApi = {
  match: async (payload: { groom_profile_id: string; bride_profile_id: string }) =>
    apiClient('/matching', { method: 'POST', body: JSON.stringify(payload) }),
};
