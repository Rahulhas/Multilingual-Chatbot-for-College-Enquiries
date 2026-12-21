from abc import ABC, abstractmethod
import logging
import inspect
from typing import Dict, List, Tuple
from config import Settings

logger = logging.getLogger(__name__)


class AIProviderError(Exception):
    """Raised when an AI provider is misconfigured or returns an error."""


class BaseAIProvider(ABC):
    """Provider-independent interface for chat completions."""

    name: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True when the required API key is set."""

    @abstractmethod
    async def generate_reply(self, messages: List[Dict[str, str]]) -> str:
        """Generate an assistant reply from OpenAI-style chat messages."""


class GroqAIProvider(BaseAIProvider):
    name = "groq"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def is_configured(self) -> bool:
        return bool(self.settings.groq_api_key.strip())

    async def generate_reply(self, messages: List[Dict[str, str]]) -> str:
        if not self.is_configured():
            raise AIProviderError("GROQ_API_KEY is not configured in Backend/.env.")
        try:
            from groq import AsyncGroq

            client = AsyncGroq(api_key=self.settings.groq_api_key.strip())
            response = await client.chat.completions.create(
                model=self.settings.groq_model,
                messages=messages,  # type: ignore[arg-type]
                temperature=self.settings.ai_temperature,
                max_tokens=1536,
            )
            content = response.choices[0].message.content if response.choices else None
            if not content:
                raise AIProviderError("Groq returned an empty response.")
            return content.strip()
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(f"Groq API error: {exc}") from exc


class OpenAIAIProvider(BaseAIProvider):
    name = "openai"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def is_configured(self) -> bool:
        return bool(self.settings.openai_api_key.strip())

    async def generate_reply(self, messages: List[Dict[str, str]]) -> str:
        if not self.is_configured():
            raise AIProviderError("OPENAI_API_KEY is not configured in Backend/.env.")
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=self.settings.openai_api_key.strip())
            response = await client.chat.completions.create(
                model=self.settings.openai_model,
                messages=messages,  # type: ignore[arg-type]
                temperature=self.settings.ai_temperature,
                max_tokens=1536,
            )
            content = response.choices[0].message.content if response.choices else None
            if not content:
                raise AIProviderError("OpenAI returned an empty response.")
            return content.strip()
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(f"OpenAI API error: {exc}") from exc


class GeminiAIProvider(BaseAIProvider):
    name = "gemini"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def is_configured(self) -> bool:
        return bool(self.settings.gemini_api_key.strip())

    async def generate_reply(self, messages: List[Dict[str, str]]) -> str:
        if not self.is_configured():
            raise AIProviderError("GEMINI_API_KEY is not configured in Backend/.env.")
        client = None
        try:
            from google import genai
            from google.genai import types

            system_parts: List[str] = []
            contents: List[types.Content] = []
            for msg in messages:
                role = msg.get("role", "user")
                text = msg.get("content", "")
                if role == "system":
                    system_parts.append(text)
                else:
                    gemini_role = "model" if role == "assistant" else "user"
                    contents.append(
                        types.Content(
                            role=gemini_role,
                            parts=[types.Part.from_text(text=text)],
                        )
                    )

            client = genai.Client(api_key=self.settings.gemini_api_key.strip())
            config = types.GenerateContentConfig(
                temperature=self.settings.ai_temperature,
                system_instruction="\n\n".join(system_parts) if system_parts else None,
            )
            response = await client.aio.models.generate_content(
                model=self.settings.gemini_model,
                contents=contents,
                config=config,
            )
            text = getattr(response, "text", None)
            if not text:
                raise AIProviderError("Gemini returned an empty response.")
            return text.strip()
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(f"Gemini API error: {exc}") from exc
        finally:
            if client is not None:
                try:
                    close_result = client.aio.aclose()
                    if inspect.isawaitable(close_result):
                        await close_result
                except Exception as exc:
                    logger.warning("Gemini async client cleanup failed: %s", exc)


PROVIDER_REGISTRY = {
    "groq": GroqAIProvider,
    "openai": OpenAIAIProvider,
    "gemini": GeminiAIProvider,
}


def get_ai_provider(settings: Settings, provider_name: str | None = None) -> BaseAIProvider:
    """Factory returning an AI provider instance by name or settings.ai_provider."""
    selected = (provider_name or settings.ai_provider).strip().lower()
    provider_cls = PROVIDER_REGISTRY.get(selected)
    if not provider_cls:
        raise AIProviderError(
            f"Unsupported AI_PROVIDER '{selected}'. Choose groq, openai, or gemini."
        )
    return provider_cls(settings)


async def generate_with_failover(
    settings: Settings, messages: List[Dict[str, str]]
) -> Tuple[str, str]:
    """
    Try the primary configured AI_PROVIDER first, and automatically fail over
    to any other provider whose API key is configured in Backend/.env.
    Returns (reply_text, used_provider_name).
    """
    primary_name = settings.ai_provider.strip().lower()
    candidate_providers: List[BaseAIProvider] = []
    errors: List[str] = []

    try:
        candidate_providers.append(get_ai_provider(settings, primary_name))
    except AIProviderError as exc:
        logger.warning("Configured AI provider is invalid: %s", exc)
        errors.append(f"{primary_name}: {exc}")

    for name in PROVIDER_REGISTRY:
        if name != primary_name:
            candidate = get_ai_provider(settings, name)
            if candidate.is_configured():
                candidate_providers.append(candidate)

    for provider in candidate_providers:
        try:
            reply = await provider.generate_reply(messages)
            return reply, provider.name
        except AIProviderError as exc:
            logger.warning("AI provider '%s' failed: %s", provider.name, exc)
            errors.append(f"{provider.name}: {exc}")

    raise AIProviderError(" | ".join(errors))
