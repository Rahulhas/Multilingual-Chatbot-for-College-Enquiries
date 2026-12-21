# CampusAI Installation and User Guide

## Installation

1. Install Python 3.10 or newer, Node.js 18 or newer, and optional MySQL 8.0.
2. Copy `Backend/.env.example` to `Backend/.env`.
3. Configure API keys and replace the development JWT secret before production use.
4. Create the MySQL database using `Database/schema.sql`, or use guest mode without MySQL.
5. Install backend dependencies:
   `cd Backend && .\.venv\Scripts\python.exe -m pip install -r requirements.txt`
6. Install frontend dependencies:
   `cd Frontend && npm.cmd install`
7. Start everything with `start_servers.bat`.

## User Guide

- Type an English, Hindi, or Kannada question.
- The assistant automatically distinguishes general, college-specific, follow-up, comparison, and current-information questions.
- FAQ buttons send the displayed question as a new chat request.
- Source links open in the browser.
- Guests receive temporary conversations.
- Registered users can save, load, and delete their conversations.
- The browser microphone requires permission and HTTPS or localhost.
- The desktop assistant starts listening for its configured wake word and requires a working microphone.

## Required Configuration

- Groq/OpenAI/Gemini keys enable provider responses.
- Tavily key enables live web search.
- Google/OpenAI key settings enable supported embeddings.
- OpenAI key enables backend TTS; otherwise the browser or Windows speech fallback is used.
