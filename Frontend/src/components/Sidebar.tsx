import React from 'react';
import { Link } from 'react-router-dom';
import {
  GraduationCap,
  LogIn,
  LogOut,
  MessageSquare,
  Plus,
  Trash2,
  User as UserIcon,
  UserPlus,
  X,
} from 'lucide-react';
import { ConversationSummary, LanguageCode, ResolvedLanguage, UserProfile } from '../types';
import { UI_COPY } from '../utils/i18n';
import { LanguageSelector } from './LanguageSelector';

interface SidebarProps {
  user: UserProfile | null;
  preferredLanguage: LanguageCode;
  uiLanguage: ResolvedLanguage;
  conversations: ConversationSummary[];
  activeConversationId: string | null;
  isOpenMobile: boolean;
  onCloseMobile: () => void;
  onChangeLanguage: (lang: LanguageCode) => void;
  onNewChat: () => void;
  onSelectConversation: (id: string) => void;
  onDeleteConversation: (id: string) => void;
  onLogout: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  user,
  preferredLanguage,
  uiLanguage,
  conversations,
  activeConversationId,
  isOpenMobile,
  onCloseMobile,
  onChangeLanguage,
  onNewChat,
  onSelectConversation,
  onDeleteConversation,
  onLogout,
}) => {
  const copy = UI_COPY[uiLanguage];

  const sidebarContent = (
    <div className="flex h-full flex-col bg-midnight-950/95 border-r border-white/10 p-4 w-72">
      {/* Brand */}
      <div className="mb-5 flex items-center justify-between">
        <Link to="/" onClick={onCloseMobile} className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl cosmic-gradient shadow-glow">
            <GraduationCap className="h-5 w-5 text-white" />
          </div>
          <div>
            <span className="block text-sm font-bold text-white">CampusAI</span>
            <span className="block text-[11px] text-slate-400">College Enquiry</span>
          </div>
        </Link>

        <button
          type="button"
          onClick={onCloseMobile}
          className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-white lg:hidden"
          aria-label="Close sidebar"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* New Chat */}
      <button
        type="button"
        onClick={() => {
          onNewChat();
          onCloseMobile();
        }}
        className="mb-4 flex w-full items-center justify-center gap-2 rounded-xl cosmic-gradient px-3.5 py-2.5 text-sm font-semibold text-white shadow-glow transition hover:brightness-110"
      >
        <Plus className="h-4 w-4" />
        New Conversation
      </button>

      {/* Language Selector */}
      <div className="mb-5">
        <LanguageSelector value={preferredLanguage} onChange={onChangeLanguage} />
      </div>

      {/* Saved History or Guest Notice */}
      <div className="flex-1 overflow-y-auto pr-1">
        {user ? (
          <div>
            <p className="mb-2 px-1 text-[11px] font-medium uppercase tracking-wider text-slate-400">
              Saved Conversations
            </p>
            {conversations.length === 0 ? (
              <p className="px-2 py-4 text-xs text-slate-500">
                No saved chats yet. Start asking questions!
              </p>
            ) : (
              <div className="space-y-1">
                {conversations.map((conv) => {
                  const isActive = conv.id === activeConversationId;
                  return (
                    <div
                      key={conv.id}
                      className={`group flex items-center justify-between rounded-xl px-2.5 py-2 text-xs transition ${
                        isActive
                          ? 'bg-indigo-500/20 text-white border border-indigo-400/30'
                          : 'text-slate-300 hover:bg-white/5 border border-transparent'
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => {
                          onSelectConversation(conv.id);
                          onCloseMobile();
                        }}
                        className="flex min-w-0 flex-1 items-center gap-2 text-left"
                      >
                        <MessageSquare className="h-3.5 w-3.5 shrink-0 text-cyan-400" />
                        <span className="truncate">{conv.title}</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => onDeleteConversation(conv.id)}
                        title="Delete conversation"
                        className="ml-1 rounded-md p-1 text-slate-500 opacity-0 group-hover:opacity-100 hover:bg-rose-500/20 hover:text-rose-300 transition"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        ) : (
          <div className="rounded-xl glass-card p-3.5 text-xs leading-relaxed text-slate-300">
            <p className="font-medium text-cyan-300 mb-1">Guest Access Active</p>
            <p className="text-slate-400">{copy.guestBanner}</p>
          </div>
        )}
      </div>

      {/* Auth / Profile Footer */}
      <div className="mt-4 pt-3 border-t border-white/10">
        {user ? (
          <div className="space-y-2">
            <Link
              to="/profile"
              onClick={onCloseMobile}
              className="flex items-center gap-2.5 rounded-xl px-2.5 py-2 hover:bg-white/5 transition"
            >
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-indigo-500/25 text-indigo-200 border border-indigo-400/30">
                <UserIcon className="h-4 w-4" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-semibold text-white">{user.fullName}</p>
                <p className="truncate text-[11px] text-slate-400">{user.email}</p>
              </div>
            </Link>

            <button
              type="button"
              onClick={onLogout}
              className="flex w-full items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-xs font-medium text-slate-300 hover:bg-white/10 hover:text-white transition"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign Out
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-2">
            <Link
              to="/login"
              onClick={onCloseMobile}
              className="flex items-center justify-center gap-1.5 rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-white/10 transition"
            >
              <LogIn className="h-3.5 w-3.5" />
              Sign In
            </Link>
            <Link
              to="/register"
              onClick={onCloseMobile}
              className="flex items-center justify-center gap-1.5 rounded-xl bg-indigo-500/25 border border-indigo-400/35 px-3 py-2 text-xs font-medium text-indigo-100 hover:bg-indigo-500/35 transition"
            >
              <UserPlus className="h-3.5 w-3.5" />
              Register
            </Link>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop persistent sidebar */}
      <aside className="hidden lg:block h-full shrink-0">{sidebarContent}</aside>

      {/* Mobile slide-over drawer */}
      {isOpenMobile && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-sm"
            onClick={onCloseMobile}
          />
          <div className="relative z-10 h-full">{sidebarContent}</div>
        </div>
      )}
    </>
  );
};
