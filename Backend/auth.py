from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from config import Settings, get_settings
from database import User, get_db

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plain-text password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def create_access_token(user_id: str, settings: Settings) -> str:
    """Create a signed JWT for an authenticated local account."""
    _validate_jwt_secret(settings)
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
        "type": "access",
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: str, settings: Settings) -> str:
    """Create a longer-lived JWT used only to rotate local access tokens."""
    _validate_jwt_secret(settings)
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "iat": now,
        "exp": now + timedelta(days=settings.jwt_refresh_expire_days),
        "type": "refresh",
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def _validate_jwt_secret(settings: Settings) -> None:
    if settings.app_env.strip().lower() == "production" and (
        settings.jwt_secret_key == "dev-only-change-before-production"
        or len(settings.jwt_secret_key.strip()) < 32
    ):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Production JWT secret is not configured securely.",
        )


def _decode_token(token: str, settings: Settings, expected_type: str) -> str:
    _validate_jwt_secret(settings)
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please sign in again.",
        ) from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc
    user_id = payload.get("sub")
    token_type = payload.get("type", "access")
    if not isinstance(user_id, str) or not user_id or token_type != expected_type:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )
    return user_id


def decode_access_token(token: str, settings: Settings) -> str:
    """Decode a local access token and return the user ID."""
    return _decode_token(token, settings, "access")


def decode_refresh_token(token: str, settings: Settings) -> str:
    """Decode a local refresh token and return the user ID."""
    return _decode_token(token, settings, "refresh")


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User | None:
    """Return the authenticated local user when a Bearer token is present."""
    if credentials is None:
        return None
    user = db.get(User, decode_access_token(credentials.credentials, settings))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )
    return user


def get_current_user(
    current_user: User | None = Depends(get_optional_user),
) -> User:
    """Require an authenticated registered user."""
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Sign in to access saved conversations.",
        )
    return current_user
