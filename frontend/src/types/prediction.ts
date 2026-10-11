/**
 * TypeScript types for AI predictions, evidence citations, and user feedback.
 */

export interface PredictionEvidence {
  ruleIds: string[];
  sourceIds: string[];
}

export interface Prediction {
  id: string;
  userId: string;
  chartSnapshotId: string;
  question: string;
  interpretation: string;
  timePeriod: string;
  supportingRules: string[];
  sources: string[];
  limitations: string[];
  followUpQuestions: string[];
  confidenceNotes: string;
  createdAt: string;
}
