from voice_listener import BackendAssistantClient


class SpeechRecognitionService:
    """Post-wake-word transcription and chat orchestration."""

    def __init__(self, client: BackendAssistantClient) -> None:
        self.client = client

    def transcribe_and_answer(self, wav_bytes: bytes, preferred_language: str = "auto") -> dict:
        return self.client.transcribe_and_ask(wav_bytes, preferred_language)
