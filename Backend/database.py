import logging
import uuid
from datetime import datetime, timezone
from typing import Generator
from sqlalchemy import DateTime, ForeignKey, JSON, String, Text, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker
from config import BASE_DIR, get_settings

logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """SQLAlchemy declarative base for MySQL ORM models."""


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(10), nullable=False, default="auto")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    language: Mapped[str] = mapped_column(String(10), nullable=False, default="auto")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="conversations")
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    conversation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("conversations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(10), nullable=False, default="en")
    detected_language: Mapped[str | None] = mapped_column(String(10), nullable=True)
    sources_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    suggested_faqs_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="browser")
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


settings = get_settings()


def _build_engine(url: str):
    connect_args = {"connect_timeout": 2} if url.startswith("mysql") else {}
    if url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    return create_engine(url, pool_pre_ping=True, connect_args=connect_args, future=True)


def _database_connects(candidate) -> bool:
    try:
        with candidate.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as exc:
        logger.warning("Database connection failed (%s).", type(exc).__name__)
        return False


engine = _build_engine(settings.database_url)
using_local_sqlite = False
if settings.database_url.startswith("mysql") and not _database_connects(engine):
    engine.dispose()
    sqlite_path = BASE_DIR / "local_campusai.db"
    logger.warning(
        "MySQL is unavailable. Account data will be stored in %s until DATABASE_URL connects.",
        sqlite_path.name,
    )
    engine = _build_engine(f"sqlite:///{sqlite_path.as_posix()}")
    using_local_sqlite = True

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def init_db() -> bool:
    """Create tables on startup if MySQL is reachable. Returns True if connected."""
    try:
        Base.metadata.create_all(bind=engine)
        if settings.database_url.startswith("mysql") and not using_local_sqlite:
            with engine.begin() as conn:
                password_hash_column = conn.execute(
                    text("SHOW COLUMNS FROM users LIKE 'password_hash'")
                ).mappings().first()
                if password_hash_column and password_hash_column["Null"] == "NO":
                    conn.execute(
                        text("ALTER TABLE users MODIFY COLUMN password_hash VARCHAR(255) NULL")
                    )
                exists = conn.execute(text("SHOW COLUMNS FROM messages LIKE 'source'")).first()
                if not exists:
                    conn.execute(
                        text(
                            "ALTER TABLE messages "
                            "ADD COLUMN source VARCHAR(20) NOT NULL DEFAULT 'browser'"
                        )
                    )
                request_exists = conn.execute(text("SHOW COLUMNS FROM messages LIKE 'request_id'")).first()
                if not request_exists:
                    conn.execute(
                        text(
                            "ALTER TABLE messages "
                            "ADD COLUMN request_id VARCHAR(64) NULL,"
                            "ADD INDEX idx_messages_request_id (request_id)"
                        )
                    )
        return True
    except Exception as exc:
        logger.warning("MySQL database unavailable during startup (%s). Guest chat remains active.", exc)
        return False


def check_db_connection() -> bool:
    """Quick connectivity check for /api/health."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
