# CampusAI Test Results

## Automated Verification

| Area | Result |
|---|---|
| Complete backend suite | 47 passed |
| Desktop voice tests | 4 passed |
| Phase 3, 4, 6, 7 focused tests | 13 passed |
| RAG and website collection tests | 5 passed |
| FAQ, RAG, and classification tests | 10 passed |
| Frontend TypeScript + Vite production build | Passed |

## Live API Smoke Tests

- `GET /api/health`: status `ok`
- General MCA fee question: classified as `general`, four dynamic FAQs returned.
- College-specific Bangalore University question: classified as `college_specific` and institution resolved.
- MySQL: unavailable in the current environment.
- Tavily: no API key configured.
- Groq: live chat smoke test succeeded.

## Known Environment Limitations

- Browser microphone and speaker behavior requires manual validation in a supported browser.
- Desktop wake-word behavior requires a physical microphone and active wake-word model.
- Live Tavily search and live provider validation require valid API keys.
- Test settings explicitly disable external provider keys unless a test requires them, preventing `.env` credentials from causing real provider requests or leaking async clients into test teardown.
