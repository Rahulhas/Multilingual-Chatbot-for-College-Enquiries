# CampusAI Desktop Voice Assistant

The desktop assistant uses local openWakeWord detection, local microphone recording, the existing CampusAI FastAPI backend, and Windows text-to-speech. Microphone audio is inspected locally and is not uploaded before wake-word activation.

## Setup

```powershell
cd Desktop-Assistant
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python.exe main.py
```

Keep the FastAPI backend running at `http://127.0.0.1:8000`.

## Features

- Tkinter desktop interface with Start/Stop, status, language, conversation log, Settings, History, Sign In, and Chrome controls.
- Local 16 kHz wake-word processing with configurable threshold, microphone selection, 2-second activation cooldown, and timeout/silence recording.
- Speech-to-text through the existing `/api/voice/transcribe` endpoint.
- Multilingual chat through the existing `/api/chat` endpoint and backend RAG/Tavily workflow.
- Existing JWT authentication. Signed-in users are validated through `/api/auth/me`; guest conversations are not saved to MySQL.
- Saved conversation access through `/api/conversations`.
- Desktop source metadata is persisted for registered desktop messages.
- Chrome search can be opened manually for the latest query. It does not bypass accounts, CAPTCHAs, paywalls, or security restrictions.
- Complete desktop states, mute controls, input/speech volume, speech speed, language selection, settings persistence, and saved-history viewing.

## Code Architecture

Phase 2 separates the desktop implementation into:

- `app/` for application startup, assistant control, conversation state, and state management.
- `wake_word/` for detector configuration, training wrappers, and evaluation status.
- `audio/` for microphone discovery, recording, WAV conversion, STT, and TTS.
- `backend/` for JWT authentication, chat, history, and shared API client services.
- `ui/` for Tkinter window entry points and UI support modules.
- `config/` for persisted settings.
- `online_research/` for authorized Chrome search launching.

The existing `main.py` remains the supported entry point and preserves compatibility with project startup scripts.

## Microphone

Select an input in **Settings**. Windows microphone permissions must allow the Desktop Assistant/Python process to access the microphone. If no input is available or the device is busy, the assistant returns an explicit setup error.

## Hey Arc Model Status

No custom Hey Arc ONNX model is included or claimed in this repository. The app intentionally uses `models/hey_arc.onnx` and stops with a setup error if that file does not exist. It does not rename `hey_jarvis` or any other existing model.

## Training Pipeline

Install training dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Prepare positive Piper samples:

```powershell
.\.venv\Scripts\python.exe scripts\prepare_dataset.py --piper piper --piper-model C:\models\your-voice.onnx --count 20000
```

Populate the negative train/validation/test directories with authorized speech, music, room noise, normal conversation, and similar-sounding phrase audio. Training, validation, and test speakers/files must not overlap.

Run openWakeWord training:

```powershell
.\.venv\Scripts\python.exe scripts\train_hey_arc.py --config config\hey_arc_training.json
```

When a real ONNX model is produced, evaluate it on an independent test set:

```powershell
.\.venv\Scripts\python.exe scripts\evaluate_model.py --model models\hey_arc.onnx --threshold 0.5
```

The evaluator writes metrics to `data/evaluation/metrics.json`. It reports real metrics only; false activations per hour and speaker/noise breakdown remain pending until representative recording sessions are available.

## Configuration

Copy `.env.example` to `.env` or use `.env` under `Backend/`. Desktop settings persist to `data/settings.json`. Supported values include:

- `ASSISTANT_BACKEND_URL`
- `ASSISTANT_AUTO_LISTEN`
- `WAKE_WORD_NAME`
- `WAKE_WORD_MODEL_PATH`
- `WAKE_WORD_THRESHOLD`
- `ASSISTANT_PREFERRED_LANGUAGE`
- `ASSISTANT_INPUT_VOLUME`
- `ASSISTANT_SPEECH_VOLUME`
- `ASSISTANT_SPEECH_SPEED`

Never put passwords, JWT tokens, or API keys in `settings.json` or source control.

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Physical wake-word, microphone, Windows speech synthesis, and live Chrome behavior require manual validation on the target PC.
