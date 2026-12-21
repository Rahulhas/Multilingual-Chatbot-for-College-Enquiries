# Phase 6 - Browser Voice Assistant Integration

## Existing Implementation Preserved

The browser assistant continues to use the existing React voice hooks and does not implement desktop openWakeWord detection.

- Microphone capture uses `navigator.mediaDevices.getUserMedia`.
- Recording uses browser `MediaRecorder` with supported WebM or Ogg MIME types.
- Speech-to-text prefers the existing `/api/voice/transcribe` Backend Whisper service.
- Browser Web Speech can provide an additional recognition transcript fallback.
- Replies use the existing `/api/voice/tts` OpenAI service.
- Browser Web Speech synthesis remains the fallback.

## Backend Consistency

Both browser and desktop send questions to the same:

- `/api/chat`
- `/api/voice/transcribe`
- `/api/voice/tts`
- `/api/auth/me`
- `/api/conversations`

Browser chat requests explicitly set `source: "browser"`. Desktop chat requests explicitly set `source: "desktop"`. Source metadata is persisted for registered users.

## Conversation Continuity

The browser reuses `conversationId` and the existing Backend guest/database history. Signed-in browser users receive their own database conversations. Switching a signed-in account or signing out clears browser UI conversation state so an old conversation ID cannot be carried into another account or guest mode.

## Multilingual Voice

Browser speech recognition uses the existing language locale mapping for English, Hindi, and Kannada. The existing chat and voice Backend detects/resolves the target language.

## Auto-Send

The browser input supports review-first and hands-free Auto-send modes. Auto-send continues to require an active chat session and does not bypass sending/authentication rules.

## Permissions and Privacy

Microphone access requires browser permission and HTTPS or localhost. Recording stops when the user stops voice input. Audio is uploaded to the existing transcription API only as a question recording, not continuously. Raw recordings are not stored locally or in the database by default.

## Manual Validation

Browser microphone permission, Web Speech recognition differences, supported audio MIME types, playback, and HTTPS behavior require manual browser validation.
