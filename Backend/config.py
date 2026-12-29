from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    """Centralized environment configuration loaded from Backend/.env."""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CampusAI Multilingual College Chatbot"
    app_env: str = "development"
    host: str = "127.0.0.1"
    port: int = 8000
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Optional college branding/domain filter (empty = general college mode)
    college_name: str = ""
    college_official_domain: str = ""
    college_social_handles: str = ""

    # MySQL & local JWT authentication
    database_url: str = "mysql+pymysql://root:password@localhost:3306/college_chatbot"
    jwt_secret_key: str = "dev-only-change-before-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    jwt_refresh_expire_days: int = 30

    # AI Providers
    ai_provider: str = "groq"
    ai_temperature: float = 0.2
    ai_provider_timeout_seconds: float = 25.0
    ai_generation_timeout_seconds: float = 50.0
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    # RAG / Embeddings
    embedding_provider: str = "gemini"
    gemini_embedding_model: str = "gemini-embedding-001"
    openai_embedding_model: str = "text-embedding-3-small"
    chroma_persist_dir: str = "chroma_db"
    documents_dir: str = "documents"

    # Search
    search_provider: str = "tavily"
    search_depth: str = "basic"
    search_max_results: int = 5
    tavily_api_key: str = ""

    # Voice
    stt_provider: str = "groq"
    groq_whisper_model: str = "whisper-large-v3-turbo"
    openai_tts_model: str = "gpt-4o-mini-tts"

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def resolved_chroma_dir(self) -> Path:
        path = Path(self.chroma_persist_dir)
        return path if path.is_absolute() else BASE_DIR / path

    @property
    def resolved_documents_dir(self) -> Path:
        path = Path(self.documents_dir)
        return path if path.is_absolute() else BASE_DIR / path

    def validate_production(self) -> None:
        if self.app_env.strip().lower() != "production":
            return
        if (
            self.jwt_secret_key == "dev-only-change-before-production"
            or len(self.jwt_secret_key.strip()) < 32
        ):
            raise RuntimeError("Production JWT_SECRET_KEY must be at least 32 characters.")
        if not self.database_url.strip() or "password" in self.database_url.lower():
            raise RuntimeError("Production DATABASE_URL must use configured credentials.")
        if "*" in self.allowed_origins:
            raise RuntimeError("Production ALLOWED_ORIGINS must contain exact HTTPS origins.")
        origins = self.cors_origins
        if not origins:
            raise RuntimeError("Production ALLOWED_ORIGINS is required.")


@lru_cache
def get_settings() -> Settings:
    return Settings()
