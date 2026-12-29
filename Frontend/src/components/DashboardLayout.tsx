import React, { useState } from 'react';
import { ChatHeader } from './ChatHeader';
import { Sidebar } from './Sidebar';
import { useAuth } from '../context/AuthContext';
import { useChat } from '../context/ChatContext';
import { useLanguage } from '../context/LanguageContext';

type WebSearchStatus = 'checking' | 'available' | 'unavailable';

interface DashboardLayoutProps {
  children: React.ReactNode;
  footer?: React.ReactNode;
  webSearchStatus?: WebSearchStatus;
  showWebSearchStatus?: boolean;
}

export const DashboardLayout: React.FC<DashboardLayoutProps> = ({
  children,
  footer,
  webSearchStatus = 'unavailable',
  showWebSearchStatus = true,
}) => {
  const { user, isGuest, logout } = useAuth();
  const { conversations, activeConversationId, selectConversation, deleteConversation, startNewChat } =
    useChat();
  const { preferredLanguage, uiLanguage } = useLanguage();
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);

  return (
    <div className="relative flex h-screen w-full overflow-hidden bg-[#05060a] text-slate-100">
      <Sidebar
        user={user}
        uiLanguage={uiLanguage}
        conversations={conversations}
        activeConversationId={activeConversationId}
        isCollapsed={isSidebarCollapsed}
        isOpenMobile={isMobileSidebarOpen}
        onToggleCollapsed={() => setIsSidebarCollapsed((collapsed) => !collapsed)}
        onCloseMobile={() => setIsMobileSidebarOpen(false)}
        onNewChat={startNewChat}
        onSelectConversation={(id) => void selectConversation(id)}
        onDeleteConversation={(id) => void deleteConversation(id)}
        onLogout={logout}
      />

      <main className="relative z-10 flex min-w-0 flex-1 p-2 sm:p-3">
        <div className="chat-workspace relative flex min-h-0 w-full flex-col overflow-hidden rounded-[24px] border border-white/[0.09] bg-[#08090f]/80 shadow-2xl">
          <ChatHeader
            preferredLanguage={preferredLanguage}
            isGuest={isGuest}
            webSearchStatus={webSearchStatus}
            showWebSearchStatus={showWebSearchStatus}
            onOpenMobileMenu={() => setIsMobileSidebarOpen(true)}
            onToggleSidebar={() => setIsSidebarCollapsed((collapsed) => !collapsed)}
            isSidebarCollapsed={isSidebarCollapsed}
          />

          <div className="relative flex min-h-0 flex-1 flex-col overflow-y-auto">{children}</div>
          {footer}
        </div>
      </main>
    </div>
  );
};
