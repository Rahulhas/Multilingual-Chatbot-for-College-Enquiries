import React, { createContext, useContext, useEffect, useState } from 'react';
import { LanguageCode, ResolvedLanguage } from '../types';
import { resolveUiLanguage } from '../utils/i18n';
import { useAuth } from './AuthContext';

const LANG_STORAGE_KEY = 'campusai_language';

interface LanguageContextValue {
  preferredLanguage: LanguageCode;
  uiLanguage: ResolvedLanguage;
  setPreferredLanguage: (lang: LanguageCode) => void;
}

const LanguageContext = createContext<LanguageContextValue | undefined>(undefined);

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const [preferredLanguage, setPreferredLanguageState] = useState<LanguageCode>(() => {
    const saved = localStorage.getItem(LANG_STORAGE_KEY) as LanguageCode | null;
    return saved && ['auto', 'en', 'hi', 'kn'].includes(saved) ? saved : 'auto';
  });

  useEffect(() => {
    if (user?.preferredLanguage) {
      setPreferredLanguageState(user.preferredLanguage);
    }
  }, [user?.preferredLanguage]);

  const setPreferredLanguage = (lang: LanguageCode) => {
    // Manual language preference stays locked until user changes it again
    setPreferredLanguageState(lang);
    localStorage.setItem(LANG_STORAGE_KEY, lang);
  };

  return (
    <LanguageContext.Provider
      value={{
        preferredLanguage,
        uiLanguage: resolveUiLanguage(preferredLanguage),
        setPreferredLanguage,
      }}
    >
      {children}
    </LanguageContext.Provider>
  );
};

export function useLanguage(): LanguageContextValue {
  const ctx = useContext(LanguageContext);
  if (!ctx) {
    throw new Error('useLanguage must be used inside LanguageProvider');
  }
  return ctx;
}
