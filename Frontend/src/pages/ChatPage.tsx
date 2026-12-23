import React, { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { Globe, Loader2 } from 'lucide-react';
import { ChatHeader } from '../components/ChatHeader';
import { ChatInput } from '../components/ChatInput';
import { MessageBubble } from '../components/MessageBubble';
import { Sidebar } from '../components/Sidebar';
import { WelcomeScreen } from '../components/WelcomeScreen';
import { useAuth } from '../context/AuthContext';
import { useChat } from '../context/ChatContext';
import { useLanguage } from '../context/LanguageContext';
import { useTextToSpeech } from '../hooks/useTextToSpeech';
import { healthApi } from '../services/api';
import { UI_COPY } from '../utils/i18n';

type WebSearchStatus = 'checking' | 'available' | 'unavailable';

export const ChatPage: React.FC = () => {
  const { user, isGuest, logout } = useAuth();
  const { preferredLanguage, uiLanguage, setPreferredLanguage } = useLanguage();
  const {
    conversations,
    activeConversationId,
    messages,
    isSending,
    sendMessage,
    regenerateLastResponse,
    selectConversation,
    deleteConversation,
    startNewChat,
  } = useChat();
  const { speakingMessageId, speak } = useTextToSpeech();

  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [webSearchStatus, setWebSearchStatus] = useState<WebSearchStatus>('checking');
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let isMounted = true;
    void healthApi
      .get()
      .then(({ phaseReady }) => {
        if (isMounted) {
          setWebSearchStatus(phaseReady.phase7_web_search ? 'available' : 'unavailable');
        }
      })
      .catch(() => {
        if (isMounted) {
          setWebSearchStatus('unavailable');
        }
      });

    return () => {
      isMounted = false;
    };
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isSending]);

  const lastAssistantId = [...messages].reverse().find((m) => m.role === 'assistant')?.id;

  return (
    <div className="relative flex h-screen w-full overflow-hidden bg-[#05060a] text-slate-100">
      <Sidebar
        user={user}
        preferredLanguage={preferredLanguage}
        uiLanguage={uiLanguage}
        conversations={conversations}
        activeConversationId={activeConversationId}
        isCollapsed={isSidebarCollapsed}
        isOpenMobile={isMobileSidebarOpen}
        onToggleCollapsed={() => setIsSidebarCollapsed((collapsed) => !collapsed)}
        onCloseMobile={() => setIsMobileSidebarOpen(false)}
        onChangeLanguage={setPreferredLanguage}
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
            onOpenMobileMenu={() => setIsMobileSidebarOpen(true)}
            onToggleSidebar={() => setIsSidebarCollapsed((collapsed) => !collapsed)}
            isSidebarCollapsed={isSidebarCollapsed}
          />

          <div className="relative flex min-h-0 flex-1 flex-col overflow-y-auto">
            {messages.length === 0 ? (
              <WelcomeScreen
                uiLanguage={uiLanguage}
              />
            ) : (
              <div className="mx-auto w-full max-w-4xl flex-1 space-y-5 px-3 py-6 sm:px-6">
                {messages.map((msg) => (
                  <MessageBubble
                    key={msg.id}
                    message={msg}
                    isLatestAssistant={msg.id === lastAssistantId}
                    isSpeaking={speakingMessageId === msg.id}
                    onRegenerate={() => void regenerateLastResponse()}
                    onSpeak={(id, text, lang) => void speak(id, text, lang)}
                    onFaq={(question) => void sendMessage(question)}
                  />
                ))}

                {isSending && (
                  <motion.div
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="glass-card flex max-w-md items-center gap-3 rounded-2xl px-4 py-3 text-xs text-slate-300"
                  >
                    <Loader2 className="h-4 w-4 shrink-0 animate-spin text-violet-300" />
                    <Globe className="h-4 w-4 shrink-0 text-slate-400" />
                    <span>{UI_COPY[uiLanguage].searchingLabel}</span>
                  </motion.div>
                )}

                <div ref={messagesEndRef} />
              </div>
            )}
          </div>

          <ChatInput
            uiLanguage={uiLanguage}
            preferredLanguage={preferredLanguage}
            isSending={isSending}
            onSend={sendMessage}
            onSelectPrompt={(prompt) => void sendMessage(prompt)}
          />
        </div>
      </main>
    </div>
  );
};
