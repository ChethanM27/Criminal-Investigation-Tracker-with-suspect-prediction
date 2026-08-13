import { createContext, useContext, useState, useCallback } from 'react';
import client from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [username, setUsername] = useState(localStorage.getItem('cit_username'));
  const [role, setRole] = useState(localStorage.getItem('cit_role'));
  const [badgeNumber, setBadgeNumber] = useState(localStorage.getItem('cit_badge'));
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  const login = useCallback(async (user, pass) => {
    setLoading(true);
    setError(null);
    try {
      const resp = await client.post('/auth/token/', { username: user, password: pass });
      localStorage.setItem('cit_access_token', resp.data.access);
      localStorage.setItem('cit_refresh_token', resp.data.refresh);
      localStorage.setItem('cit_username', user);
      setUsername(user);

      const meResp = await client.get('/me/', { headers: { Authorization: `Bearer ${resp.data.access}` } });
      localStorage.setItem('cit_role', meResp.data.role || '');
      localStorage.setItem('cit_badge', meResp.data.badge_number || '');
      setRole(meResp.data.role);
      setBadgeNumber(meResp.data.badge_number);

      return true;
    } catch (e) {
      setError('Invalid username or password.');
      return false;
    } finally {
      setLoading(false);
    }
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('cit_access_token');
    localStorage.removeItem('cit_refresh_token');
    localStorage.removeItem('cit_username');
    localStorage.removeItem('cit_role');
    localStorage.removeItem('cit_badge');
    setUsername(null);
    setRole(null);
  }, []);

  const isAuthenticated = !!localStorage.getItem('cit_access_token');
  const canConfirmSuspects = role === 'SUPERVISOR' || role === 'ADMIN';

  return (
    <AuthContext.Provider value={{ username, role, badgeNumber, canConfirmSuspects, login, logout, isAuthenticated, error, loading }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
