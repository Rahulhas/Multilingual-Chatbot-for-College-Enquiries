import {
  BackendHealth,
  ChatRequestPayload,
  ChatResponsePayload,
  Conversation,
  ConversationSummary,
  LanguageCode,
  ResolvedLanguage,
  UserProfile,
  VoiceSettings,
} from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';
const TOKEN_STORAGE_KEY = 'campusai_token';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let errorMessage = `Request failed (${response.status})`;
    try {
      const data = (await response.json()) as { detail?: string; message?: string };
      errorMessage = data.detail || data.message || errorMessage;
    } catch {
      // Ignore non-JSON error responses
    }
    throw new Error(errorMessage);
  }

  return (await response.json()) as T;
}

export const chatApi = {
  async sendMessage(payload: ChatRequestPayload): Promise<ChatResponsePayload> {
    return apiFetch<ChatResponsePayload>('/chat', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async listConversations(): Promise<ConversationSummary[]> {
    return apiFetch<ConversationSummary[]>('/conversations');
  },

  async getConversation(conversationId: string): Promise<Conversation> {
    return apiFetch<Conversation>(`/conversations/${conversationId}`);
  },

  async deleteConversation(conversationId: string): Promise<void> {
    await apiFetch<{ status: string }>(`/conversations/${conversationId}`, {
      method: 'DELETE',
    });
  },
};

export const healthApi = {
  async get(): Promise<BackendHealth> {
    return apiFetch<BackendHealth>('/health');
  },
};

export interface AuthSession {
  accessToken: string;
  refreshToken?: string;
  user: UserProfile;
}

export const authApi = {
  async register(
    fullName: string,
    email: string,
    password: string,
    preferredLanguage: LanguageCode
  ): Promise<AuthSession> {
    return apiFetch<AuthSession>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ fullName, email, password, preferredLanguage }),
    });
  },

  async login(email: string, password: string): Promise<AuthSession> {
    return apiFetch<AuthSession>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
  },

  async getMe(): Promise<UserProfile> {
    return apiFetch<UserProfile>('/auth/me');
  },

  async updateProfile(updates: {
    fullName?: string;
    preferredLanguage?: LanguageCode;
  }): Promise<UserProfile> {
    return apiFetch<UserProfile>('/auth/profile', {
      method: 'PATCH',
      body: JSON.stringify(updates),
    });
  },
};

export const voiceApi = {
  async transcribe(audioBlob: Blob, language: LanguageCode): Promise<{ text: string; language: ResolvedLanguage }> {
    const formData = new FormData();
    formData.append('audio', audioBlob, 'recording.webm');
    formData.append('language', language);
    return apiFetch<{ text: string; language: ResolvedLanguage }>('/voice/transcribe', {
      method: 'POST',
      body: formData,
    });
  },

  async synthesizeSpeech(
    text: string,
    language: ResolvedLanguage,
    voiceSettings: VoiceSettings
  ): Promise<Blob> {
    const token = getStoredToken();
    const headers = new Headers({ 'Content-Type': 'application/json' });
    if (token) headers.set('Authorization', `Bearer ${token}`);

    const response = await fetch(`${API_BASE}/voice/tts`, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        text,
        language,
        gender: voiceSettings.gender,
        style: voiceSettings.style,
        speed: voiceSettings.speed,
        pitch: voiceSettings.pitch,
      }),
    });

    if (!response.ok) {
      throw new Error('Backend TTS unavailable');
    }
    return response.blob();
  },
};
