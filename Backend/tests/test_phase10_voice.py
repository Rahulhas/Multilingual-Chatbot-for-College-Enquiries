from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
import pytest
from app import app
from config import Settings
from voice import VoiceService, VoiceServiceError


@pytest.mark.anyio
async def test_voice_rejects_empty_audio():
    svc = VoiceService(Settings(groq_api_key="gsk-test"))
    with pytest.raises(VoiceServiceError):
        await svc.transcribe(b"", "empty.webm", "auto")


@pytest.mark.anyio
async def test_groq_whisper_stt_with_language_hint_and_auto_detect():
    svc = VoiceService(Settings(stt_provider="groq", groq_api_key="gsk-test"))

    mock_create = AsyncMock(
        side_effect=[
            SimpleNamespace(text="ಕಾಲೇಜು ಶುಲ್ಕ ಎಷ್ಟು?"),
            SimpleNamespace(text="कॉलेज प्रवेश की अंतिम तिथि क्या है?"),
        ]
    )
    mock_client = SimpleNamespace(audio=SimpleNamespace(transcriptions=SimpleNamespace(create=mock_create)))

    with patch("groq.AsyncGroq", return_value=mock_client):
        text_kn, lang_kn = await svc.transcribe(b"x" * 200, "clip.webm", "kn")
        text_hi, lang_hi = await svc.transcribe(b"x" * 200, "clip.webm", "auto")

    assert text_kn == "ಕಾಲೇಜು ಶುಲ್ಕ ಎಷ್ಟು?"
    assert lang_kn == "kn"
    assert mock_create.call_args_list[0].kwargs["language"] == "kn"

    assert text_hi == "कॉलेज प्रवेश की अंतिम तिथि क्या है?"
    assert lang_hi == "hi"
    assert "language" not in mock_create.call_args_list[1].kwargs


@pytest.mark.anyio
async def test_stt_failover_from_groq_to_openai():
    svc = VoiceService(
        Settings(stt_provider="groq", groq_api_key="gsk-test", openai_api_key="sk-test")
    )

    with (
        patch.object(svc, "_transcribe_groq", side_effect=RuntimeError("groq timeout")),
        patch.object(svc, "_transcribe_openai", AsyncMock(return_value="What are the exam dates?")),
    ):
        text, lang = await svc.transcribe(b"x" * 200, "voice.webm", "auto")

    assert text == "What are the exam dates?"
    assert lang == "en"


@pytest.mark.anyio
async def test_openai_tts_and_missing_key_fallback_error():
    svc_no_key = VoiceService(Settings(openai_api_key=""))
    with pytest.raises(VoiceServiceError):
        await svc_no_key.synthesize("Hello student", "en")

    svc = VoiceService(Settings(openai_api_key="sk-test"))
    mock_create = AsyncMock(return_value=SimpleNamespace(content=b"ID3-MP3-BYTES"))
    mock_client = SimpleNamespace(audio=SimpleNamespace(speech=SimpleNamespace(create=mock_create)))

    with patch("openai.AsyncOpenAI", return_value=mock_client):
        audio = await svc.synthesize("Welcome to CampusAI", "en")

    assert audio == b"ID3-MP3-BYTES"


def test_voice_api_endpoints_integration():
    client = TestClient(app)
    with patch.object(VoiceService, "transcribe", AsyncMock(return_value=("Hello", "en"))):
        res = client.post(
            "/api/voice/transcribe",
            files={"audio": ("test.webm", b"0123456789" * 20, "audio/webm")},
            data={"language": "auto"},
        )
    assert res.status_code == 200
    assert res.json() == {"text": "Hello", "language": "en"}

    with patch.object(VoiceService, "synthesize", AsyncMock(return_value=b"MP3DATA")):
        tts_res = client.post(
            "/api/voice/tts",
            json={"text": "Admissions are open", "language": "en"},
        )
    assert tts_res.status_code == 200
    assert tts_res.content == b"MP3DATA"
