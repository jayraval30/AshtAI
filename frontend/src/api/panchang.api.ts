/**
 * Daily Vedic Panchang and Daily Horoscope API methods with in-flight deduplication.
 */
import type { DailyReadingResponse, PanchangResponse } from '../types/panchang.ts';
import type { LanguageCode } from '../types/user.ts';
import { apiClient } from './client.ts';

const inFlightDailyGets = new Map<string, Promise<DailyReadingResponse | undefined>>();
const inFlightDailyPosts = new Map<string, Promise<DailyReadingResponse>>();

export const panchangApi = {
  get: async (params: { date?: string; placeId?: string; place?: string } = {}) => {
    const qs = new URLSearchParams();
    if (params.date) qs.append('date', params.date);
    if (params.placeId) qs.append('place_id', params.placeId);
    if (params.place) qs.append('place', params.place);
    const query = qs.toString() ? `?${qs.toString()}` : '';
    return apiClient<PanchangResponse>(`/panchang${query}`);
  },
  getCachedDaily: (
    profileId: string,
    params: { date?: string; language: LanguageCode }
  ): Promise<DailyReadingResponse | undefined> => {
    const key = `${profileId}:${params.date || 'today'}:${params.language}`;
    const existing = inFlightDailyGets.get(key);
    if (existing) return existing;
    const qs = new URLSearchParams({ language: params.language });
    if (params.date) qs.append('date', params.date);
    const promise = apiClient<DailyReadingResponse | undefined>(
      `/profiles/${profileId}/daily?${qs.toString()}`
    ).finally(() => {
      inFlightDailyGets.delete(key);
    });
    inFlightDailyGets.set(key, promise);
    return promise;
  },
  generateDaily: (
    profileId: string,
    params: { date?: string; language: LanguageCode }
  ): Promise<DailyReadingResponse> => {
    const key = `${profileId}:${params.date || 'today'}:${params.language}`;
    const existing = inFlightDailyPosts.get(key);
    if (existing) return existing;
    const qs = new URLSearchParams({ language: params.language });
    if (params.date) qs.append('date', params.date);
    const promise = apiClient<DailyReadingResponse>(
      `/profiles/${profileId}/daily?${qs.toString()}`,
      { method: 'POST' }
    ).finally(() => {
      inFlightDailyPosts.delete(key);
    });
    inFlightDailyPosts.set(key, promise);
    return promise;
  },
};
