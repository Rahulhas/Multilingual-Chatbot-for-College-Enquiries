# Phase 7 - Existing Backend Intelligence Integration

## Shared Intelligence

Browser and desktop voice assistants use the same `CampusAI` Backend:

- `/api/chat`
- `/api/voice/transcribe`
- `/api/voice/tts`
- `/api/auth/login`
- `/api/auth/me`
- `/api/conversations`

The desktop does not implement a separate AI provider, RAG index, college database, FAQ engine, or conversation model.

## Backend Flow

Every question follows the existing Backend orchestrator:

1. Resolve English, Hindi, Kannada, or mixed-language intent.
2. Classify general, college-specific, follow-up, comparison, or current questions.
3. Retrieve relevant ChromaDB document chunks.
4. Run automatic Tavily search for categories requiring live/public information.
5. Rank official and academic sources ahead of general or social sources.
6. Combine RAG and web evidence.
7. Generate a grounded answer through configured Groq, OpenAI, or Gemini providers.
8. Fail over to configured providers.
9. Persist the user and assistant messages only for authenticated users.

## College and General Questions

The existing prompt and classifier handle general and college-specific questions without inventing an institution. Institution context is extracted only when identified in the question or recent conversation. MCA, MBA, fees, eligibility, documents, admission, scholarships, and current deadlines use the same knowledge and search orchestration.

## Authentication

Desktop authentication validates and stores the existing Backend JWT. Invalid or expired tokens are removed, while transient network failures preserve the token for recovery. Browser authentication uses the existing frontend `localStorage` JWT path.

## Conversation Context

Both interfaces send the existing `conversationId`:

- Browser: active frontend conversation ID.
- Desktop: `BackendAssistantClient.conversation_id`.

The Backend loads registered conversation history from MySQL and guest context from memory.

## Source Consistency

Desktop and browser requests use separate source values:

- `desktop`
- `browser`

The existing Backend persists sources and source metadata with user and assistant messages.

## Remaining External Dependency

Live provider, Tavily, and MySQL behavior depends on valid credentials and reachable services. Missing providers are handled with explicit unavailable-service responses rather than fabricated answers.
