/**
 * Authentication API methods: register, login, refresh, and logout.
 */
import { apiClient } from './client.ts';

// TODO: Implement refresh token rotation

export const authApi = {
  login: async (credentials: any) => apiClient('/auth/login', { method: 'POST', body: JSON.stringify(credentials) }),
  register: async (data: any) => apiClient('/auth/register', { method: 'POST', body: JSON.stringify(data) }),
  logout: async () => apiClient('/auth/logout', { method: 'POST' }),
  getMe: async () => apiClient('/me'),
};
