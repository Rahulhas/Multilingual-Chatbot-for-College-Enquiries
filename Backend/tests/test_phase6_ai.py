import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from ai_service import (
    AIProviderError,
    GeminiAIProvider,
    GroqAIProvider,
    OpenAIAIProvider,
    generate_with_failover,
    get_ai_provider,
)
from config import Settings
from chatbot import ChatbotService
from schemas import ChatRequest


def make_settings(**overrides) -> Settings:
    defaults = {
        "ai_provider": "groq",
        "ai_temperature": 0.2,
        "groq_api_key": "",
        "openai_api_key": "",
        "gemini_api_key": "",
    }
    defaults.update(overrides)
    return Settings(**defaults)


def test_provider_factory_selection():
    s = make_settings(ai_provider="groq")
    assert isinstance(get_ai_provider(s), GroqAIProvider)
    assert isinstance(get_ai_provider(make_settings(ai_provider="openai")), OpenAIAIProvider)
    assert isinstance(get_ai_provider(make_settings(ai_provider="gemini")), GeminiAIProvider)

    with pytest.raises(AIProviderError):
        get_ai_provider(make_settings(ai_provider="unknown"))


@pytest.mark.anyio
async def test_groq_provider_calls_sdk_with_low_temperature():
    s = make_settings(ai_provider="groq", groq_api_key="test-groq-key")
    mock_response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="Groq answer"))]
    )
    mock_create = AsyncMock(return_value=mock_response)
    mock_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=mock_create)),
        close=AsyncMock(),
    )

    with patch("groq.AsyncGroq", return_value=mock_client):
        reply = await GroqAIProvider(s).generate_reply([{"role": "user", "content": "Hi"}])

    assert reply == "Groq answer"
    assert mock_create.call_args.kwargs["temperature"] == 0.2
    assert mock_create.call_args.kwargs["max_tokens"] == 512
    mock_client.close.assert_awaited_once()


@pytest.mark.anyio
async def test_openai_provider_calls_sdk():
    s = make_settings(ai_provider="openai", openai_api_key="test-openai-key")
    mock_response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="OpenAI answer"))]
    )
    mock_create = AsyncMock(return_value=mock_response)
    mock_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=mock_create)),
        close=AsyncMock(),
    )

    with patch("openai.AsyncOpenAI", return_value=mock_client):
        reply = await OpenAIAIProvider(s).generate_reply([{"role": "user", "content": "Hi"}])

    assert reply == "OpenAI answer"
    mock_client.close.assert_awaited_once()


@pytest.mark.anyio
async def test_gemini_provider_formats_system_and_contents():
    s = make_settings(ai_provider="gemini", gemini_api_key="test-gemini-key")
    mock_generate = AsyncMock(return_value=SimpleNamespace(text="Gemini answer"))
    mock_client = MagicMock()
    mock_client.aio.models.generate_content = mock_generate
    mock_client.aio.aclose = AsyncMock()

    with patch("google.genai.Client", return_value=mock_client):
        reply = await GeminiAIProvider(s).generate_reply(
            [
                {"role": "system", "content": "Be concise"},
                {"role": "user", "content": "Admissions?"},
            ]
        )

    assert reply == "Gemini answer"
    config_arg = mock_generate.call_args.kwargs["config"]
    assert config_arg.temperature == 0.2
    assert config_arg.system_instruction == "Be concise"
    mock_client.aio.aclose.assert_awaited_once()


@pytest.mark.anyio
async def test_failover_switches_from_groq_to_gemini():
    s = make_settings(
        ai_provider="groq",
        groq_api_key="groq-key",
        gemini_api_key="gemini-key",
    )

    with (
        patch.object(GroqAIProvider, "generate_reply", side_effect=AIProviderError("rate limit")),
        patch.object(GeminiAIProvider, "generate_reply", return_value="Fallback Gemini answer"),
    ):
        reply, used_provider = await generate_with_failover(
            s, [{"role": "user", "content": "Scholarship details?"}]
        )

    assert reply == "Fallback Gemini answer"
    assert used_provider == "gemini"


@pytest.mark.anyio
async def test_invalid_primary_provider_falls_back_to_configured_gemini():
    s = make_settings(
        ai_provider="unknown",
        gemini_api_key="gemini-key",
    )
    with patch.object(GeminiAIProvider, "generate_reply", return_value="Gemini fallback"):
        reply, used_provider = await generate_with_failover(
            s, [{"role": "user", "content": "Admission process?"}]
        )
    assert reply == "Gemini fallback"
    assert used_provider == "gemini"


@pytest.mark.anyio
async def test_slow_provider_times_out_before_fallback():
    settings = make_settings(
        ai_provider="groq",
        groq_api_key="groq-key",
        gemini_api_key="gemini-key",
        ai_provider_timeout_seconds=0.01,
        ai_generation_timeout_seconds=0.1,
    )

    async def slow_reply(*_args, **_kwargs):
        await asyncio.sleep(1)

    with (
        patch.object(GroqAIProvider, "generate_reply", side_effect=slow_reply),
        patch.object(GeminiAIProvider, "generate_reply", return_value="Fast fallback"),
    ):
        reply, provider = await generate_with_failover(
            settings, [{"role": "user", "content": "What are the fees?"}]
        )

    assert (reply, provider) == ("Fast fallback", "gemini")


@pytest.mark.anyio
async def test_chat_uses_safe_message_when_all_ai_providers_fail():
    settings = make_settings()
    service = ChatbotService(settings)
    service.rag_service.retrieve = AsyncMock(return_value=[])
    service.search_provider.search = AsyncMock(return_value=[])

    with patch(
        "chatbot.generate_with_failover",
        side_effect=AIProviderError("OpenAI quota details and provider stack trace"),
    ):
        response = await service.process_message(ChatRequest(message="What are the fees?"))

    assert "temporarily unavailable" in response.reply
    assert "quota details" not in response.reply
