from typing import Optional
import time
import uuid

import requests


class ChatService:
    def __init__(self, base_url: str, access_token: Optional[str] = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.access_token = access_token
        self.conversation_id: Optional[str] = None

    def set_access_token(self, access_token: Optional[str]) -> None:
        self.access_token = access_token

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.access_token}"} if self.access_token else {}

    def send_text(self, message: str, preferred_language: str = "auto") -> dict:
        payload = {
            "message": message,
            "preferredLanguage": preferred_language,
            "conversationId": self.conversation_id,
            "source": "desktop",
            "requestId": uuid.uuid4().hex,
        }
        response = None
        for attempt in range(3):
            try:
                response = requests.post(
                    f"{self.base_url}/chat",
                    headers=self._headers(),
                    json=payload,
                    timeout=60,
                )
                if response.status_code == 200:
                    break
                if response.status_code not in {408, 429} and response.status_code < 500:
                    break
            except requests.RequestException:
                if attempt == 2:
                    raise
            if attempt < 2:
                time.sleep(0.25 * (attempt + 1))
        if response.status_code != 200:
            raise RuntimeError(f"Chat API error ({response.status_code}): {response.text}")
        data = response.json()
        if data.get("conversationId"):
            self.conversation_id = data["conversationId"]
        return data
