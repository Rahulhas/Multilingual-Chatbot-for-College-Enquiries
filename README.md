# CampusAI — Multilingual Chatbot for College Enquiries

A 24/7 AI-powered college enquiry assistant supporting **English**, **Hindi (हिन्दी)**, and **Kannada (ಕನ್ನಡ)** via text and voice, combining **ChromaDB RAG** over college PDF/DOCX documents with **automatic live internet search (Tavily)** on every question.

> **Important Scope Rule:** Strictly no admin dashboard, no admin accounts, and no admin roles. Guests can chat immediately without registration, while registered users can save, view, and delete their own conversations.

---

## Key Features
- **Multilingual Text & Voice**: Supports English, Hindi, Kannada, plus mixed-language queries (Hinglish & Kanglish). Manual language selection stays locked until changed.
- **Hybrid Knowledge on Every Question**: Runs **both** ChromaDB semantic retrieval (PDF & DOCX guides) and **automatic Tavily web search** in parallel for every message, returning clickable source links, verified tags, and publication dates.
- **Provider-Independent AI Layer**: Switch seamlessly between **Groq**, **OpenAI**, and **Google Gemini** via `Backend/.env`, with automatic failover across configured keys.
- **Browser & Desktop Voice**:
  - Browser voice input (Groq/OpenAI Whisper STT + Web Speech fallback) with live audio visualizer and hands-free Auto-Send toggle.
  - Spoken replies via OpenAI TTS or Browser Web Speech fallback.
  - Standalone Python **Desktop Voice Assistant** with local **openWakeWord** (`hey_jarvis` by default, configurable) that never records or transmits audio before wake-word activation.
- **One-Click Windows Startup Scripts**: `start_servers.bat`, `stop_servers.bat`, `restart_servers.bat`, and `start_desktop_assistant.bat` with exact PID tracking.

---

## Folder Structure
```text
d:\Projects\Chatbot\
├── Backend/                 # FastAPI REST API, AI providers, Tavily search, ChromaDB RAG, Voice
│   ├── app.py               # FastAPI app & routes
│   ├── chatbot.py           # Hybrid RAG + search + AI orchestrator
│   ├── ai_service.py        # Groq, OpenAI, Gemini adapters + failover
│   ├── web_search.py        # Tavily search + official domain ranking
│   ├── rag.py               # ChromaDB embeddings & retrieval + CLI ingestion
│   ├── document_processor.py# PDF & DOCX text extraction & chunking
│   ├── language.py          # EN/HI/KN + Hinglish/Kanglish detection & query translation
│   ├── voice.py             # Whisper STT & OpenAI TTS
│   ├── database.py          # MySQL 8.0 SQLAlchemy models
│   ├── auth.py              # bcrypt hashing & JWT authentication
│   ├── config.py            # Pydantic environment settings
│   ├── documents/           # Put college PDF & DOCX files here
│   └── tests/               # Pytest suites across Phases 4–13
├── Frontend/                # React + TypeScript + Vite + Tailwind + Framer Motion UI
├── Desktop-Assistant/       # Standalone Python openWakeWord voice assistant
├── Database/schema.sql      # MySQL 8.0 schema (users, conversations, messages)
├── Documentation/           # Architecture & API documentation
└── start_servers.bat        # Single launcher (Backend + Frontend + Browser + Desktop Assistant + Stop/Restart menu)
```

---

## Prerequisites
- **Python 3.10+** (verified on Python 3.14.4)
- **Node.js 18+** (verified on Node v25.9.0)
- **MySQL Server 8.0** (for registered users & saved chat history; guest mode works even without MySQL)

---

## Installation & Configuration

### 1. Database Setup (MySQL 8.0)
Run [Database/schema.sql](Database/schema.sql) in MySQL Workbench or CLI:
```sql
SOURCE D:/Projects/Chatbot/Database/schema.sql;
```
*(Tables are also auto-created on backend startup once `DATABASE_URL` in `Backend/.env` has valid MySQL credentials.)*

### 2. Configure `Backend/.env`
Copy or edit `Backend/.env` (never commit `.env` or hardcode API keys):
```env
DATABASE_URL=mysql+pymysql://root:YOUR_MYSQL_PASSWORD@localhost:3306/college_chatbot
JWT_SECRET_KEY=replace-with-a-long-random-secret

AI_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
GEMINI_API_KEY=your_gemini_api_key
OPENAI_API_KEY=your_openai_api_key

EMBEDDING_PROVIDER=gemini
TAVILY_API_KEY=your_tavily_api_key

# Optional: Fill in to prioritize a specific college's domain & official social handles
COLLEGE_NAME=
COLLEGE_OFFICIAL_DOMAIN=
COLLEGE_SOCIAL_HANDLES=
```
Live web fallback requires a valid `TAVILY_API_KEY`. Without it, the assistant uses relevant indexed documents only and states when online verification is unavailable rather than guessing.

