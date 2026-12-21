from pathlib import Path
from typing import Optional

import requests


class AuthenticationError(Exception):
    pass


class DesktopAuthenticationService:
    """Uses the existing CampusAI JWT authentication APIs."""

    def __init__(self, base_url: str, token_path: Optional[Path] = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.token_path = token_path or (
            Path(__file__).resolve().parent.parent / "data" / "desktop_auth.json"
        )
        self.access_token: Optional[str] = None
        self.user: Optional[dict] = None

    def load_existing_session(self) -> Optional[dict]:
        if not self.token_path.exists():
            return None
        try:
            import json

            token = json.loads(self.token_path.read_text(encoding="utf-8")).get("accessToken")
            if not token:
                return None
            self.access_token = token
            return self.validate_session()
        except Exception:
            self.access_token = None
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
            if response.status_code != 200:
                if response.status_code in (401, 403):
                    self.logout()
                return None
            self.user = response.json()
            return self.user
        except requests.RequestException:
            return None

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
        self.user = data["user"]
        self.token_path.parent.mkdir(parents=True, exist_ok=True)
        import json

        self.token_path.write_text(
            json.dumps({"accessToken": self.access_token}, indent=2),
            encoding="utf-8",
        )
        try:
            self.token_path.chmod(0o600)
        except (AttributeError, OSError):
            pass
        return self.user

    def logout(self) -> None:
        self.access_token = None
        self.user = None
        if self.token_path.exists():
            self.token_path.unlink()
