/**
 * Chart snapshot calculation and retrieval API methods.
 */
import type { ChartSnapshot } from '../types/chart.ts';
import { apiClient } from './client.ts';

export const chartsApi = {
  computeForProfile: async (profileId: string) =>
    apiClient<ChartSnapshot>(`/profiles/${profileId}/chart`, {
      method: 'POST',
    }),
  getForProfile: async (profileId: string) =>
    apiClient<ChartSnapshot>(`/profiles/${profileId}/chart`),
  calculate: async (payload: {
    profile_id: string;
    ayanamsa?: string;
    house_system?: string;
  }) =>
    apiClient<ChartSnapshot>('/charts', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  get: async (id: string) => apiClient<ChartSnapshot>(`/charts/${id}`),
};
