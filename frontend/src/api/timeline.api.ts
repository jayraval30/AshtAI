/**
 * Astrological timeline and dasha periods API methods.
 */
import { apiClient } from './client.ts';

// TODO: Connect with timeline query endpoints

export const timelineApi = {
  getTimeline: async (profileId: string, fromDate?: string, toDate?: string) => {
    const params = new URLSearchParams();
    if (fromDate) params.append('from', fromDate);
    if (toDate) params.append('to', toDate);
    const query = params.toString() ? `?${params.toString()}` : '';
    return apiClient(`/profiles/${profileId}/timeline${query}`);
  },
};
