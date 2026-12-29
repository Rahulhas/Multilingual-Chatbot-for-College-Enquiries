import io
import logging
import unicodedata
from typing import Optional, Tuple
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

    SUPPORTED_SPEECH_LANGUAGES: dict[str, ResolvedLanguage] = {
        "en": "en",
        "eng": "en",
        "english": "en",
        "hi": "hi",
        "hin": "hi",
        "hindi": "hi",
        "kn": "kn",
        "kan": "kn",
        "kannada": "kn",
    }

    UNSUPPORTED_LANGUAGE_MESSAGE = (
        "I couldn't identify the speech as English, Hindi, or Kannada. "
        "Please try again in one of those languages. English-Hindi and "
        "English-Kannada mixing is supported."
    )

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.language_service = LanguageService()

    @classmethod
    def _resolve_speech_language(
        cls, detected_language: str, transcript: str, language_service: LanguageService
    ) -> Optional[ResolvedLanguage]:
        supported_scripts = ("LATIN", "DEVANAGARI", "KANNADA")
        if any(
            unicodedata.category(char).startswith("L")
            and not any(script in unicodedata.name(char, "") for script in supported_scripts)
            for char in transcript
        ):
            return None

        normalized = detected_language.strip().lower()
        resolved = cls.SUPPORTED_SPEECH_LANGUAGES.get(normalized)
        if resolved == "en":
            transcript_language, is_mixed_latin = language_service.detect_language_details(transcript)
            if is_mixed_latin and transcript_language in ("hi", "kn"):
                return transcript_language
        return resolved

    async def _transcribe_groq(
        self, audio_bytes: bytes, filename: str, language: LanguageCode
    ) -> Tuple[str, str]:
        from groq import AsyncGroq

        client = AsyncGroq(api_key=self.settings.groq_api_key.strip())
        file_obj = io.BytesIO(audio_bytes)
        file_obj.name = filename or "recording.webm"

        kwargs = {
            "file": file_obj,
            "model": self.settings.groq_whisper_model,
            "response_format": "verbose_json",
        }
        if language in ("en", "hi", "kn"):
            kwargs["language"] = language

        result = await client.audio.transcriptions.create(**kwargs)
        text = getattr(result, "text", "") or ""
        detected_language = getattr(result, "language", "") or ""
        return text.strip(), str(detected_language)

    async def _transcribe_openai(
        self, audio_bytes: bytes, filename: str, language: LanguageCode
    ) -> Tuple[str, str]:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self.settings.openai_api_key.strip())
        file_obj = io.BytesIO(audio_bytes)
        file_obj.name = filename or "recording.webm"

        kwargs = {
            "file": file_obj,
            "model": "whisper-1",
            "response_format": "verbose_json",
        }
        if language in ("en", "hi", "kn"):
            kwargs["language"] = language

        result = await client.audio.transcriptions.create(**kwargs)
        text = getattr(result, "text", "") or ""
        detected_language = getattr(result, "language", "") or ""
        return text.strip(), str(detected_language)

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
        unsupported_language_detected = False
        for provider_name, fn in attempts:
            try:
                transcript, detected_language = await fn(audio_bytes, filename, language)
                if not transcript:
                    raise VoiceServiceError(f"{provider_name} Whisper returned an empty transcript.")
                resolved_lang = self._resolve_speech_language(
                    detected_language, transcript, self.language_service
                )
                if resolved_lang is None:
                    unsupported_language_detected = True
                    break
                return transcript, resolved_lang
            except Exception as exc:
                logger.warning("STT provider '%s' failed: %s", provider_name, exc)
                errors.append(f"{provider_name}: {exc}")

        if unsupported_language_detected:
            raise VoiceServiceError(self.UNSUPPORTED_LANGUAGE_MESSAGE)
        raise VoiceServiceError(" | ".join(errors))

    async def synthesize(
        self,
        text: str,
        language: ResolvedLanguage,
        gender: str = "female",
        style: str = "natural",
        speed: float = 1.0,
        pitch: float = 1.0,
    ) -> bytes:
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
            request = {
                "model": self.settings.openai_tts_model,
                "voice": "nova" if gender == "female" else "onyx",
                "input": clean_text,
                "speed": speed,
            }
            if self.settings.openai_tts_model == "gpt-4o-mini-tts":
                style_instructions = {
                    "natural": "Speak naturally and clearly.",
                    "friendly": "Speak in a friendly, approachable tone.",
                    "professional": "Speak in a professional, polished tone.",
                    "calm": "Speak in a calm, reassuring tone.",
                    "energetic": "Speak in an upbeat, energetic tone.",
                }
                pitch_instruction = (
                    "Use a lower-pitched voice."
                    if pitch < 1
                    else "Use a higher-pitched voice."
                    if pitch > 1
                    else "Use a natural voice pitch."
                )
                request["instructions"] = (
                    f"{style_instructions.get(style, style_instructions['natural'])} "
                    f"{pitch_instruction}"
                )

            response = await client.audio.speech.create(
                **request,
            )
            return response.content
        except Exception as exc:
            raise VoiceServiceError(f"OpenAI TTS failed: {exc}") from exc
