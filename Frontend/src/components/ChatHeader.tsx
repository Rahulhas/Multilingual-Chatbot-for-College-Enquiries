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
  onToggleSidebar: () => void;
  isSidebarCollapsed: boolean;
  showWebSearchStatus?: boolean;
}

export const ChatHeader: React.FC<ChatHeaderProps> = ({
  preferredLanguage,
  isGuest,
  webSearchStatus,
  onOpenMobileMenu,
  onToggleSidebar,
  isSidebarCollapsed,
  showWebSearchStatus = true,
}) => {
  const activeLang = LANGUAGE_OPTIONS.find((l) => l.code === preferredLanguage);

  return (
    <header className="relative z-10 flex items-center justify-between gap-3 px-4 py-4 sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="rounded-full border border-white/[0.08] bg-white/[0.035] p-2 text-slate-300 transition hover:bg-white/[0.08] lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </button>
        <button
          type="button"
          onClick={onToggleSidebar}
          className="hidden rounded-full border border-white/[0.08] bg-white/[0.035] p-2 text-slate-300 transition hover:bg-white/[0.08] lg:inline-flex"
          aria-label={isSidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          aria-expanded={!isSidebarCollapsed}
          title={isSidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          <Menu className="h-5 w-5" />
        </button>

        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xs font-medium text-slate-200 sm:text-sm">CampusAI Assistant</h2>
            {isGuest && (
              <span className="rounded-full border border-white/[0.08] bg-white/[0.035] px-2 py-0.5 text-[10px] font-medium text-slate-400">
                Guest
              </span>
            )}
          </div>
          <p className="hidden text-[11px] text-slate-500 sm:block">
            Multilingual College Enquiry • English • हिन्दी • ಕನ್ನಡ
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2">
        {showWebSearchStatus && (
          <span
            className="hidden items-center gap-1.5 rounded-full border border-white/[0.08] bg-white/[0.035] px-3 py-2 text-[10px] font-medium text-slate-400 md:inline-flex"
            title={
              webSearchStatus === 'available'
                ? 'Live web search is configured'
                : 'Live web search is not configured or unavailable'
            }
          >
            <Sparkles
              className={`h-3 w-3 ${webSearchStatus === 'available' ? 'text-violet-200' : 'text-slate-500'}`}
            />
            {webSearchStatus === 'available'
              ? 'RAG + Live Search Active'
              : webSearchStatus === 'checking'
                ? 'Checking Web Search…'
                : 'RAG Active · Live Search Off'}
          </span>
        )}

        <span className="inline-flex items-center gap-1.5 rounded-full border border-white/[0.08] bg-white/[0.035] px-3 py-2 text-[10px] font-medium text-slate-300">
          <Globe className="h-3.5 w-3.5 text-slate-400" />
          {activeLang?.nativeLabel ?? 'Auto'}
        </span>
      </div>
    </header>
  );
};
