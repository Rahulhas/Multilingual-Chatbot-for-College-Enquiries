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
    <div className="relative flex h-screen w-full overflow-hidden bg-midnight-900 text-slate-100">
      {/* Subtle Cosmic Ambient Glows */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="absolute -left-32 -top-32 h-96 w-96 rounded-full bg-indigo-600/15 blur-3xl" />
        <div className="absolute -right-24 top-1/3 h-80 w-80 rounded-full bg-cyan-500/10 blur-3xl" />
      </div>

      <Sidebar
        user={user}
        preferredLanguage={preferredLanguage}
        uiLanguage={uiLanguage}
        conversations={conversations}
        activeConversationId={activeConversationId}
        isOpenMobile={isMobileSidebarOpen}
        onCloseMobile={() => setIsMobileSidebarOpen(false)}
        onChangeLanguage={setPreferredLanguage}
        onNewChat={startNewChat}
        onSelectConversation={(id) => void selectConversation(id)}
        onDeleteConversation={(id) => void deleteConversation(id)}
        onLogout={logout}
      />

      <main className="relative z-10 flex flex-1 flex-col min-w-0">
        <ChatHeader
          preferredLanguage={preferredLanguage}
          isGuest={isGuest}
          webSearchStatus={webSearchStatus}
          onOpenMobileMenu={() => setIsMobileSidebarOpen(true)}
        />

        <div className="flex-1 overflow-y-auto">
          {messages.length === 0 ? (
            <WelcomeScreen
              uiLanguage={uiLanguage}
              onSelectPrompt={(prompt) => void sendMessage(prompt)}
            />
          ) : (
            <div className="mx-auto max-w-4xl space-y-5 px-3 py-6 sm:px-6">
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
                  className="flex items-center gap-3 rounded-2xl glass-card px-4 py-3 text-xs text-cyan-200 max-w-md"
                >
                  <Loader2 className="h-4 w-4 animate-spin text-cyan-400 shrink-0" />
                  <Globe className="h-4 w-4 text-indigo-400 shrink-0" />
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
        />
      </main>
    </div>
  );
};