### 3. Install Dependencies (if setting up on a fresh machine)
```powershell
# Backend
cd Backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Frontend (use npm.cmd if PowerShell blocks npm.ps1)
cd ..\Frontend
npm.cmd install

# Desktop Assistant
cd ..\Desktop-Assistant
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Add College Documents (Optional)
Drop any `.pdf` or `.docx` files into `Backend/documents/`. They are automatically indexed into ChromaDB on startup, or you can re-index manually:
```powershell
cd Backend
.\.venv\Scripts\python.exe rag.py --ingest --force
```

---

## Running the Application
- **Start / Stop / Restart Everything**: Double-click [start_servers.bat](start_servers.bat).
  - Automatically starts the FastAPI Backend (`http://127.0.0.1:8000`), React Frontend (`http://127.0.0.1:5173`), opens your browser, and launches the Desktop Voice Assistant.
  - Gives an interactive `[S] Stop`, `[R] Restart`, `[O] Open Browser`, `[X] Keep running & close` menu right inside the same window.

---

## Running Tests
```powershell
# Backend tests (Phases 4–13)
cd Backend
.\.venv\Scripts\python.exe -m pytest -v

# Desktop Assistant tests
cd ..\Desktop-Assistant
.\.venv\Scripts\python.exe -m pytest -v

# Frontend TypeScript & Vite production build
cd ..\Frontend
npm.cmd run build
```

---

## Core API Endpoints
| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/health` | Public | Health & readiness status |
| `POST` | `/api/chat` | Guest & User | Hybrid RAG + Tavily Search + Multilingual AI reply |
| `POST` | `/api/auth/register` | Public | Create registered user account |
| `POST` | `/api/auth/login` | Public | Authenticate & receive JWT token |
| `GET` / `PATCH` | `/api/auth/me`, `/api/auth/profile` | Registered User | View or update profile & default language |
| `GET` / `DELETE` | `/api/conversations`, `/api/conversations/{id}` | Registered User | List, load, or delete own saved chats |
| `POST` | `/api/voice/transcribe` | Public | Whisper speech-to-text |
| `POST` | `/api/voice/tts` | Public | Text-to-speech MP3 audio |

---

## Production Deployment Notes
1. Set `APP_ENV=production`, a strong `JWT_SECRET_KEY`, and exact frontend origin(s) in `ALLOWED_ORIGINS`.
2. Build the frontend (`cd Frontend && npm.cmd run build`) and serve `Frontend/dist/` behind Nginx/Caddy or a static host, proxying `/api` to `uvicorn app:app --host 0.0.0.0 --port 8000 --workers 2` behind HTTPS (required for browser microphone permissions on non-localhost domains).
3. Back up MySQL (`college_chatbot`) and `Backend/documents/` regularly.

## Phase Documentation

- [Phase 1 assessment](Documentation/PHASE1_IMPLEMENTATION_ASSESSMENT.md)
- [Phase 2 architecture](Documentation/PHASE2_DESKTOP_ARCHITECTURE.md)
- [Phase 3 Hey Arc training](Documentation/PHASE3_HEY_ARC_TRAINING.md)
- [Phase 4 wake-word audio](Documentation/PHASE4_WAKE_WORD_AUDIO.md)
- [Phase 5 desktop experience](Documentation/PHASE5_DESKTOP_EXPERIENCE.md)
- [Phase 6 browser voice](Documentation/PHASE6_BROWSER_VOICE_INTEGRATION.md)
- [Phase 7 Backend integration](Documentation/PHASE7_BACKEND_INTELLIGENCE_INTEGRATION.md)
- [Phase 8 research and history](Documentation/PHASE8_ONLINE_RESEARCH_HISTORY.md)
- [Phase 9 settings](Documentation/PHASE9_SETTINGS_CONFIGURATION_UX.md)
- [Phase 10 testing](Documentation/PHASE10_TESTING_QA.md)
- [Phase 11 final deliverables](Documentation/PHASE11_FINAL_DELIVERABLES.md)
- [Phase 12 production security and deployment](Documentation/PHASE12_PRODUCTION_SECURITY_DEPLOYMENT.md)
