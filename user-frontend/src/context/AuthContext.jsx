/**
 * Authentication Context Provider.
 *
 * @description Provides user auth state (token, user profile, login/logout)
 * to the entire component tree via React Context.
 */
import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { login as apiLogin, register as apiRegister, getProfile, logout as apiLogout, getToken } from '../api/client';

const AuthContext = createContext(null);

/**
 * Hook to access auth context.
 * @returns {{ user, loading, error, login, register, logout }}
 */
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}

/**
 * Auth provider component.
 * @param {{ children: React.ReactNode }} props
 */
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Check for existing token on mount
  useEffect(() => {
    const token = getToken();
    if (token) {
      getProfile()
        .then(setUser)
        .catch(() => {
          apiLogout();
          setUser(null);
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = useCallback(async (username, password) => {
    setError(null);
    try {
      await apiLogin(username, password);
      const profile = await getProfile();
      setUser(profile);
      return profile;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, []);

  const register = useCallback(async (username, password, email) => {
    setError(null);
    try {
      await apiRegister(username, password, email);
      const profile = await getProfile();
      setUser(profile);
      return profile;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, []);

  const logout = useCallback(() => {
    apiLogout();
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, error, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}
