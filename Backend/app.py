import asyncio
import logging
from contextlib import asynccontextmanager
from urllib.parse import urlparse
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session
from auth import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    get_current_user,
    get_optional_user,
    hash_password,
    verify_password,
)
from chatbot import ChatbotService
from config import Settings, get_settings
from database import Conversation, User, check_db_connection, get_db, init_db
from rag import RAGService
from schemas import (
    ChatMessageSchema,
    ChatRequest,
    ChatResponse,
    ConversationDetailSchema,
    ConversationSummarySchema,
    AuthResponse,
    DesktopAuthResponse,
    HealthResponse,
    LanguageCode,
    SourceCitation,
    TTSRequest,
    UserProfileSchema,
    UserProfileUpdateRequest,
    UserLoginRequest,
    UserRefreshRequest,
    UserRegisterRequest,
)
from voice import VoiceService, VoiceServiceError
from college_collector import CollegeWebsiteCollector
from web_search import get_search_provider

logger = logging.getLogger(__name__)


def _startup_init(settings: Settings) -> dict:
    db_ok = init_db()
    rag_count = 0
    rag_error = None
    try:
        stats = RAGService(settings).ingest_documents()
        rag_count = stats.get("total_chunks", 0)
    except Exception as exc:
        rag_error = str(exc)
        logger.warning("RAG startup indexing failed: %s", exc)
    return {"db_ok": db_ok, "rag_count": rag_count, "rag_error": rag_error}


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.validate_production()
    settings.resolved_documents_dir.mkdir(parents=True, exist_ok=True)
    settings.resolved_chroma_dir.mkdir(parents=True, exist_ok=True)
    app.state.rag_count = None

    async def _warm_up():
        res = await asyncio.to_thread(_startup_init, settings)
        app.state.rag_count = res["rag_count"]

    warm_task = asyncio.create_task(_warm_up())
    try:
        yield
    finally:
        if not warm_task.done():
            warm_task.cancel()


app = FastAPI(
    title="CampusAI — Multilingual College Enquiry Chatbot API",
    version="0.5.0",
    lifespan=lifespan,
)

_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(self), microphone=(self), geolocation=()"
    if _settings.app_env.strip().lower() == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if request.url.path.startswith("/api/auth") or request.url.path.startswith("/api/conversations"):
        response.headers["Cache-Control"] = "no-store"
    return response


def get_chatbot_service(settings: Settings = Depends(get_settings)) -> ChatbotService:
    return ChatbotService(settings)


def get_voice_service(settings: Settings = Depends(get_settings)) -> VoiceService:
    return VoiceService(settings)


