/**
 * Authentication API methods: register, login, refresh, logout, and /me.
 */
import type { LanguageCode, TokenResponse, User } from '../types/user.ts';
import { apiClient } from './client.ts';

export const authApi = {
  login: async (credentials: { email: string; password: string }) =>
    apiClient<TokenResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials),
    }),
  register: async (data: {
    email: string;
    password: string;
    language?: LanguageCode;
  }) =>
    apiClient<TokenResponse>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  logout: async () =>
    apiClient<{ message: string }>('/auth/logout', { method: 'POST' }),
  getMe: async () => apiClient<User>('/me'),
};
