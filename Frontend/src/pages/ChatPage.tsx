import React, { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { Globe, Loader2 } from 'lucide-react';
import { ChatInput } from '../components/ChatInput';
import { DashboardLayout } from '../components/DashboardLayout';
import { MessageBubble } from '../components/MessageBubble';
import { WelcomeScreen } from '../components/WelcomeScreen';
import { useChat } from '../context/ChatContext';
import { useLanguage } from '../context/LanguageContext';
import { useTextToSpeech } from '../hooks/useTextToSpeech';
import { healthApi } from '../services/api';
import { UI_COPY } from '../utils/i18n';

type WebSearchStatus = 'checking' | 'available' | 'unavailable';

export const ChatPage: React.FC = () => {
  const { preferredLanguage, uiLanguage } = useLanguage();
  const {
    messages,
    isSending,
    sendMessage,
    regenerateLastResponse,
  } = useChat();
  const { speakingMessageId, speak } = useTextToSpeech();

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
    <DashboardLayout
      webSearchStatus={webSearchStatus}
      footer={
        <ChatInput
          uiLanguage={uiLanguage}
          preferredLanguage={preferredLanguage}
          isSending={isSending}
          onSend={sendMessage}
          onSelectPrompt={(prompt) => void sendMessage(prompt)}
        />
      }
    >
      {messages.length === 0 ? (
        <WelcomeScreen uiLanguage={uiLanguage} />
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
    </DashboardLayout>
  );
};
