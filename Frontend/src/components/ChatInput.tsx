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
}

export const ChatInput: React.FC<ChatInputProps> = ({
  uiLanguage,
  preferredLanguage,
  isSending,
  onSend,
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
    <div className="mx-auto w-full max-w-4xl px-3 sm:px-6 pb-4 pt-2">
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
        className="glass-panel rounded-2xl p-2 sm:p-2.5 shadow-glow focus-within:border-indigo-400/50 transition"
      >
        <div className="flex items-end gap-2">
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
            className="max-h-40 min-h-[44px] flex-1 resize-none bg-transparent px-3 py-2.5 text-sm text-slate-100 placeholder:text-slate-500 focus:outline-none disabled:opacity-60"
          />

          <VoiceVisualizer levels={audioLevels} isActive={isListening} />

          <button
            type="button"
            onClick={() => (isListening ? stopListening() : void startListening())}
            disabled={isSending || isTranscribing}
            title={isListening ? 'Stop voice input' : 'Start voice input'}
            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border transition ${
              isListening
                ? 'border-rose-400/50 bg-rose-500/20 text-rose-300 animate-pulse'
                : 'border-white/10 bg-white/5 text-slate-300 hover:bg-white/10 hover:text-white'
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

          <button
            type="submit"
            disabled={!text.trim() || isSending}
            title="Send message"
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl cosmic-gradient text-white shadow-glow transition hover:brightness-110 disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {isSending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
          </button>
        </div>

        <div className="mt-1.5 flex items-center justify-between px-2 text-[11px] text-slate-500">
          <span>Enter to send • Shift+Enter for new line</span>
          <button
            type="button"
            onClick={() => setAutoSendVoice((prev) => !prev)}
            className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 border transition ${
              autoSendVoice
                ? 'border-cyan-400/40 bg-cyan-500/15 text-cyan-300'
                : 'border-white/10 bg-white/5 text-slate-400 hover:text-slate-200'
            }`}
          >
            <Sparkles className="h-2.5 w-2.5" />
            Hands-free voice: {autoSendVoice ? 'Auto-send ON' : 'Review first'}
          </button>
        </div>
      </form>
    </div>
  );
};
