/**
 * Admin Auth Context Provider.
 */
import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { login as apiLogin, getProfile, logout as apiLogout, getToken } from '../api/client';

const AuthContext = createContext(null);

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const token = getToken();
    if (token) {
      getProfile()
        .then(u => {
          if (u.role === 'admin') setUser(u);
          else { apiLogout(); setUser(null); }
        })
        .catch(() => { apiLogout(); setUser(null); })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = useCallback(async (username, password) => {
    setError(null);
    try {
      const data = await apiLogin(username, password);
      if (data.role !== 'admin') {
        apiLogout();
        throw new Error('Admin access required');
      }
      const profile = await getProfile();
      setUser(profile);
      return profile;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, []);

  const logout = useCallback(() => { apiLogout(); setUser(null); }, []);

  return (
    <AuthContext.Provider value={{ user, loading, error, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}
