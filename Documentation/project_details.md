# CampusAI — Technical Architecture & Project Details

## 1. System Architecture Overview
CampusAI is structured as four clean, decoupled modules:
1. **Frontend (`Frontend/`)**: React 18 + TypeScript + Vite SPA styled with Tailwind CSS (`Midnight Academic Glass` dark theme) and Framer Motion. Uses Context providers (`AuthContext`, `LanguageContext`, `ChatContext`) and custom voice hooks (`useVoiceInput`, `useTextToSpeech`).
2. **Backend (`Backend/`)**: FastAPI REST service with Pydantic validation and modular service classes.
3. **Storage**:
   - **MySQL 8.0 (`Database/schema.sql`)**: Stores `users`, `conversations`, and `messages` (including serialized `sources_json` citations). No admin tables or roles exist.
   - **ChromaDB (`Backend/chroma_db/`)**: Stores chunked embeddings of college PDF and DOCX files. Separate collections per embedding backend (`college_knowledge_gemini`, `college_knowledge_openai`, `college_knowledge_local_fallback`) prevent vector-dimension mismatches.
4. **Desktop Assistant (`Desktop-Assistant/`)**: Independent Python Tkinter + `openWakeWord` application communicating with FastAPI over HTTP.

---

## 2. Hybrid Question Pipeline (`Backend/chatbot.py`)
For **every** incoming message (`POST /api/chat`), the backend executes:
1. **Language Detection (`language.py`)**: Detects English (`en`), Hindi (`hi` via Devanagari script or Hinglish cues), or Kannada (`kn` via Kannada script or Kanglish cues). Manual language selection stays locked unless the user changes it.
2. **Parallel Retrieval (`asyncio.gather`)**:
   - **ChromaDB RAG (`rag.py`)**: Uses cross-lingual English query expansion for Hindi/Kannada questions and retrieves the top 4 chunks from indexed PDF/DOCX documents.
   - **Automatic Internet Search (`web_search.py`)**: Queries Tavily on *every* question. Results are classified (`official_web`, `web`, `social`) and ranked so official college domains and `.edu`/`.ac.in`/`.gov.in` portals appear above general web results and unverified social media posts.
3. **Grounded Generation (`ai_service.py`)**: Formats retrieved evidence with trust labels (`VERIFIED/OFFICIAL` vs `UNVERIFIED/GENERAL`), publication dates, and `[index]` citations, then calls the active LLM (`groq`, `openai`, or `gemini`) with automatic failover across configured keys.
4. **Persistence**: Saves user & assistant messages to MySQL for signed-in accounts; guest sessions remain temporary.

---

## 3. Security & Privacy Guarantees
- Local authentication stores bcrypt password hashes in MySQL and signs access/refresh JWTs with the backend secret.
- Backend JWT verification is required on `/api/auth/me`, `/api/auth/profile`, and `/api/conversations/*`.
- Strict ownership checks (`Conversation.user_id == current_user.id`) prevent cross-user access.
- Desktop Assistant inspects 80ms PCM frames strictly in RAM for wake-word detection and records/transmits audio **only after** the wake word score meets `WAKE_WORD_THRESHOLD`.
- All API keys live exclusively in `Backend/.env` and are never exposed to the browser.
