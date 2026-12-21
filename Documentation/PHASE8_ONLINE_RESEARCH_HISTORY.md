# Phase 8 - Online Research and Chat History

## Backend-First Workflow

Every browser and desktop question is sent to the existing Backend `/api/chat` endpoint. The Backend:

1. Retrieves ChromaDB RAG evidence.
2. Searches Tavily automatically for general, college-specific, comparison, and current questions.
3. Uses follow-up evidence logic when sufficient RAG context already exists.
4. Generates a grounded response through the configured AI provider with failover.
5. Returns source citations for displayed and saved answers.

No desktop-only AI or Chrome-search answer system is used.

## Google Chrome

Chrome is a safe source-opening tool for the latest desktop question. It opens an ordinary Google search page and does not bypass CAPTCHAs, paywalls, login requirements, or account restrictions. Automated authority remains the existing Backend and Tavily search flow.

## Signed-In Persistence

Registered desktop and browser messages are associated with the authenticated user and existing conversation ID. The existing MySQL/SQLAlchemy schema stores:

- User and assistant text
- Timestamps
- Language
- Detected language
- Source as `browser`, `desktop`, or `api`
- Sources and suggested FAQs
- Conversation ID

Guest chat is not associated with a database user and retains only the existing process-memory guest context.

## Request Idempotency

Desktop and browser chat requests include a unique `requestId`.

- Desktop retries 500/429/408/network failures with the same request ID.
- Browser requests generate a unique request ID per send.
- The Backend detects repeated signed-in chat requests by conversation ID and request ID.
- The existing assistant/user message pair is returned instead of creating duplicate messages.
- Guest request IDs are cached briefly in process memory for duplicate-response protection.

Database retry connectivity remains retryable in the desktop client; successful responses are not duplicated.

## Cross-User Isolation

Conversation lookup requires both an authenticated user and ownership of the conversation. Browser account changes clear active conversation state. Desktop sign-out clears its active conversation and bearer token.

## Privacy

Raw microphone recordings are not stored locally or in chat history by default. Only question transcript text and assistant responses are persisted for signed-in users.
