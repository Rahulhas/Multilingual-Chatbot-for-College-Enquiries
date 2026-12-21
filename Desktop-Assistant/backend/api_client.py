import requests


class ApiClient:
    def __init__(self, base_url: str, access_token: str | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.access_token = access_token

    def set_access_token(self, access_token: str | None) -> None:
        self.access_token = access_token

    @property
    def headers(self) -> dict:
        return {"Authorization": f"Bearer {self.access_token}"} if self.access_token else {}

    def get(self, path: str, timeout: float = 15) -> requests.Response:
        return requests.get(f"{self.base_url}/{path.lstrip('/')}", headers=self.headers, timeout=timeout)

    def post(self, path: str, timeout: float = 60, **kwargs) -> requests.Response:
        return requests.post(
            f"{self.base_url}/{path.lstrip('/')}",
            headers={**self.headers, **kwargs.pop("headers", {})},
            timeout=timeout,
            **kwargs,
        )
