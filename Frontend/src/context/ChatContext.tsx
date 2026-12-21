import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { chatApi } from '../services/api';
import { ChatMessage, ConversationSummary } from '../types';
import { detectQuickScriptLanguage } from '../utils/i18n';
import { useAuth } from './AuthContext';
import { useLanguage } from './LanguageContext';

interface ChatContextValue {
  conversations: ConversationSummary[];
  activeConversationId: string | null;
  messages: ChatMessage[];
  isSending: boolean;
  isLoadingHistory: boolean;
  sendMessage: (content: string) => Promise<void>;
  regenerateLastResponse: () => Promise<void>;
  selectConversation: (conversationId: string) => Promise<void>;
  deleteConversation: (conversationId: string) => Promise<void>;
  startNewChat: () => void;
}

const ChatContext = createContext<ChatContextValue | undefined>(undefined);

export const ChatProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const { preferredLanguage } = useLanguage();

  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isSending, setIsSending] = useState(false);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const previousUserIdRef = useRef<string | null | undefined>(undefined);

  const refreshHistory = useCallback(async () => {
    if (!user) {
      setConversations([]);
      return;
    }
    setIsLoadingHistory(true);
    try {
      const list = await chatApi.listConversations();
      setConversations(list);
    } catch {
      // Preserve the chat UI and surface later send errors explicitly.
      setConversations([]);
    } finally {
      setIsLoadingHistory(false);
    }
  }, [user]);

  useEffect(() => {
    const currentUserId = user?.id ?? null;
    if (
      previousUserIdRef.current !== undefined &&
      previousUserIdRef.current !== currentUserId
    ) {
      setActiveConversationId(null);
      setMessages([]);
    }
    previousUserIdRef.current = currentUserId;
    void refreshHistory();
  }, [refreshHistory, user?.id]);

  const startNewChat = () => {
    setActiveConversationId(null);
    setMessages([]);
  };

  const selectConversation = async (conversationId: string) => {
    setIsLoadingHistory(true);
    try {
      const conv = await chatApi.getConversation(conversationId);
      setActiveConversationId(conv.id);
      setMessages(conv.messages);
    } finally {
      setIsLoadingHistory(false);
    }
  };

  const deleteConversation = async (conversationId: string) => {
    await chatApi.deleteConversation(conversationId);
    setConversations((prev) => prev.filter((c) => c.id !== conversationId));
    if (activeConversationId === conversationId) {
      startNewChat();
    }
  };

  const sendMessage = async (rawContent: string) => {
    const content = rawContent.trim();
    if (!content || isSending) return;

    const resolvedLang =
      preferredLanguage === 'auto' ? detectQuickScriptLanguage(content) : preferredLanguage;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content,
      language: resolvedLang,
      createdAt: new Date().toISOString(),
      source: 'browser',
    };

    setMessages((prev) => [...prev, userMsg]);
    setIsSending(true);

    try {
      const res = await chatApi.sendMessage({
        message: content,
        conversationId: activeConversationId ?? undefined,
        preferredLanguage,
        source: 'browser',
        requestId:
          typeof crypto !== 'undefined' && 'randomUUID' in crypto
            ? crypto.randomUUID()
            : `${Date.now()}-${Math.random().toString(36).slice(2)}`,
      });

      const assistantMsg: ChatMessage = {
        id: `assistant-${Date.now()}`,
        role: 'assistant',
        content: res.reply,
        language: res.language,
        detectedLanguage: res.detectedLanguage,
        sources: res.sources,
        createdAt: new Date().toISOString(),
        category: res.category,
        institution: res.institution,
        suggestedFaqs: res.suggestedFaqs,
        source: 'browser',
      };

      setActiveConversationId(res.conversationId);
      setMessages((prev) => [...prev, assistantMsg]);

      if (user) {
        void refreshHistory();
      }
    } catch (err) {
      const errorText = err instanceof Error ? err.message : 'Unable to reach assistant service.';
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          content: `Sorry, something went wrong while processing your request: ${errorText}`,
          language: resolvedLang,
          createdAt: new Date().toISOString(),
          isError: true,
        },
      ]);
    } finally {
      setIsSending(false);
    }
  };

  const regenerateLastResponse = async () => {
    if (isSending || messages.length === 0) return;

    const lastUserIndex = [...messages].reverse().findIndex((m) => m.role === 'user');
    if (lastUserIndex === -1) return;

    const actualIndex = messages.length - 1 - lastUserIndex;
    const lastUserMessage = messages[actualIndex];

    // Remove assistant messages after the last user message and re-submit cleanly
    setMessages((prev) => prev.slice(0, actualIndex));
    await sendMessage(lastUserMessage.content);
  };

  return (
    <ChatContext.Provider
      value={{
        conversations,
        activeConversationId,
        messages,
        isSending,
        isLoadingHistory,
        sendMessage,
        regenerateLastResponse,
        selectConversation,
        deleteConversation,
        startNewChat,
      }}
    >
      {children}
    </ChatContext.Provider>
  );
};

export function useChat(): ChatContextValue {
  const ctx = useContext(ChatContext);
  if (!ctx) {
    throw new Error('useChat must be used inside ChatProvider');
  }
  return ctx;
}
