/**
 * Authentication custom hook backed by AuthContext.
 */
import { useAuthContext } from '../../context/AuthContext.tsx';

export function useAuth() {
  return useAuthContext();
}
