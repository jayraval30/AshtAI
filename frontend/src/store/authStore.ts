/**
 * Authentication state store.
 * Tracks access tokens, authenticated user details, and active role entitlements.
 */
// TODO: Migrate to Zustand or lightweight reactive signals

interface AuthState {
  token: string | null;
  user: any | null;
}

export const authStore: AuthState = {
  token: localStorage.getItem('access_token'),
  user: null,
};
