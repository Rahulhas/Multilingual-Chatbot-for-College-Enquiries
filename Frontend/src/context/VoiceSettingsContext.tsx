import React, { createContext, useContext, useState } from 'react';
import { VoiceSettings } from '../types';

const VOICE_SETTINGS_STORAGE_KEY = 'campusai_voice_settings';

const DEFAULT_SETTINGS: VoiceSettings = {
  gender: 'female',
  style: 'natural',
  speed: 1,
  pitch: 1,
};

function readVoiceSettings(): VoiceSettings {
  const saved = localStorage.getItem(VOICE_SETTINGS_STORAGE_KEY);
  if (!saved) return DEFAULT_SETTINGS;

  try {
    const parsed: unknown = JSON.parse(saved);
    if (typeof parsed !== 'object' || parsed === null) return DEFAULT_SETTINGS;

    const values = parsed as Record<string, unknown>;
    return {
      gender: values.gender === 'male' ? 'male' : 'female',
      style:
        values.style === 'friendly' ||
        values.style === 'professional' ||
        values.style === 'calm' ||
        values.style === 'energetic'
          ? values.style
          : 'natural',
      speed:
        typeof values.speed === 'number' && [0.8, 1, 1.2].includes(values.speed)
          ? values.speed
          : 1,
      pitch:
        typeof values.pitch === 'number' && [0.8, 1, 1.2].includes(values.pitch)
          ? values.pitch
          : 1,
    };
  } catch {
    return DEFAULT_SETTINGS;
  }
}

interface VoiceSettingsContextValue {
  voiceSettings: VoiceSettings;
  setVoiceSettings: (settings: VoiceSettings) => void;
}

const VoiceSettingsContext = createContext<VoiceSettingsContextValue | undefined>(undefined);

export const VoiceSettingsProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [voiceSettings, setVoiceSettingsState] = useState<VoiceSettings>(readVoiceSettings);

  const setVoiceSettings = (settings: VoiceSettings) => {
    localStorage.setItem(VOICE_SETTINGS_STORAGE_KEY, JSON.stringify(settings));
    setVoiceSettingsState(settings);
  };

  return (
    <VoiceSettingsContext.Provider value={{ voiceSettings, setVoiceSettings }}>
      {children}
    </VoiceSettingsContext.Provider>
  );
};

export function useVoiceSettings(): VoiceSettingsContextValue {
  const context = useContext(VoiceSettingsContext);
  if (!context) {
    throw new Error('useVoiceSettings must be used inside VoiceSettingsProvider');
  }
  return context;
}
