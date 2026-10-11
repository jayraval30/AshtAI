/**
 * TypeScript types for User and Profile accounts.
 */

export interface User {
  id: string;
  email: string;
  language: string;
  plan: 'free' | 'pro' | 'admin';
}

export interface BirthProfile {
  id: string;
  userId: string;
  name: string;
  birthDate: string;
  birthTime: string;
  place: string;
  latitude: number;
  longitude: number;
  timezone: string;
  birthTimeAccuracy: string;
}
