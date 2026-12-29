import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowLeft,
  CheckCircle2,
  Loader2,
  Save,
  Settings as SettingsIcon,
  Volume2,
} from 'lucide-react';
import { DashboardLayout } from '../components/DashboardLayout';
import { LanguageSelector } from '../components/LanguageSelector';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { useVoiceSettings } from '../context/VoiceSettingsContext';
import { LanguageCode, SpeechStyle, VoiceGender, VoiceSettings } from '../types';

const SELECT_CLASS =
  'w-full rounded-xl border border-white/10 bg-midnight-950/75 px-3.5 py-2.5 text-sm text-white focus:border-indigo-400 focus:outline-none';

export const SettingsPage: React.FC = () => {
  const { user, updateProfile } = useAuth();
  const { preferredLanguage, setPreferredLanguage } = useLanguage();
  const { voiceSettings, setVoiceSettings } = useVoiceSettings();
  const [language, setLanguage] = useState<LanguageCode>(preferredLanguage);
  const [voice, setVoice] = useState<VoiceSettings>(voiceSettings);
  const [saving, setSaving] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => setLanguage(preferredLanguage), [preferredLanguage]);
  useEffect(() => setVoice(voiceSettings), [voiceSettings]);

  const updateVoice = <K extends keyof VoiceSettings>(key: K, value: VoiceSettings[K]) => {
    setVoice((current) => ({ ...current, [key]: value }));
  };

  const handleSave = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setStatusMessage(null);
    setError(null);
    try {
      if (user) {
        await updateProfile({ preferredLanguage: language });
      }
      setPreferredLanguage(language);
      setVoiceSettings(voice);
      setStatusMessage('Settings saved successfully.');
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : 'Could not save settings.');
    } finally {
      setSaving(false);
    }
  };

  const genderOptions: { value: VoiceGender; label: string }[] = [
    { value: 'female', label: 'Female' },
    { value: 'male', label: 'Male' },
  ];
  const styleOptions: { value: SpeechStyle; label: string }[] = [
    { value: 'natural', label: 'Natural' },
    { value: 'friendly', label: 'Friendly' },
    { value: 'professional', label: 'Professional' },
    { value: 'calm', label: 'Calm' },
    { value: 'energetic', label: 'Energetic' },
  ];

  return (
    <DashboardLayout showWebSearchStatus={false}>
      <div className="flex min-h-full w-full items-center justify-center p-4 sm:p-8">
        <div className="w-full max-w-2xl rounded-[24px] border border-white/[0.09] bg-[#08090f]/80 p-6 shadow-2xl sm:p-8">
          <Link
            to="/"
            className="mb-6 inline-flex items-center gap-1.5 text-xs text-slate-400 transition hover:text-cyan-300"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Chat
          </Link>
          <div className="mb-6 flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-indigo-400/30 bg-indigo-500/20 text-indigo-200">
              <SettingsIcon className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">Settings</h1>
              <p className="text-xs text-slate-400">Language and voice preferences</p>
            </div>
          </div>

          {statusMessage && (
            <div className="mb-4 flex items-center gap-2 rounded-xl border border-emerald-500/35 bg-emerald-950/30 px-3.5 py-2.5 text-xs text-emerald-200">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
              {statusMessage}
            </div>
          )}
          {error && (
            <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-950/40 px-3.5 py-2.5 text-xs text-rose-200">
              {error}
            </div>
          )}

          <form onSubmit={(event) => void handleSave(event)} className="space-y-6">
          <section className="space-y-3">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
              Language
            </h2>
            <LanguageSelector value={language} onChange={setLanguage} />
          </section>

          <section className="space-y-4">
            <h2 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
              <Volume2 className="h-4 w-4 text-violet-300" />
              Voice
            </h2>

            <fieldset>
              <legend className="mb-2 block text-xs font-medium text-slate-300">Voice</legend>
              <div className="grid grid-cols-2 gap-2">
                {genderOptions.map((option) => (
                  <button
                    key={option.value}
                    type="button"
                    aria-pressed={voice.gender === option.value}
                    onClick={() => updateVoice('gender', option.value)}
                    className={`rounded-xl border px-3 py-2.5 text-sm transition ${
                      voice.gender === option.value
                        ? 'border-violet-300/40 bg-violet-400/15 text-violet-100'
                        : 'border-white/10 bg-white/[0.03] text-slate-400 hover:bg-white/[0.07]'
                    }`}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
            </fieldset>

            <label className="block text-xs font-medium text-slate-300">
              Speaking style
              <select
                value={voice.style}
                onChange={(event) => {
                  const selected = styleOptions.find((option) => option.value === event.target.value);
                  if (selected) updateVoice('style', selected.value);
                }}
                className={`${SELECT_CLASS} mt-2`}
              >
                {styleOptions.map((option) => (
                  <option key={option.value} value={option.value} className="bg-slate-900">
                    {option.label}
                  </option>
                ))}
              </select>
            </label>

            <div className="grid grid-cols-2 gap-3">
              <label className="block text-xs font-medium text-slate-300">
                Speaking speed
                <select
                  value={voice.speed}
                  onChange={(event) => updateVoice('speed', Number(event.target.value))}
                  className={`${SELECT_CLASS} mt-2`}
                >
                  <option value={0.8} className="bg-slate-900">
                    Slow
                  </option>
                  <option value={1} className="bg-slate-900">
                    Normal
                  </option>
                  <option value={1.2} className="bg-slate-900">
                    Fast
                  </option>
                </select>
              </label>
              <label className="block text-xs font-medium text-slate-300">
                Voice pitch
                <select
                  value={voice.pitch}
                  onChange={(event) => updateVoice('pitch', Number(event.target.value))}
                  className={`${SELECT_CLASS} mt-2`}
                >
                  <option value={0.8} className="bg-slate-900">
                    Low
                  </option>
                  <option value={1} className="bg-slate-900">
                    Normal
                  </option>
                  <option value={1.2} className="bg-slate-900">
                    High
                  </option>
                </select>
              </label>
            </div>
          </section>

            <button
              type="submit"
              disabled={saving}
              className="flex w-full items-center justify-center gap-2 rounded-xl cosmic-gradient py-2.5 text-sm font-semibold text-white shadow-glow transition hover:brightness-110 disabled:opacity-60"
            >
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
              Save Settings
            </button>
          </form>
        </div>
      </div>
    </DashboardLayout>
  );
};
