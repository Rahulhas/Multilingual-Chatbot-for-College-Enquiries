import React from 'react';
import { Link } from 'react-router-dom';
import {
  BookOpen,
  Settings as SettingsIcon,
  GraduationCap,
  LogIn,
  LogOut,
  MessageSquare,
  Plus,
  PanelLeftOpen,
  Trash2,
  User as UserIcon,
  UserPlus,
  X,
} from 'lucide-react';
import { ConversationSummary, ResolvedLanguage, UserProfile } from '../types';
import { UI_COPY } from '../utils/i18n';

interface SidebarProps {
  user: UserProfile | null;
  uiLanguage: ResolvedLanguage;
  conversations: ConversationSummary[];
  activeConversationId: string | null;
  isCollapsed: boolean;
  isOpenMobile: boolean;
  onToggleCollapsed: () => void;
  onCloseMobile: () => void;
  onNewChat: () => void;
  onSelectConversation: (id: string) => void;
  onDeleteConversation: (id: string) => void;
  onLogout: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  user,
  uiLanguage,
  conversations,
  activeConversationId,
  isCollapsed,
  isOpenMobile,
  onToggleCollapsed,
  onCloseMobile,
  onNewChat,
  onSelectConversation,
  onDeleteConversation,
  onLogout,
}) => {
  const copy = UI_COPY[uiLanguage];

  const sidebarContent = (
    <div className="flex h-full w-56 flex-col border-r border-white/[0.07] bg-[#07080d] px-4 py-5">
      <div className="mb-8 flex items-center justify-between">
        <Link to="/" onClick={onCloseMobile} className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-full border border-white/10 bg-white/[0.08]">
            <GraduationCap className="h-4 w-4 text-violet-100" />
          </div>
          <div>
            <span className="block text-sm font-semibold tracking-tight text-white">CampusAI</span>
            <span className="block text-[10px] text-slate-500">College assistant</span>
          </div>
        </Link>

        <button
          type="button"
          onClick={onCloseMobile}
          className="rounded-lg p-1.5 text-slate-400 transition hover:bg-white/10 hover:text-white lg:hidden"
          aria-label="Close sidebar"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <button
        type="button"
        onClick={() => {
          onNewChat();
          onCloseMobile();
        }}
        className="mb-7 flex w-full items-center gap-2.5 rounded-xl border border-white/[0.08] bg-white/[0.07] px-3.5 py-2.5 text-left text-xs font-medium text-slate-100 transition hover:border-white/15 hover:bg-white/10"
      >
        <Plus className="h-4 w-4 text-violet-200" />
        New Conversation
      </button>

      <div className="flex-1 overflow-y-auto pr-1">
        {user ? (
          <div>
            <p className="mb-2 flex items-center gap-2 px-1 text-[10px] font-medium uppercase tracking-[0.16em] text-slate-500">
              <BookOpen className="h-3 w-3" />
              Recent conversations
            </p>
            {conversations.length === 0 ? (
              <p className="px-2 py-4 text-[11px] leading-relaxed text-slate-500">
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
                          ? 'border border-white/10 bg-white/[0.08] text-white'
                          : 'border border-transparent text-slate-400 hover:bg-white/[0.04] hover:text-slate-200'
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
                        <MessageSquare className="h-3.5 w-3.5 shrink-0 text-slate-500" />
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
          <div className="rounded-xl border border-white/[0.07] bg-white/[0.025] p-3.5 text-xs leading-relaxed text-slate-300">
            <p className="mb-1 font-medium text-slate-200">Guest access</p>
            <p className="text-slate-400">{copy.guestBanner}</p>
          </div>
        )}
      </div>

      <div className="mt-4 pt-3 border-t border-white/10">
        {user ? (
          <div className="space-y-2">
            <Link
              to="/settings"
              onClick={onCloseMobile}
              className="flex items-center gap-2.5 rounded-xl px-2.5 py-2 text-slate-300 hover:bg-white/5 transition"
            >
              <div className="flex h-8 w-8 items-center justify-center rounded-full border border-white/10 bg-white/[0.07] text-slate-200">
                <SettingsIcon className="h-4 w-4" />
              </div>
              <span className="text-xs font-medium">Settings</span>
            </Link>

            <Link
              to="/profile"
              onClick={onCloseMobile}
              className="flex items-center gap-2.5 rounded-xl px-2.5 py-2 hover:bg-white/5 transition"
            >
              <div className="flex h-8 w-8 items-center justify-center rounded-full border border-white/10 bg-white/[0.07] text-slate-200">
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
              className="flex w-full items-center justify-center gap-2 rounded-xl border border-white/[0.08] bg-white/[0.03] px-3 py-2 text-xs font-medium text-slate-400 transition hover:bg-white/[0.07] hover:text-white"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign Out
            </button>
          </div>
        ) : (
          <div className="space-y-2">
            <Link
              to="/settings"
              onClick={onCloseMobile}
              className="flex items-center gap-2.5 rounded-xl px-2.5 py-2 text-slate-300 hover:bg-white/5 transition"
            >
              <div className="flex h-8 w-8 items-center justify-center rounded-full border border-white/10 bg-white/[0.07] text-slate-200">
                <SettingsIcon className="h-4 w-4" />
              </div>
              <span className="text-xs font-medium">Settings</span>
            </Link>

            <div className="grid grid-cols-2 gap-2">
              <Link
                to="/login"
                onClick={onCloseMobile}
                className="flex items-center justify-center gap-1.5 whitespace-nowrap rounded-xl border border-white/[0.08] bg-white/[0.03] px-2.5 py-2 text-xs font-medium text-slate-300 transition hover:bg-white/[0.07]"
              >
                <LogIn className="h-3.5 w-3.5" />
                Sign In
              </Link>
              <Link
                to="/register"
                onClick={onCloseMobile}
                className="flex items-center justify-center gap-1.5 whitespace-nowrap rounded-xl border border-violet-300/20 bg-violet-400/10 px-2.5 py-2 text-xs font-medium text-violet-100 transition hover:bg-violet-400/15"
              >
                <UserPlus className="h-3.5 w-3.5" />
                Register
              </Link>
            </div>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <>
      <aside
        className={`hidden h-full shrink-0 overflow-hidden transition-[width] duration-300 ease-in-out lg:block ${
          isCollapsed ? 'w-16' : 'w-56'
        }`}
      >
        {isCollapsed ? (
          <div className="flex h-full w-16 flex-col items-center border-r border-white/[0.07] bg-[#07080d] py-5">
            <Link
              to="/"
              title="CampusAI home"
              aria-label="CampusAI home"
              className="mb-8 flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-white/[0.08] text-violet-100"
            >
              <GraduationCap className="h-4 w-4" />
            </Link>
            <button
              type="button"
              onClick={onNewChat}
              title="New conversation"
              aria-label="New conversation"
              className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl border border-white/[0.08] bg-white/[0.06] text-violet-100 transition hover:bg-white/10"
            >
              <Plus className="h-5 w-5" />
            </button>
            <button
              type="button"
              onClick={onToggleCollapsed}
              title="Show conversations"
              aria-label="Expand sidebar"
              className="flex h-10 w-10 items-center justify-center rounded-xl text-slate-400 transition hover:bg-white/[0.07] hover:text-white"
            >
              <PanelLeftOpen className="h-5 w-5" />
            </button>
            <div className="mt-auto flex flex-col items-center gap-2">
              <Link
                to="/settings"
                title="Settings"
                aria-label="Settings"
                className="flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-white/[0.07] text-slate-300 transition hover:bg-white/10 hover:text-white"
              >
                <SettingsIcon className="h-4 w-4" />
              </Link>
              {user ? (
                <Link
                  to="/profile"
                  title={user.fullName}
                  aria-label="Open profile"
                  className="flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-white/[0.07] text-slate-200"
                >
                  <UserIcon className="h-4 w-4" />
                </Link>
              ) : (
                <Link
                  to="/login"
                  title="Sign in"
                  aria-label="Sign in"
                  className="flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-white/[0.07] text-slate-300"
                >
                  <LogIn className="h-4 w-4" />
                </Link>
              )}
            </div>
          </div>
        ) : (
          sidebarContent
        )}
      </aside>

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
