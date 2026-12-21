# Phase 10 - Testing and Quality Assurance

## Automated Desktop Verification

Desktop pytest currently verifies:

- Hey Arc model-path resolution and missing-model handling.
- Wake threshold scoring.
- PCM-to-WAV conversion.
- Backend STT/chat request shape and conversation continuity.
- JWT saved-session validation.
- Network-offline versus expired-token behavior.
- Guest history behavior.
- State-manager and conversation-manager behavior.
- Dataset split and incomplete-dataset refusal.
- Activation cooldown and mute behavior.
- Silence/timeout recording behavior.
- Speech volume and speed forwarding.
- Atomic settings persistence and value clamping.
- Desktop retry request-ID reuse.

## Automated Frontend Verification

The frontend has no dedicated Vitest/Playwright test files. Phase 10 validation is currently:

- TypeScript compilation.
- Vite production build.
- Static integration audit of voice hooks, chat context, auth context, and API client.

Browser microphone, Web Speech recognition, TTS playback, and account session behavior require manual browser validation.

## Automated Backend Verification

Existing Backend tests cover:

- FastAPI health/chat routes.
- Language detection.
- RAG retrieval and ingestion.
- Tavily source ranking.
- AI provider failover.
- Authentication and database models.
- Voice STT/TTS endpoints.
- Desktop and browser source persistence.
- Duplicate request-ID behavior.
- Cross-user conversation isolation.
- Guest chat behavior.

The broad Backend suite previously passed 48 tests in the earlier baseline. After subsequent source/idempotency changes, focused pytest selectors hung before producing output in this execution environment and were stopped. This should not be reported as a new passed Backend suite.

## Security and Privacy Verification

Automated or code-level checks confirm:

- Cross-user conversation lookup is owner-restricted.
- JWT bearer authentication is required for saved conversations.
- Guest conversations are not assigned a database user.
- Raw audio storage is disabled.
- Desktop wake-word frames remain local.
- No API keys or passwords are stored in desktop settings.
- A retried chat sends the same request ID.

## Pending Manual Validation

- Physical microphone permission and device switching.
- Real Hey Arc wake-word model detection.
- False activations per hour.
- Wake latency and noise/speaker performance.
- Windows SAPI output.
- Browser microphone permission and HTTPS behavior.
- Browser STT/TTS fallback behavior.
- Live Groq, OpenAI, Gemini, Tavily, and MySQL connectivity.

## Running Tests

```powershell
cd Desktop-Assistant
.\.venv\Scripts\python.exe -m pytest -v

cd ..\Backend
.\.venv\Scripts\python.exe -m pytest -v

cd ..\Frontend
npm.cmd run build
```
