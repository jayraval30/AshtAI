/**
 * Authentication custom hook.
 * Exposes current session state, login, and logout handlers.
 */
import { useState } from 'react';

// TODO: Connect with authStore and persistent local storage

export function useAuth() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState<any>(null);

  const login = async () => {
    // TODO: Delegate to authApi.login
    setIsAuthenticated(true);
  };

  const logout = async () => {
    // TODO: Delegate to authApi.logout
    setIsAuthenticated(false);
    setUser(null);
  };

  return { isAuthenticated, user, login, logout };
}
