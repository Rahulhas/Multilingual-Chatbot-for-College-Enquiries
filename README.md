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

### 2. Configure Local Authentication
Registration and login use the backend's MySQL user table. Passwords are stored as bcrypt hashes, and the backend issues signed JWT access and refresh tokens. No Firebase project or Google sign-in configuration is required.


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

## Production Deployment Notes
1. Set `APP_ENV=production`, a unique `JWT_SECRET_KEY` of at least 32 characters, and exact frontend origin(s) in `ALLOWED_ORIGINS`.
2. Build the frontend (`cd Frontend && npm.cmd run build`) and serve `Frontend/dist/` behind Nginx/Caddy or a static host, proxying `/api` to `uvicorn app:app --host 0.0.0.0 --port 8000 --workers 2` behind HTTPS (required for browser microphone permissions on non-localhost domains).
3. Back up MySQL (`college_chatbot`) and `Backend/documents/` regularly.
