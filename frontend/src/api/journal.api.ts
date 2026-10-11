/**
 * Reading journal, outcome reports, and feedback API methods.
 */
import { apiClient } from './client.ts';

// TODO: Connect with journal and prediction outcome endpoints

export const journalApi = {
  listEntries: async () => apiClient('/journal'),
  reportOutcome: async (predictionId: string, outcome: { reported_outcome: string; accuracy_rating: number }) =>
    apiClient(`/predictions/${predictionId}/outcome`, { method: 'POST', body: JSON.stringify(outcome) }),
  submitFeedback: async (predictionId: string, feedback: { rating: number; comment?: string }) =>
    apiClient(`/feedback?prediction_id=${predictionId}`, { method: 'POST', body: JSON.stringify(feedback) }),
};