def _to_user_profile(user: User) -> UserProfileSchema:
    return UserProfileSchema(
        id=user.id,
        fullName=user.full_name,
        email=user.email,
        preferredLanguage=user.preferred_language,  # type: ignore[arg-type]
        createdAt=user.created_at,
    )


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
async def health_check(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    db_ok = await asyncio.to_thread(check_db_connection)
    cached_rag = getattr(request.app.state, "rag_count", None)
    if cached_rag is not None:
        rag_ready = cached_rag > 0
    else:
        chroma_dir = settings.resolved_chroma_dir
        rag_ready = chroma_dir.exists() and any(chroma_dir.iterdir())
    return HealthResponse(
        status="ok",
        appName=settings.app_name,
        aiProvider=settings.ai_provider,
        searchProvider=settings.search_provider,
        embeddingProvider=settings.embedding_provider,
        phaseReady={
            "phase4_fastapi": True,
            "phase5_mysql_auth": db_ok,
            "phase6_ai_providers": bool(
                settings.groq_api_key or settings.openai_api_key or settings.gemini_api_key
            ),
            "phase7_web_search": bool(settings.tavily_api_key),
            "phase8_rag_chromadb": rag_ready,
            "phase10_voice": bool(settings.groq_api_key or settings.openai_api_key),
        },
    )


@app.post("/api/chat", response_model=ChatResponse, tags=["Chat"])
async def chat_endpoint(
    payload: ChatRequest,
    chatbot: ChatbotService = Depends(get_chatbot_service),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> ChatResponse:
    """Process a guest or registered user question with RAG + automatic web search."""
    return await chatbot.process_message(payload, db=db, current_user=current_user)


@app.post("/api/colleges/discover", tags=["Colleges"])
async def discover_college_website(
    payload: dict,
    settings: Settings = Depends(get_settings),
) -> dict:
    institution = str(payload.get("institution") or "").strip()
    if not institution:
        raise HTTPException(status_code=422, detail="institution is required.")
    collector = CollegeWebsiteCollector(settings, get_search_provider(settings))
    detected = str(payload.get("language") or "en")
    url = await collector.discover_official_site(institution, detected)
    return {
        "institution": institution,
        "officialUrl": url,
        "verified": bool(url),
    }


@app.post("/api/colleges/collect", tags=["Colleges"])
async def collect_college_website(
    payload: dict,
    settings: Settings = Depends(get_settings),
) -> dict:
    institution = str(payload.get("institution") or "").strip()
    start_url = str(payload.get("officialUrl") or "").strip()
    if not institution or not start_url:
        raise HTTPException(status_code=422, detail="institution and officialUrl are required.")

    parsed = urlparse(start_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise HTTPException(status_code=422, detail="officialUrl must be an HTTP(S) URL.")

    collector = CollegeWebsiteCollector(settings, get_search_provider(settings))
    discovered_url = await collector.discover_official_site(institution)
    if not discovered_url:
        raise HTTPException(
            status_code=404,
            detail="Could not verify an official website for this institution.",
        )
    discovered_host = urlparse(discovered_url).netloc.lower().removeprefix("www.")
    supplied_host = parsed.netloc.lower().removeprefix("www.")
    if supplied_host != discovered_host:
        raise HTTPException(
            status_code=422,
            detail="The supplied URL does not match the discovered official institution domain.",
        )
    documents = await collector.collect(institution, start_url)
    stats = RAGService(settings).ingest_collected_documents(documents)
    return {
        "institution": institution,
        "pagesCollected": len(documents),
        **stats,
    }


# --- Authentication & Profile Routes ---


@app.post("/api/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED, tags=["Auth"])
async def register_user(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    normalized_email = str(payload.email).strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )
    user = User(
        full_name=payload.fullName.strip(),
        email=normalized_email,
        password_hash=hash_password(payload.password),
        preferred_language=payload.preferredLanguage,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc
    except OperationalError as exc:
        db.rollback()
        logger.exception("Could not store a new account.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Account storage is unavailable. Check the database connection.",
        ) from exc
    db.refresh(user)
    return AuthResponse(accessToken=create_access_token(user.id, settings), user=_to_user_profile(user))


@app.post("/api/auth/login", response_model=DesktopAuthResponse, tags=["Auth"])
async def login_user(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DesktopAuthResponse:
    normalized_email = str(payload.email).strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    return DesktopAuthResponse(
        accessToken=create_access_token(user.id, settings),
        refreshToken=create_refresh_token(user.id, settings),
        user=_to_user_profile(user),
    )


@app.post("/api/auth/refresh", response_model=DesktopAuthResponse, tags=["Auth"])
async def refresh_local_session(
    payload: UserRefreshRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DesktopAuthResponse:
    user_id = decode_refresh_token(payload.refreshToken, settings)
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )
    return DesktopAuthResponse(
        accessToken=create_access_token(user.id, settings),
        refreshToken=create_refresh_token(user.id, settings),
        user=_to_user_profile(user),
    )


@app.get("/api/auth/me", response_model=UserProfileSchema, tags=["Auth"])
async def get_profile(current_user: User = Depends(get_current_user)) -> UserProfileSchema:
    return _to_user_profile(current_user)


@app.patch("/api/auth/profile", response_model=UserProfileSchema, tags=["Auth"])
async def update_profile(
    payload: UserProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserProfileSchema:
    if payload.fullName is not None:
        current_user.full_name = payload.fullName.strip()
    if payload.preferredLanguage is not None:
        current_user.preferred_language = payload.preferredLanguage

    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return _to_user_profile(current_user)


# --- Saved Conversation Routes (Registered Users Only) ---


@app.get(
    "/api/conversations",
    response_model=list[ConversationSummarySchema],
    tags=["Conversations"],
)
async def list_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ConversationSummarySchema]:
    stmt = (
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
    )
    rows = db.scalars(stmt).all()
    return [
        ConversationSummarySchema(
            id=c.id,
            title=c.title,
            updatedAt=c.updated_at,
            language=c.language,  # type: ignore[arg-type]
        )
        for c in rows
    ]


@app.get(
    "/api/conversations/{conversation_id}",
    response_model=ConversationDetailSchema,
    tags=["Conversations"],
)
async def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationDetailSchema:
    conv = db.get(Conversation, conversation_id)
    if not conv or conv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")

    messages = [
        ChatMessageSchema(
            id=m.id,
            role=m.role,  # type: ignore[arg-type]
            content=m.content,
            language=m.language,  # type: ignore[arg-type]
            detectedLanguage=m.detected_language,  # type: ignore[arg-type]
            sources=[SourceCitation(**s) for s in (m.sources_json or [])],
            suggestedFaqs=list(m.suggested_faqs_json or []),
            createdAt=m.created_at,
            source=m.source if m.source in ("browser", "desktop", "api") else "browser",
        )
        for m in conv.messages
    ]

    return ConversationDetailSchema(
        id=conv.id,
        title=conv.title,
        updatedAt=conv.updated_at,
        language=conv.language,  # type: ignore[arg-type]
        messages=messages,
    )


@app.delete("/api/conversations/{conversation_id}", tags=["Conversations"])
async def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    conv = db.get(Conversation, conversation_id)
    if not conv or conv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")

    db.delete(conv)
    db.commit()
    return {"status": "deleted"}


# --- Voice Routes (Whisper STT & TTS, Phase 10) ---


@app.post("/api/voice/transcribe", tags=["Voice"])
async def transcribe_voice(
    audio: UploadFile = File(...),
    language: LanguageCode = Form("auto"),
    voice_service: VoiceService = Depends(get_voice_service),
) -> dict:
    try:
        audio_bytes = await audio.read()
        text, detected_lang = await voice_service.transcribe(
            audio_bytes, audio.filename or "recording.webm", language
        )
        return {"text": text, "language": detected_lang}
    except VoiceServiceError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@app.post("/api/voice/tts", tags=["Voice"])
async def synthesize_voice(
    payload: TTSRequest,
    voice_service: VoiceService = Depends(get_voice_service),
) -> Response:
    try:
        audio_bytes = await voice_service.synthesize(
            payload.text,
            payload.language,
            payload.gender,
            payload.style,
            payload.speed,
            payload.pitch,
        )
        return Response(content=audio_bytes, media_type="audio/mpeg")
    except VoiceServiceError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
