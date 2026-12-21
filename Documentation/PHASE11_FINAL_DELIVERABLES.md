# Phase 11 - Final Setup, Status, and Troubleshooting

## Setup

### Backend

```powershell
cd Backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Configure `GROQ_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `TAVILY_API_KEY`, `DATABASE_URL`, and `JWT_SECRET_KEY` in `Backend/.env`.

### Frontend

```powershell
cd Frontend
npm.cmd install
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

Browser microphone access requires localhost or HTTPS.

### Desktop

```powershell
cd Desktop-Assistant
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python.exe main.py
```

Run the Backend first. Sign in from the desktop window to save conversations.

### Windows Launcher

Double-click `start_servers.bat` to start/stop/restart Backend, Frontend, and Desktop Assistant through `.campusai/start_servers.js`.

## Microphone

1. Confirm the microphone is enabled in Windows Sound settings.
2. Allow microphone access for desktop applications.
3. Select the input under Desktop **Settings**.
4. Use **Mute** or **Stop Listening** to stop audio capture.

## Hey Arc Training

```powershell
cd Desktop-Assistant
.\.venv\Scripts\python.exe scripts\prepare_dataset.py --piper piper --piper-model C:\Models\voice.onnx --count 20000
.\.venv\Scripts\python.exe scripts\train_hey_arc.py --training-config config\openwakeword_hey_arc.yml
.\.venv\Scripts\python.exe scripts\evaluate_model.py --model models\hey_arc.onnx --threshold 0.5
```

No ONNX model has been trained and included in this workspace. The pipelines fail or remain pending unless real datasets and resources are supplied.

## Google Chrome

The desktop Chrome button opens an ordinary Google search for the latest recognized question. It does not bypass accounts, CAPTCHAs, paywalls, or security restrictions.

## Authentication and History

- Signed-in browser users use browser JWT storage.
- Signed-in desktop users use desktop login and `/api/auth/me`.
- Desktop and browser conversations use `/api/conversations`.
- Guests may chat but are not assigned a database conversation.
- Raw microphone recordings are not stored.

## Testing

```powershell
cd Desktop-Assistant
.\.venv\Scripts\python.exe -m pytest -v

cd ..\Backend
.\.venv\Scripts\python.exe -m pytest -v

cd ..\Frontend
npm.cmd run build
```

## Troubleshooting

| Problem | Resolution |
|---|---|
| Desktop setup error: custom model missing | Supply a real trained ONNX file at `Desktop-Assistant/models/hey_arc.onnx` or set `WAKE_WORD_MODEL_PATH`. |
| No microphone found | Connect or enable an input and choose it in Settings. |
| Microphone permission denied | Allow microphone access in Windows and restart the desktop app. |
| Backend unreachable | Confirm FastAPI is running on port 8000 and `ASSISTANT_BACKEND_URL` is correct. |
| STT unavailable | Configure `GROQ_API_KEY` or `OPENAI_API_KEY`. |
| TTS unavailable | Configure OpenAI TTS or use Windows/browser fallback. |
| Live search unavailable | Configure `TAVILY_API_KEY`; otherwise the app states that online verification is unavailable. |
| MySQL unavailable | Guest chat still works; signed-in chat requires MySQL. |
| Desktop history unavailable | Sign in from the Desktop Assistant window; guest history is not saved. |
| Browser microphone blocked | Use localhost or HTTPS and allow site microphone permission. |

## Final Implementation Status

| Feature | Status |
|---|---|
| Existing Backend integration | Completed |
| Browser Voice Assistant | Completed and preserved |
| Desktop Voice Assistant | Completed in code |
| Hey Arc model training | Pipeline completed; genuine trained ONNX model pending |
| Wake-word detection | Completed with local openWakeWord integration |
| Speech-to-text | Completed through existing Backend |
| Text-to-speech | Completed with Windows SAPI and existing provider fallback |
| Multilingual support | Completed through existing Backend |
| Automatic online research | Completed through existing RAG/Tavily workflow |
| Google Chrome integration | Safe manual search launcher completed |
| Other authorized sources | Existing source citations and official-domain ranking completed |
| User authentication integration | Completed |
| Voice chat-history storage | Completed for signed-in users |
| Conversation continuity | Completed through existing conversation IDs |
| Desktop interface | Completed |
| Testing | Desktop/frontend automated checks passed; hardware/live validation pending |
| Documentation | Completed |
