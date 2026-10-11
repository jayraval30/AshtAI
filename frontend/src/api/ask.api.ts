/**
 * AI Astrologer consultation and chat API methods.
 */
import { apiClient } from './client.ts';

// TODO: Connect with backend ask and chat sessions endpoints

export const askApi = {
  ask: async (payload: { profile_id: string; question: string; language?: string }) =>
    apiClient('/ask', { method: 'POST', body: JSON.stringify(payload) }),
  listSessions: async () => apiClient('/chat/sessions'),
  getSession: async (id: string) => apiClient(`/chat/sessions/${id}`),
};
