export type LanguageCode = 'auto' | 'en' | 'hi' | 'kn';
export type ResolvedLanguage = 'en' | 'hi' | 'kn';
export type VoiceGender = 'female' | 'male';
export type SpeechStyle = 'natural' | 'friendly' | 'professional' | 'calm' | 'energetic';

export interface VoiceSettings {
  gender: VoiceGender;
  style: SpeechStyle;
  speed: number;
  pitch: number;
}

export type SourceCategory = 'college_doc' | 'official_web' | 'web' | 'social';
export type QuestionCategory =
  | 'general'
  | 'college_specific'
  | 'follow_up'
  | 'comparison'
  | 'current';

export interface SourceCitation {
  id: string;
  title: string;
  url?: string;
  snippet?: string;
  publishedDate?: string;
  category: SourceCategory;
  verified?: boolean;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  language: ResolvedLanguage;
  detectedLanguage?: ResolvedLanguage;
  sources?: SourceCitation[];
  createdAt: string;
  isError?: boolean;
  category?: QuestionCategory;
  institution?: string;
  suggestedFaqs?: string[];
  source?: 'browser' | 'desktop' | 'api';
}

export interface ConversationSummary {
  id: string;
  title: string;
  updatedAt: string;
  language: LanguageCode;
}

export interface Conversation extends ConversationSummary {
  messages: ChatMessage[];
}

export interface UserProfile {
  id: string;
  fullName: string;
  email: string;
  preferredLanguage: LanguageCode;
  createdAt: string;
}

export interface ChatRequestPayload {
  message: string;
  conversationId?: string;
  preferredLanguage: LanguageCode;
  source: 'browser' | 'desktop' | 'api';
  requestId?: string;
}

export interface ChatResponsePayload {
  conversationId: string;
  reply: string;
  language: ResolvedLanguage;
  detectedLanguage: ResolvedLanguage;
  sources: SourceCitation[];
  title?: string;
  category?: QuestionCategory;
  institution?: string;
  suggestedFaqs?: string[];
}

export interface BackendHealth {
  phaseReady: {
    phase7_web_search: boolean;
  };
}
