import { useCallback, useEffect, useRef, useState } from 'react';
import { voiceApi } from '../services/api';
import { ResolvedLanguage } from '../types';
import { LANGUAGE_OPTIONS } from '../utils/i18n';

export function useTextToSpeech() {
  const [speakingMessageId, setSpeakingMessageId] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const stop = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setSpeakingMessageId(null);
  }, []);

  useEffect(() => stop, [stop]);

  const speak = useCallback(
    async (messageId: string, text: string, language: ResolvedLanguage) => {
      if (speakingMessageId === messageId) {
        stop();
        return;
      }

      stop();
      setSpeakingMessageId(messageId);

      // Strip Markdown symbols so speech sounds natural
      const plainText = text
        .replace(/```[\s\S]*?```/g, ' code snippet ')
        .replace(/[#*_`>~-]/g, ' ')
        .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
        .replace(/\s+/g, ' ')
        .trim();

      if (!plainText) {
        setSpeakingMessageId(null);
        return;
      }

      try {
        const audioBlob = await voiceApi.synthesizeSpeech(plainText, language);
        const url = URL.createObjectURL(audioBlob);
        const audio = new Audio(url);
        audioRef.current = audio;
        audio.onended = () => {
          URL.revokeObjectURL(url);
          setSpeakingMessageId(null);
        };
        audio.onerror = () => {
          URL.revokeObjectURL(url);
          setSpeakingMessageId(null);
        };
        await audio.play();
      } catch {
        // Fallback to Browser Web Speech API
        if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
          const utterance = new SpeechSynthesisUtterance(plainText);
          utterance.lang =
            LANGUAGE_OPTIONS.find((opt) => opt.code === language)?.speechLocale ?? 'en-IN';
          utterance.onend = () => setSpeakingMessageId(null);
          utterance.onerror = () => setSpeakingMessageId(null);
          window.speechSynthesis.speak(utterance);
        } else {
          setSpeakingMessageId(null);
        }
      }
    },
    [speakingMessageId, stop]
  );

  return {
    speakingMessageId,
    speak,
    stop,
  };
}
