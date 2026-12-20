import React, { createContext, useContext, useState, useEffect } from 'react';
import { apiRequest, fetchCsrfToken, hasSession } from './api';

export interface User {
  id: number;
  email: string;
  phone?: string;
  role: 'patient' | 'admin';
  profile?: {
    display_name?: string;
    city?: string;
    locality?: string;
    pincode?: string;
    preferred_language?: string;
    default_budget_paise?: number;
  };
}

interface AuthContextType {
  user: User | null;
  loading: boolean;
  isGuest: boolean;
  setGuestMode: (isGuest: boolean) => void;
  login: (email: string, password: string) => Promise<{ success: boolean; error?: string }>;
  register: (payload: any) => Promise<{ success: boolean; error?: string }>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [isGuest, setIsGuest] = useState(false);

  const refreshUser = async () => {
    try {
      await fetchCsrfToken();
      // The CSRF probe reports session state: skip the /auth/me call entirely
      // when no session cookie exists (avoids a 401 console error per visit).
      if (hasSession() === false) {
        setUser(null);
        return;
      }
      const res = await apiRequest<User>('/api/v1/auth/me');
      if (res.data) {
        setUser(res.data);
        setIsGuest(false);
      } else {
        setUser(null);
      }
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const res = await apiRequest<User>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    if (res.data) {
      setUser(res.data);
      setIsGuest(false);
      return { success: true };
    }
    return { success: false, error: res.error };
  };

  const register = async (payload: any) => {
    const res = await apiRequest<User>('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    if (res.data) {
      setUser(res.data);
      setIsGuest(false);
      return { success: true };
    }
    return { success: false, error: res.error };
  };

  const logout = async () => {
    await apiRequest('/api/v1/auth/logout', { method: 'POST' });
    setUser(null);
    setIsGuest(false);
  };

  const setGuestMode = (guest: boolean) => {
    setIsGuest(guest);
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, isGuest, setGuestMode, login, register, logout, refreshUser }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
