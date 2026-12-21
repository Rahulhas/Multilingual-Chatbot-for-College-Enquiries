import { useCallback, useEffect, useRef, useState } from 'react';
import { voiceApi } from '../services/api';
import { LanguageCode } from '../types';
import { LANGUAGE_OPTIONS } from '../utils/i18n';

interface SpeechRecognitionInstance {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

declare global {
  interface Window {
    SpeechRecognition?: new () => SpeechRecognitionInstance;
    webkitSpeechRecognition?: new () => SpeechRecognitionInstance;
  }
}

interface UseVoiceInputOptions {
  language: LanguageCode;
  onTranscript: (text: string) => void;
}

export function useVoiceInput({ language, onTranscript }: UseVoiceInputOptions) {
  const [isListening, setIsListening] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [audioLevels, setAudioLevels] = useState<number[]>([0.15, 0.25, 0.2, 0.3, 0.15]);
  const [error, setError] = useState<string | null>(null);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const animationFrameRef = useRef<number | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);

  const cleanupAudioNodes = useCallback(() => {
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
      animationFrameRef.current = null;
    }
    if (audioContextRef.current) {
      void audioContextRef.current.close();
      audioContextRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setAudioLevels([0.15, 0.25, 0.2, 0.3, 0.15]);
  }, []);

  useEffect(() => {
    return () => {
      recognitionRef.current?.stop();
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
        mediaRecorderRef.current.stop();
      }
      cleanupAudioNodes();
    };
  }, [cleanupAudioNodes]);

  const startVisualizer = (stream: MediaStream) => {
    try {
      const audioContext = new AudioContext();
      const source = audioContext.createMediaStreamSource(stream);
      const analyser = audioContext.createAnalyser();
      analyser.fftSize = 32;
      source.connect(analyser);
      audioContextRef.current = audioContext;

      const data = new Uint8Array(analyser.frequencyBinCount);
      const tick = () => {
        analyser.getByteFrequencyData(data);
        const bars = [1, 3, 5, 7, 9].map((idx) => {
          const val = (data[idx] ?? 0) / 255;
          return Math.max(0.18, Math.min(1, val * 1.4));
        });
        setAudioLevels(bars);
        animationFrameRef.current = requestAnimationFrame(tick);
      };
      tick();
    } catch {
      // Visualizer is decorative; ignore if AudioContext is unavailable
    }
  };

  const stopListening = useCallback(() => {
    recognitionRef.current?.stop();
    recognitionRef.current = null;

    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    setIsListening(false);
  }, []);

  const startListening = useCallback(async () => {
    setError(null);

    if (!navigator.mediaDevices?.getUserMedia) {
      setError('Microphone capture is not supported in this browser.');
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      startVisualizer(stream);
      setIsListening(true);

      // Prefer MediaRecorder + backend Whisper; fall back to Web Speech API if backend is unreachable
      chunksRef.current = [];
      const supportedMimeType = [
        'audio/webm;codecs=opus',
        'audio/webm',
        'audio/ogg;codecs=opus',
      ].find((mimeType) => MediaRecorder.isTypeSupported(mimeType));
      const recorder = supportedMimeType
        ? new MediaRecorder(stream, { mimeType: supportedMimeType })
        : new MediaRecorder(stream);
      mediaRecorderRef.current = recorder;

      let browserTranscript = '';
      const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (SpeechRec) {
        const recognition = new SpeechRec();
        const locale =
          LANGUAGE_OPTIONS.find((opt) => opt.code === language)?.speechLocale ?? 'en-IN';
        recognition.lang = locale;
        recognition.interimResults = false;
        recognition.continuous = true;
        recognition.onresult = (event) => {
          const latest = event.results[event.results.length - 1];
          if (latest?.[0]?.transcript) {
            browserTranscript = `${browserTranscript} ${latest[0].transcript}`.trim();
          }
        };
        recognition.onerror = () => {
          // Whisper backend will still transcribe recorded audio
        };
        recognition.onend = () => {
          // Keep MediaRecorder running until the user stops; Browser Web Speech
          // ending does not end microphone recording or upload.
        };
        try {
          recognition.start();
          recognitionRef.current = recognition;
        } catch {
          // Ignore browser speech start errors
        }
      }

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        cleanupAudioNodes();
        const blob = new Blob(chunksRef.current, {
          type: recorder.mimeType || 'audio/webm',
        });
        chunksRef.current = [];

        if (blob.size < 250) return;

        setIsTranscribing(true);
        try {
          const result = await voiceApi.transcribe(blob, language);
          if (result.text.trim()) {
            onTranscript(result.text.trim());
          }
        } catch {
          if (browserTranscript) {
            onTranscript(browserTranscript);
          } else {
            setError('Speech transcription service unavailable right now. Please type or retry.');
          }
        } finally {
          setIsTranscribing(false);
        }
      };

      recorder.start(250);
    } catch (err) {
      cleanupAudioNodes();
      setIsListening(false);
      if (err instanceof DOMException && err.name === 'NotAllowedError') {
        setError('Microphone permission denied. Please allow microphone access in your browser.');
      } else {
        setError('Could not access microphone. Check your audio input device.');
      }
    }
  }, [cleanupAudioNodes, language, onTranscript]);

  return {
    isListening,
    isTranscribing,
    audioLevels,
    error,
    clearError: () => setError(null),
    startListening,
    stopListening,
  };
}
