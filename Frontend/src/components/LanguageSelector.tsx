import React from 'react';
import { Globe } from 'lucide-react';
import { LanguageCode } from '../types';
import { LANGUAGE_OPTIONS } from '../utils/i18n';

interface LanguageSelectorProps {
  value: LanguageCode;
  onChange: (lang: LanguageCode) => void;
  compact?: boolean;
}

export const LanguageSelector: React.FC<LanguageSelectorProps> = ({
  value,
  onChange,
  compact = false,
}) => {
  return (
    <div className="space-y-1.5">
      {!compact && (
        <div className="flex items-center justify-between px-1 text-[11px] font-medium uppercase tracking-wider text-slate-400">
          <span className="flex items-center gap-1.5">
            <Globe className="h-3.5 w-3.5 text-cyan-400" />
            Language
          </span>
          <span className="text-[10px] text-slate-500">
            {value === 'auto' ? 'Auto-detect' : 'Locked'}
          </span>
        </div>
      )}

      <div className="grid grid-cols-2 gap-1.5 rounded-xl bg-midnight-950/80 p-1.5 border border-white/5">
        {LANGUAGE_OPTIONS.map((option) => {
          const active = value === option.code;
          return (
            <button
              key={option.code}
              type="button"
              onClick={() => onChange(option.code)}
              className={`rounded-lg px-2.5 py-1.5 text-xs font-medium transition-all ${
                active
                  ? 'bg-indigo-500/25 text-cyan-200 border border-indigo-400/40 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-white/5 border border-transparent'
              }`}
            >
              {option.nativeLabel}
            </button>
          );
        })}
      </div>
    </div>
  );
};
