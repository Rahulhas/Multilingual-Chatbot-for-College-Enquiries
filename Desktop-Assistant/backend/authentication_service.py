import json
from pathlib import Path
from typing import Optional

import requests


class AuthenticationError(Exception):
    pass


class DesktopAuthenticationService:
    """Uses the backend's local email/password authentication and JWT sessions."""

    def __init__(self, base_url: str, token_path: Optional[Path] = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.token_path = token_path or (
            Path(__file__).resolve().parent.parent / "data" / "desktop_auth.json"
        )
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.user: Optional[dict] = None

    def load_existing_session(self) -> Optional[dict]:
        if not self.token_path.exists():
            return None
        try:
            data = json.loads(self.token_path.read_text(encoding="utf-8"))
            self.access_token = data.get("accessToken")
            self.refresh_token = data.get("refreshToken")
            if not self.access_token:
                return None
            return self.validate_session()
        except (OSError, TypeError, ValueError):
            self.access_token = None
            self.refresh_token = None
            return None

    def validate_session(self) -> Optional[dict]:
        if not self.access_token:
            return None
        try:
            response = requests.get(
                f"{self.base_url}/auth/me",
                headers={"Authorization": f"Bearer {self.access_token}"},
                timeout=10,
            )
        except requests.RequestException:
            return None

        if response.status_code in (401, 403):
            refreshed = self._refresh_session()
            if refreshed is None:
                return None
            if refreshed:
                return self.validate_session()
            self.logout()
            return None
        if response.status_code != 200:
            return None

        self.user = response.json()
        return self.user

    def _refresh_session(self) -> Optional[bool]:
        if not self.refresh_token:
            return False
        try:
            response = requests.post(
                f"{self.base_url}/auth/refresh",
                json={"refreshToken": self.refresh_token},
                timeout=10,
            )
        except requests.RequestException:
            return None
        if response.status_code != 200:
            return False

        data = response.json()
        self.access_token = data["accessToken"]
        self.refresh_token = data["refreshToken"]
        self._save_session()
        return True

    def login(self, email: str, password: str) -> dict:
        response = requests.post(
            f"{self.base_url}/auth/login",
            json={"email": email.strip(), "password": password},
            timeout=15,
        )
        if response.status_code != 200:
            detail = response.json().get("detail", "Login failed") if response.headers.get("content-type", "").startswith("application/json") else "Login failed"
            raise AuthenticationError(detail)
        data = response.json()
        self.access_token = data["accessToken"]
        self.refresh_token = data["refreshToken"]
        self.user = data["user"]
        self._save_session()
        return self.user

    def _save_session(self) -> None:
        self.token_path.parent.mkdir(parents=True, exist_ok=True)
        self.token_path.write_text(
            json.dumps(
                {
                    "accessToken": self.access_token,
                    "refreshToken": self.refresh_token,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        try:
            self.token_path.chmod(0o600)
        except (AttributeError, OSError):
            pass

    def logout(self) -> None:
        self.access_token = None
        self.refresh_token = None
        self.user = None
        if self.token_path.exists():
            self.token_path.unlink()
