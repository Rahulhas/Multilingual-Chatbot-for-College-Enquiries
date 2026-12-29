# CampusAI Installation and User Guide

## Installation

1. Install Python 3.10 or newer, Node.js 18 or newer, and MySQL 8.0 for registered profiles and saved chats.
2. Copy `Backend/.env.example` to `Backend/.env`.
3. Configure a valid `DATABASE_URL` and a unique `JWT_SECRET_KEY` (at least 32 characters) in `Backend/.env`.
4. Configure AI provider keys with available quota and `TAVILY_API_KEY` for live web search.
5. Create the MySQL database using `Database/schema.sql`.
6. Install backend dependencies:
   `cd Backend && .\.venv\Scripts\python.exe -m pip install -r requirements.txt`
7. Install frontend dependencies:
   `cd Frontend && npm.cmd install`
8. Start everything with `start_servers.bat`.

## User Guide

- Type an English, Hindi, or Kannada question.
- The assistant automatically distinguishes general, college-specific, follow-up, comparison, and current-information questions.
- FAQ buttons send the displayed question as a new chat request.
- Source links open in the browser.
- Guests receive temporary conversations.
- Registered users can save, load, and delete their conversations.
- Registration and sign-in use email/password accounts stored in MySQL; passwords are stored as bcrypt hashes.
- The browser microphone requires permission and HTTPS or localhost.
- The desktop assistant starts listening for its configured wake word and requires a working microphone.

## Required Configuration

- Groq/OpenAI/Gemini keys enable provider responses.
- Tavily key enables live web search.
- Google/OpenAI key settings enable supported embeddings.
- OpenAI key enables backend TTS; otherwise the browser or Windows speech fallback is used.
