from typing import Optional

import requests


class HistoryService:
    def __init__(self, base_url: str, access_token: Optional[str] = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.access_token = access_token

    def set_access_token(self, access_token: Optional[str]) -> None:
        self.access_token = access_token

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.access_token}"} if self.access_token else {}

    def list_conversations(self) -> list:
        if not self.access_token:
            return []
        response = requests.get(f"{self.base_url}/conversations", headers=self._headers(), timeout=15)
        response.raise_for_status()
        return response.json()

    def get_conversation(self, conversation_id: str) -> dict:
        if not self.access_token:
            return {"messages": []}
        response = requests.get(
            f"{self.base_url}/conversations/{conversation_id}",
            headers=self._headers(),
            timeout=15,
        )
        response.raise_for_status()
        return response.json()
