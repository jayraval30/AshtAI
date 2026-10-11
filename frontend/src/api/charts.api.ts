/**
 * Chart snapshot calculation and retrieval API methods.
 */
import { apiClient } from './client.ts';

// TODO: Connect with ChartController backend endpoints

export const chartsApi = {
  calculate: async (payload: { profile_id: string; ayanamsa?: string; house_system?: string }) =>
    apiClient('/charts', { method: 'POST', body: JSON.stringify(payload) }),
  get: async (id: string) => apiClient(`/charts/${id}`),
};
