import React, { useEffect, useRef, useState } from 'react';
import { AlertCircle, Loader2, Mic, MicOff, Send, Sparkles, X } from 'lucide-react';
import { useVoiceInput } from '../hooks/useVoiceInput';
import { LanguageCode, ResolvedLanguage } from '../types';
import { UI_COPY } from '../utils/i18n';
import { VoiceVisualizer } from './VoiceVisualizer';

interface ChatInputProps {
  uiLanguage: ResolvedLanguage;
  preferredLanguage: LanguageCode;
  isSending: boolean;
  onSend: (message: string) => Promise<void>;
  onSelectPrompt: (prompt: string) => void;
}

export const ChatInput: React.FC<ChatInputProps> = ({
  uiLanguage,
  preferredLanguage,
  isSending,
  onSend,
  onSelectPrompt,
}) => {
  const [text, setText] = useState('');
  const [autoSendVoice, setAutoSendVoice] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const copy = UI_COPY[uiLanguage];

  const {
    isListening,
    isTranscribing,
    audioLevels,
    error: voiceError,
    clearError,
    startListening,
    stopListening,
  } = useVoiceInput({
    language: preferredLanguage,
    onTranscript: (transcript) => {
      if (autoSendVoice && transcript.trim() && !isSending) {
        const combined = text.trim() ? `${text.trim()} ${transcript.trim()}` : transcript.trim();
        setText('');
        void onSend(combined);
      } else {
        setText((prev) => (prev ? `${prev} ${transcript}` : transcript));
      }
    },
  });

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [text]);

  const handleSubmit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!text.trim() || isSending) return;
    const messageToSend = text;
    setText('');
    await onSend(messageToSend);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      void handleSubmit();
    }
  };

  return (
    <div className="relative z-10 mx-auto w-full max-w-4xl px-3 pb-4 pt-2 sm:px-6 sm:pb-5">
      {voiceError && (
        <div className="mb-2 flex items-center justify-between gap-2 rounded-xl border border-rose-500/35 bg-rose-950/40 px-3 py-2 text-xs text-rose-200">
          <span className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
            {voiceError}
          </span>
          <button type="button" onClick={clearError} className="text-rose-300 hover:text-white">
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      <form
        onSubmit={(e) => void handleSubmit(e)}
        className="glass-panel rounded-[24px] p-3 shadow-[0_12px_60px_rgba(0,0,0,0.28)] transition focus-within:border-white/25 sm:p-4"
      >
        <div className="flex items-start gap-2">
          <textarea
            ref={textareaRef}
            rows={1}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={
              isListening
                ? 'Listening... click mic to stop and transcribe'
                : isTranscribing
                  ? 'Transcribing speech...'
                  : copy.inputPlaceholder
            }
            disabled={isSending}
            className="max-h-40 min-h-[76px] flex-1 resize-none bg-transparent px-1 py-1 text-sm leading-relaxed text-slate-100 placeholder:text-slate-500 focus:outline-none disabled:opacity-60"
          />

          <VoiceVisualizer levels={audioLevels} isActive={isListening} />

          <button
            type="button"
            onClick={() => (isListening ? stopListening() : void startListening())}
            disabled={isSending || isTranscribing}
            title={
              isListening
                ? 'Stop voice input'
                : 'Voice input supports English, Hindi, and Kannada, including English-Hindi/Kannada mixing'
            }
            className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border transition ${
              isListening
                ? 'border-rose-400/50 bg-rose-500/20 text-rose-300 animate-pulse'
                : 'border-white/[0.08] bg-white/[0.04] text-slate-400 hover:bg-white/10 hover:text-white'
            } disabled:opacity-50`}
          >
            {isTranscribing ? (
              <Loader2 className="h-4 w-4 animate-spin text-cyan-300" />
            ) : isListening ? (
              <MicOff className="h-4 w-4" />
            ) : (
              <Mic className="h-4 w-4" />
            )}
          </button>

        </div>

        <div className="mt-2 flex items-center justify-between gap-3 border-t border-white/[0.06] pt-3">
          <div className="flex min-w-0 flex-1 items-center gap-1.5 overflow-x-auto">
            {copy.starterPrompts.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectPrompt(item.prompt)}
                disabled={isSending}
                className="shrink-0 rounded-full border border-white/[0.06] bg-white/[0.025] px-2.5 py-1 text-[10px] text-slate-400 transition hover:border-violet-300/20 hover:bg-violet-300/[0.07] hover:text-violet-100 disabled:opacity-50"
              >
                {item.category}
              </button>
            ))}
          </div>

          <div className="flex shrink-0 items-center gap-1.5">
            <button
              type="button"
              onClick={() => setAutoSendVoice((prev) => !prev)}
              title={autoSendVoice ? 'Voice transcripts send automatically' : 'Review voice transcript before sending'}
              aria-label={autoSendVoice ? 'Disable automatic voice sending' : 'Enable automatic voice sending'}
              aria-pressed={autoSendVoice}
              className={`inline-flex h-8 w-8 items-center justify-center rounded-full border transition ${
                autoSendVoice
                  ? 'border-violet-300/30 bg-violet-300/10 text-violet-200'
                  : 'border-white/[0.08] bg-white/[0.04] text-slate-500 hover:text-slate-200'
              }`}
            >
              <Sparkles className="h-3.5 w-3.5" />
            </button>
            <button
              type="submit"
              disabled={!text.trim() || isSending}
              title="Send message"
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-violet-300 text-[#17111f] shadow-[0_0_22px_rgba(196,181,253,0.2)] transition hover:bg-violet-200 disabled:cursor-not-allowed disabled:opacity-35"
            >
              {isSending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-3.5 w-3.5" />}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
};
