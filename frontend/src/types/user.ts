/**
 * TypeScript types for User, Auth tokens, Birth Profiles, and Places.
 */

export type LanguageCode = 'en' | 'gu' | 'hi';
export type TimeAccuracy = 'exact' | 'approximate_15m' | 'approximate_1h' | 'unknown';

export interface User {
  id: string;
  email: string;
  language: LanguageCode | string;
  plan: 'free' | 'pro' | 'admin' | string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in_seconds: number;
}

export interface BirthProfile {
  id: string;
  user_id: string;
  name: string;
  date: string;
  time: string;
  lat: number;
  lon: number;
  timezone: string;
  place_name: string;
  time_accuracy: TimeAccuracy;
  language: LanguageCode;
  created_at: string;
  updated_at: string;
}

export interface BirthProfileInput {
  name: string;
  date: string;
  time: string;
  lat: number;
  lon: number;
  timezone: string;
  place_name: string;
  time_accuracy: TimeAccuracy;
  language: LanguageCode;
}

export interface PlaceResult {
  id?: string;
  name: string;
  lat: number;
  lon: number;
  timezone: string;
}
