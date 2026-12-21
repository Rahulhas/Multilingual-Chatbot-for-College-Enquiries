import React from 'react';
import { Globe, Menu, Sparkles } from 'lucide-react';
import { LanguageCode } from '../types';
import { LANGUAGE_OPTIONS } from '../utils/i18n';

type WebSearchStatus = 'checking' | 'available' | 'unavailable';

interface ChatHeaderProps {
  preferredLanguage: LanguageCode;
  isGuest: boolean;
  webSearchStatus: WebSearchStatus;
  onOpenMobileMenu: () => void;
}

export const ChatHeader: React.FC<ChatHeaderProps> = ({
  preferredLanguage,
  isGuest,
  webSearchStatus,
  onOpenMobileMenu,
}) => {
  const activeLang = LANGUAGE_OPTIONS.find((l) => l.code === preferredLanguage);

  return (
    <header className="sticky top-0 z-20 flex items-center justify-between gap-3 border-b border-white/10 bg-midnight-900/75 px-4 py-3 backdrop-blur-xl sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="rounded-xl border border-white/10 bg-white/5 p-2 text-slate-300 hover:bg-white/10 lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-sm sm:text-base font-semibold text-white">CampusAI Assistant</h2>
            {isGuest && (
              <span className="rounded-full bg-white/5 px-2 py-0.5 text-[10px] font-medium text-slate-300 border border-white/10">
                Guest
              </span>
            )}
          </div>
          <p className="hidden sm:block text-xs text-slate-400">
            Multilingual College Enquiry • English • हिन्दी • ಕನ್ನಡ
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <span
          className={`hidden md:inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium ${
            webSearchStatus === 'available'
              ? 'border-emerald-400/25 bg-emerald-500/10 text-emerald-300'
              : 'border-amber-400/25 bg-amber-500/10 text-amber-200'
          }`}
          title={
            webSearchStatus === 'available'
              ? 'Live web search is configured'
              : 'Live web search is not configured or unavailable'
          }
        >
          <Sparkles className="h-3 w-3" />
          {webSearchStatus === 'available'
            ? 'RAG + Live Search Active'
            : webSearchStatus === 'checking'
              ? 'Checking Web Search…'
              : 'RAG Active · Live Search Off'}
        </span>

        <span className="inline-flex items-center gap-1.5 rounded-full border border-indigo-400/30 bg-indigo-500/15 px-2.5 py-1 text-xs font-medium text-indigo-200">
          <Globe className="h-3.5 w-3.5 text-cyan-300" />
          {activeLang?.nativeLabel ?? 'Auto'}
        </span>
      </div>
    </header>
  );
};
