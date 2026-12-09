/**
 * Birth profiles and offline place search API methods.
 */
import type {
  BirthProfile,
  BirthProfileInput,
  PlaceResult,
} from '../types/user.ts';
import { apiClient } from './client.ts';

export const profilesApi = {
  list: async () => apiClient<BirthProfile[]>('/profiles'),
  get: async (id: string) => apiClient<BirthProfile>(`/profiles/${id}`),
  create: async (profile: BirthProfileInput) =>
    apiClient<BirthProfile>('/profiles', {
      method: 'POST',
      body: JSON.stringify(profile),
    }),
  update: async (id: string, updates: Partial<BirthProfileInput>) =>
    apiClient<BirthProfile>(`/profiles/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(updates),
    }),
  delete: async (id: string) =>
    apiClient<{ message: string }>(`/profiles/${id}`, { method: 'DELETE' }),
  searchPlaces: async (q: string) =>
    apiClient<PlaceResult[]>(`/places?q=${encodeURIComponent(q)}`),
};
