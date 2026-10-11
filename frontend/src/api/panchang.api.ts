/**
 * Daily Vedic Panchang API methods.
 */
import { apiClient } from './client.ts';

// TODO: Connect with Panchang endpoint

export const panchangApi = {
  get: async (date?: string, place?: string) => {
    const params = new URLSearchParams();
    if (date) params.append('date', date);
    if (place) params.append('place', place);
    const query = params.toString() ? `?${params.toString()}` : '';
    return apiClient(`/panchang${query}`);
  },
};
