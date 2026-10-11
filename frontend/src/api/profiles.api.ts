/**
 * Birth profiles API methods: CRUD and place searching.
 */
import { apiClient } from './client.ts';

// TODO: Connect with ProfileService backend endpoints

export const profilesApi = {
  list: async () => apiClient('/profiles'),
  get: async (id: string) => apiClient(`/profiles/${id}`),
  create: async (profile: any) => apiClient('/profiles', { method: 'POST', body: JSON.stringify(profile) }),
  update: async (id: string, updates: any) => apiClient(`/profiles/${id}`, { method: 'PATCH', body: JSON.stringify(updates) }),
  delete: async (id: string) => apiClient(`/profiles/${id}`, { method: 'DELETE' }),
  searchPlaces: async (q: string) => apiClient(`/places/search?q=${encodeURIComponent(q)}`),
};
