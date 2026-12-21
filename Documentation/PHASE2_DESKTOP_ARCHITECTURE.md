# Phase 2 - Desktop Voice Assistant Architecture

## Entry Point

`Desktop-Assistant/main.py` starts the Tkinter application and remains the launch target used by existing project scripts.

## Module Responsibilities

### Application and Conversation

- `app/application.py`: loads desktop and backend environment configuration.
- `app/assistant_controller.py`: coordinates UI callbacks, state, results, errors, and conversation state.
- `app/conversation_manager.py`: tracks active conversation IDs and local turn display.
- `app/state_manager.py`: manages initializing, ready, listening, wake-detected, recording, processing, searching, speaking, paused, stopped, and error states.

### Wake Word

- `wake_word/detector.py`: openWakeWord detector wrapper.
- `wake_word/configuration.py`: explicit Hey Arc model-path resolution.
- `wake_word/trainer.py`: training status helpers.
- `wake_word/evaluator.py`: independent evaluation status and metrics guidance.
- Existing `wake_word.py` remains a compatibility implementation used by the listener and tests.

### Audio

- `audio/microphone.py`: device discovery, permission checks, and input stream verification.
- `audio/recorder.py`: post-wake-word recording and silence/maximum-duration control.
- `audio/audio_utils.py`: PCM-to-WAV conversion.
- `audio/speech_recognition.py`: STT/chat service wrapper.
- `audio/speech_output.py`: Windows SAPI output.
- Existing `voice_listener.py` remains the microphone loop and controller compatibility layer.

### Backend

- `backend/api_client.py`: shared authenticated HTTP client support.
- `backend/authentication_service.py`: existing `/api/auth/login` and `/api/auth/me` JWT flow.
- `backend/chat_service.py`: existing `/api/chat` integration.
- `backend/history_service.py`: existing `/api/conversations` integration.

### UI and Research

- `ui/main_window.py` and `ui/assistant_window.py`: Tkinter app entry compatibility.
- `ui/settings_window.py` and `ui/chat_history.py`: UI integration modules; live windows remain implemented in `main.py`.
- `online_research/browser_controller.py`: authorized Chrome search-link launching.

## Privacy and Separation

- Microphone frames are processed in memory for wake-word detection.
- Question recording starts only after wake-word activation.
- Raw recording is sent to the existing Backend only for transcription.
- Raw recordings are not stored locally by default.
- Registered transcripts are stored only through the existing authenticated Backend API.
- Guest usage is not associated with a database user.

## Compatibility

The modularization preserves `main.py`, `voice_listener.py`, `wake_word.py`, existing startup scripts, Backend APIs, and Frontend behavior. No separate chatbot or database is introduced.
