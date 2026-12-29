import React, { createContext, useContext, useEffect, useState } from 'react';
import { authApi, getStoredToken, setStoredToken } from '../services/api';
import { LanguageCode, UserProfile } from '../types';

interface AuthContextValue {
  user: UserProfile | null;
  isGuest: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (
    fullName: string,
    email: string,
    password: string,
    preferredLanguage: LanguageCode
  ) => Promise<void>;
  updateProfile: (updates: {
    fullName?: string;
    preferredLanguage?: LanguageCode;
  }) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setIsLoading(false);
      return;
    }

    authApi
      .getMe()
      .then((profile) => setUser(profile))
      .catch(() => {
        setStoredToken(null);
        setUser(null);
      })
      .finally(() => setIsLoading(false));
  }, []);

  const login = async (email: string, password: string) => {
    const session = await authApi.login(email, password);
    setStoredToken(session.accessToken);
    setUser(session.user);
  };

  const register = async (
    fullName: string,
    email: string,
    password: string,
    preferredLanguage: LanguageCode
  ) => {
    const session = await authApi.register(fullName, email, password, preferredLanguage);
    setStoredToken(session.accessToken);
    setUser(session.user);
  };

  const updateProfile = async (updates: {
    fullName?: string;
    preferredLanguage?: LanguageCode;
  }) => {
    const updated = await authApi.updateProfile(updates);
    setUser(updated);
  };

  const logout = () => {
    setStoredToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isGuest: !user,
        isLoading,
        login,
        register,
        updateProfile,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
