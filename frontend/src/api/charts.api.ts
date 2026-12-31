/**
 * Chart snapshot calculation, retrieval, and AI reading API methods.
 * Deduplicates concurrent in-flight reading requests (e.g. React StrictMode double-mounts).
 */
import type { ChartSnapshot, VargasResponse } from '../types/chart.ts';
import type { DoshasResponse } from '../types/doshas.ts';
import type { ChartReadingResponse, ReadingFocus } from '../types/reading.ts';
import type { LanguageCode } from '../types/user.ts';
import { apiClient } from './client.ts';

const inFlightReadingGets = new Map<string, Promise<ChartReadingResponse | undefined>>();
const inFlightReadingPosts = new Map<string, Promise<ChartReadingResponse>>();
const inFlightDoshaPosts = new Map<string, Promise<DoshasResponse>>();

export const chartsApi = {
  computeForProfile: async (profileId: string) =>
    apiClient<ChartSnapshot>(`/profiles/${profileId}/chart`, {
      method: 'POST',
    }),
  getForProfile: async (profileId: string) =>
    apiClient<ChartSnapshot>(`/profiles/${profileId}/chart`),
  getVargas: async (profileId: string, codes?: string[]) => {
    const query = codes && codes.length > 0 ? `?codes=${encodeURIComponent(codes.join(','))}` : '';
    return apiClient<VargasResponse>(`/profiles/${profileId}/vargas${query}`);
  },
  computeDoshas: (profileId: string, date?: string): Promise<DoshasResponse> => {
    const key = `${profileId}:${date || 'today'}`;
    const existing = inFlightDoshaPosts.get(key);
    if (existing) {
      return existing;
    }
    const query = date ? `?date=${encodeURIComponent(date)}` : '';
    const promise = apiClient<DoshasResponse>(`/profiles/${profileId}/doshas${query}`, {
      method: 'POST',
    }).finally(() => {
      inFlightDoshaPosts.delete(key);
    });
    inFlightDoshaPosts.set(key, promise);
    return promise;
  },
  getCachedReading: (
    profileId: string,
    params: { language: LanguageCode; focus: ReadingFocus }
  ): Promise<ChartReadingResponse | undefined> => {
    const key = `${profileId}:${params.language}:${params.focus}`;
    const existing = inFlightReadingGets.get(key);
    if (existing) {
      return existing;
    }
    const query = new URLSearchParams({
      language: params.language,
      focus: params.focus,
    }).toString();
    const promise = apiClient<ChartReadingResponse | undefined>(
      `/profiles/${profileId}/reading?${query}`
    ).finally(() => {
      inFlightReadingGets.delete(key);
    });
    inFlightReadingGets.set(key, promise);
    return promise;
  },
  generateReading: (
    profileId: string,
    payload: { language: LanguageCode; focus: ReadingFocus }
  ): Promise<ChartReadingResponse> => {
    const key = `${profileId}:${payload.language}:${payload.focus}`;
    const existing = inFlightReadingPosts.get(key);
    if (existing) {
      return existing;
    }
    const promise = apiClient<ChartReadingResponse>(`/profiles/${profileId}/reading`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }).finally(() => {
      inFlightReadingPosts.delete(key);
    });
    inFlightReadingPosts.set(key, promise);
    return promise;
  },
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
