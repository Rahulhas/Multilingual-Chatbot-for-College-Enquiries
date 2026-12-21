# Phase 12 - Production Security and Deployment

## Production Configuration

Set `APP_ENV=production` and exact frontend origins in `ALLOWED_ORIGINS`. Production startup rejects:

- JWT secrets shorter than 32 characters.
- Placeholder JWT secrets.
- Database URLs containing the placeholder `password`.
- Missing or wildcard CORS origins.

Example:

```env
APP_ENV=production
ALLOWED_ORIGINS=https://campus.example.edu
JWT_SECRET_KEY=<32+-character-random-secret>
DATABASE_URL=mysql+pymysql://campusai:<strong-password>@db-host:3306/college_chatbot
```

## Security Headers

Every HTTP response includes:

- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy: camera=(self), microphone=(self), geolocation=()`

Production responses add HSTS. Auth and conversation routes return `Cache-Control: no-store`.

## Deployment

Build the frontend and serve it behind HTTPS:

```powershell
cd Frontend
npm.cmd run build
```

Start the Backend with a production process manager:

```powershell
cd Backend
.\.venv\Scripts\python.exe -m uvicorn app:app --host 0.0.0.0 --port 8000
```

Put the API behind a reverse proxy that supplies TLS and limits request size/rate. Use exact CORS origins and do not expose provider/database credentials.

## Desktop and Browser Security

- Desktop wake-word detection remains local.
- Raw audio is not stored.
- Signed-in desktop tokens are stored in `Desktop-Assistant/data/desktop_auth.json`; the file uses owner-only permissions where supported.
- Browser tokens use the existing frontend local-storage implementation.
- Conversation routes require JWT ownership checks.
- Chrome actions are limited to authorized search-link opening.

## Backups and Operations

- Back up MySQL `college_chatbot`.
- Back up `Backend/documents/`.
- Back up `Backend/chroma_db/` or re-run RAG ingestion after restore.
- Rotate JWT/provider/database credentials outside source control.
- Monitor Backend logs and health endpoint.

## Remaining Manual/External Work

- TLS certificate and reverse-proxy configuration.
- Real-world rate limiting at the proxy/load-balancer layer.
- MySQL and provider credentials.
- Production browser and desktop microphone testing.
- Genuine Hey Arc model deployment.
