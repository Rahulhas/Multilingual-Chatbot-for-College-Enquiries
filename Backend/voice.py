import io
import logging
from typing import Tuple
from config import Settings
from language import LanguageService
from schemas import LanguageCode, ResolvedLanguage

logger = logging.getLogger(__name__)


class VoiceServiceError(Exception):
    """Raised when STT or TTS service is unavailable or fails."""


class VoiceService:
    """
    Handles Speech-to-Text (Groq Whisper / OpenAI Whisper with failover)
    and Text-to-Speech (OpenAI TTS, with Browser Web Speech fallback in Frontend).
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.language_service = LanguageService()

    async def _transcribe_groq(
        self, audio_bytes: bytes, filename: str, language: LanguageCode
    ) -> str:
        from groq import AsyncGroq

        client = AsyncGroq(api_key=self.settings.groq_api_key.strip())
        file_obj = io.BytesIO(audio_bytes)
        file_obj.name = filename or "recording.webm"

        kwargs = {
            "file": file_obj,
            "model": self.settings.groq_whisper_model,
            "response_format": "json",
        }
        if language in ("en", "hi", "kn"):
            kwargs["language"] = language

        result = await client.audio.transcriptions.create(**kwargs)
        text = getattr(result, "text", "") or ""
        return text.strip()

    async def _transcribe_openai(
        self, audio_bytes: bytes, filename: str, language: LanguageCode
    ) -> str:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self.settings.openai_api_key.strip())
        file_obj = io.BytesIO(audio_bytes)
        file_obj.name = filename or "recording.webm"

        kwargs = {
            "file": file_obj,
            "model": "whisper-1",
            "response_format": "json",
        }
        if language in ("en", "hi", "kn"):
            kwargs["language"] = language

        result = await client.audio.transcriptions.create(**kwargs)
        text = getattr(result, "text", "") or ""
        return text.strip()

    async def transcribe(
        self, audio_bytes: bytes, filename: str, language: LanguageCode
    ) -> Tuple[str, ResolvedLanguage]:
        if not audio_bytes or len(audio_bytes) < 64:
            raise VoiceServiceError("Audio recording is empty or too short.")

        primary = self.settings.stt_provider.strip().lower()
        attempts = []
        if primary == "openai":
            if self.settings.openai_api_key.strip():
                attempts.append(("openai", self._transcribe_openai))
            if self.settings.groq_api_key.strip():
                attempts.append(("groq", self._transcribe_groq))
        else:
            if self.settings.groq_api_key.strip():
                attempts.append(("groq", self._transcribe_groq))
            if self.settings.openai_api_key.strip():
                attempts.append(("openai", self._transcribe_openai))

        if not attempts:
            raise VoiceServiceError(
                "No Whisper STT API key configured (set GROQ_API_KEY or OPENAI_API_KEY in Backend/.env)."
            )

        errors = []
        for provider_name, fn in attempts:
            try:
                transcript = await fn(audio_bytes, filename, language)
                if not transcript:
                    raise VoiceServiceError(f"{provider_name} Whisper returned an empty transcript.")
                resolved_lang: ResolvedLanguage = (
                    language
                    if language in ("en", "hi", "kn")
                    else self.language_service.detect_language(transcript)
                )
                return transcript, resolved_lang
            except Exception as exc:
                logger.warning("STT provider '%s' failed: %s", provider_name, exc)
                errors.append(f"{provider_name}: {exc}")

        raise VoiceServiceError(" | ".join(errors))

    async def synthesize(self, text: str, language: ResolvedLanguage) -> bytes:
        if not self.settings.openai_api_key.strip():
            raise VoiceServiceError(
                "OPENAI_API_KEY not configured; using browser Web Speech API fallback."
            )

        clean_text = " ".join(text.split())[:4000]
        if not clean_text:
            raise VoiceServiceError("Cannot synthesize empty text.")

        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=self.settings.openai_api_key.strip())
            response = await client.audio.speech.create(
                model=self.settings.openai_tts_model,
                voice="alloy",
                input=clean_text,
            )
            return response.content
        except Exception as exc:
            raise VoiceServiceError(f"OpenAI TTS failed: {exc}") from exc
