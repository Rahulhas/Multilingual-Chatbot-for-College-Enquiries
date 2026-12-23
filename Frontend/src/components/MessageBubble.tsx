import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { motion } from 'framer-motion';
import {
  Bot,
  Check,
  Copy,
  RefreshCw,
  User as UserIcon,
  Volume2,
  VolumeX,
} from 'lucide-react';
import { ChatMessage, ResolvedLanguage } from '../types';
import { SourceCitations } from './SourceCitations';

interface MessageBubbleProps {
  message: ChatMessage;
  isLatestAssistant: boolean;
  isSpeaking: boolean;
  onRegenerate: () => void;
  onSpeak: (messageId: string, text: string, language: ResolvedLanguage) => void;
  onFaq: (question: string) => void;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({
  message,
  isLatestAssistant,
  isSpeaking,
  onRegenerate,
  onSpeak,
  onFaq,
}) => {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === 'user';

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard may be unavailable in restricted contexts
    }
  };

  if (isUser) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.22 }}
        className="flex justify-end"
      >
        <div className="flex max-w-[85%] sm:max-w-[75%] items-start gap-2.5">
          <div className="rounded-2xl rounded-tr-sm border border-white/[0.09] bg-white/[0.06] px-4 py-3 text-sm leading-relaxed text-slate-100 shadow-[0_8px_32px_rgba(0,0,0,0.12)]">
            <p className="whitespace-pre-wrap">{message.content}</p>
          </div>
          <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-white/[0.08] bg-white/[0.04] text-slate-300">
            <UserIcon className="h-4 w-4" />
          </div>
        </div>
      </motion.div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.28 }}
      className="flex items-start gap-3"
    >
      <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-white/[0.08] bg-white/[0.06] text-violet-100">
        <Bot className="h-4 w-4" />
      </div>

      <div
        className={`flex-1 min-w-0 rounded-2xl rounded-tl-sm p-4 sm:p-5 glass-card ${
          message.isError ? 'border-rose-500/40 bg-rose-950/20' : ''
        }`}
      >
        <div className="mb-2 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <span className="font-semibold text-slate-200">CampusAI</span>
            <span className="rounded-md border border-white/[0.08] bg-white/[0.04] px-1.5 py-0.5 text-[10px] uppercase text-slate-400">
              {message.language}
            </span>
            {message.category && (
              <span className="rounded-md border border-violet-300/10 bg-violet-300/[0.06] px-1.5 py-0.5 text-[10px] text-violet-200">
                {message.category.replace('_', ' ')}
              </span>
            )}
          </div>

          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => onSpeak(message.id, message.content, message.language)}
              title={isSpeaking ? 'Stop speaking' : 'Listen to response'}
              className={`rounded-lg p-1.5 text-xs transition ${
                isSpeaking
                  ? 'bg-cyan-500/20 text-cyan-300'
                  : 'text-slate-400 hover:bg-white/10 hover:text-slate-200'
              }`}
            >
              {isSpeaking ? <VolumeX className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
            </button>

            <button
              type="button"
              onClick={() => void handleCopy()}
              title="Copy response"
              className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-slate-200 transition"
            >
              {copied ? (
                <Check className="h-3.5 w-3.5 text-emerald-400" />
              ) : (
                <Copy className="h-3.5 w-3.5" />
              )}
            </button>

            {isLatestAssistant && (
              <button
                type="button"
                onClick={onRegenerate}
                title="Regenerate response"
                className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-slate-200 transition"
              >
                <RefreshCw className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>

        <div className="markdown-body break-words">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
        </div>

        {message.suggestedFaqs && message.suggestedFaqs.length > 0 && (
          <div className="mt-4 border-t border-white/10 pt-3">
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-400">
              You may also want to know
            </p>
            <div className="flex flex-wrap gap-2">
              {message.suggestedFaqs.map((question) => (
                <button
                  key={question}
                  type="button"
                  onClick={() => onFaq(question)}
                  className="rounded-full border border-indigo-400/25 bg-indigo-500/10 px-3 py-1.5 text-left text-xs text-indigo-100 transition hover:border-cyan-400/40 hover:bg-cyan-500/10"
                >
                  {question}
                </button>
              ))}
            </div>
          </div>
        )}

        {message.sources && <SourceCitations sources={message.sources} />}
      </div>
    </motion.div>
  );
};
