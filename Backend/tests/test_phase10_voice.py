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
            SimpleNamespace(text="ಕಾಲೇಜು ಶುಲ್ಕ ಎಷ್ಟು?", language="Kannada"),
            SimpleNamespace(text="कॉलेज प्रवेश की अंतिम तिथि क्या है?", language="Hindi"),
        ]
    )
    mock_client = SimpleNamespace(audio=SimpleNamespace(transcriptions=SimpleNamespace(create=mock_create)))

    with patch("groq.AsyncGroq", return_value=mock_client):
        text_kn, lang_kn = await svc.transcribe(b"x" * 200, "clip.webm", "kn")
        text_hi, lang_hi = await svc.transcribe(b"x" * 200, "clip.webm", "auto")

    assert text_kn == "ಕಾಲೇಜು ಶುಲ್ಕ ಎಷ್ಟು?"
    assert lang_kn == "kn"
    assert mock_create.call_args_list[0].kwargs["language"] == "kn"
    assert mock_create.call_args_list[0].kwargs["response_format"] == "verbose_json"

    assert text_hi == "कॉलेज प्रवेश की अंतिम तिथि क्या है?"
    assert lang_hi == "hi"
    assert "language" not in mock_create.call_args_list[1].kwargs


@pytest.mark.anyio
async def test_auto_transcription_accepts_supported_mixed_language():
    svc = VoiceService(Settings(stt_provider="groq", groq_api_key="gsk-test"))

    with patch.object(
        svc,
        "_transcribe_groq",
        AsyncMock(
            side_effect=[
                ("ಕಾಲೇಜು fees ಎಷ್ಟು?", "English"),
                ("fees kitni hai?", "English"),
                ("college fee eshtu?", "English"),
                ("Mca admission padeyalu process yenide", "English"),
            ]
        ),
    ):
        kannada_text, kannada_lang = await svc.transcribe(b"x" * 200, "clip.webm", "auto")
        hindi_text, hindi_lang = await svc.transcribe(b"x" * 200, "clip.webm", "auto")
        romanized_kannada_text, romanized_kannada_lang = await svc.transcribe(
            b"x" * 200, "clip.webm", "auto"
        )
        admission_kannada_text, admission_kannada_lang = await svc.transcribe(
            b"x" * 200, "clip.webm", "auto"
        )

    assert (kannada_text, kannada_lang) == ("ಕಾಲೇಜು fees ಎಷ್ಟು?", "kn")
    assert (hindi_text, hindi_lang) == ("fees kitni hai?", "hi")
    assert (romanized_kannada_text, romanized_kannada_lang) == ("college fee eshtu?", "kn")
    assert (admission_kannada_text, admission_kannada_lang) == (
        "Mca admission padeyalu process yenide",
        "kn",
    )


@pytest.mark.anyio
async def test_auto_transcription_rejects_unsupported_language():
    svc = VoiceService(
        Settings(stt_provider="groq", groq_api_key="gsk-test", openai_api_key="sk-test")
    )

    with patch.object(
        svc,
        "_transcribe_groq",
        AsyncMock(return_value=("Hola, ¿cómo estás?", "Spanish")),
    ), patch.object(svc, "_transcribe_openai", AsyncMock()) as openai_transcribe:
        with pytest.raises(VoiceServiceError, match="English, Hindi, or Kannada"):
            await svc.transcribe(b"x" * 200, "clip.webm", "auto")
    openai_transcribe.assert_not_awaited()


@pytest.mark.anyio
async def test_transcription_rejects_unsupported_script_even_if_provider_says_english():
    svc = VoiceService(
        Settings(stt_provider="groq", groq_api_key="gsk-test", openai_api_key="")
    )

    with patch.object(
        svc,
        "_transcribe_groq",
        AsyncMock(return_value=("こんにちは", "English")),
    ):
        with pytest.raises(VoiceServiceError, match="English, Hindi, or Kannada"):
            await svc.transcribe(b"x" * 200, "clip.webm", "auto")


@pytest.mark.anyio
async def test_stt_failover_from_groq_to_openai():
    svc = VoiceService(
        Settings(stt_provider="groq", groq_api_key="gsk-test", openai_api_key="sk-test")
    )

    with (
        patch.object(svc, "_transcribe_groq", side_effect=RuntimeError("groq timeout")),
        patch.object(
            svc,
            "_transcribe_openai",
            AsyncMock(return_value=("What are the exam dates?", "English")),
        ),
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
    mock_create.assert_awaited_once_with(
        model="gpt-4o-mini-tts",
        voice="nova",
        input="Welcome to CampusAI",
        speed=1.0,
        instructions="Speak naturally and clearly. Use a natural voice pitch.",
    )


@pytest.mark.anyio
async def test_tts_uses_selected_voice_style_speed_and_pitch():
    svc = VoiceService(Settings(openai_api_key="sk-test"))
    mock_create = AsyncMock(return_value=SimpleNamespace(content=b"ID3-MP3-BYTES"))
    mock_client = SimpleNamespace(audio=SimpleNamespace(speech=SimpleNamespace(create=mock_create)))

    with patch("openai.AsyncOpenAI", return_value=mock_client):
        await svc.synthesize("Welcome to CampusAI", "en", "male", "calm", 1.2, 0.8)

    mock_create.assert_awaited_once_with(
        model="gpt-4o-mini-tts",
        voice="onyx",
        input="Welcome to CampusAI",
        speed=1.2,
        instructions="Speak in a calm, reassuring tone. Use a lower-pitched voice.",
    )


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

    unsupported_message = VoiceService.UNSUPPORTED_LANGUAGE_MESSAGE
    with patch.object(
        VoiceService,
        "transcribe",
        AsyncMock(side_effect=VoiceServiceError(unsupported_message)),
    ):
        unsupported_res = client.post(
            "/api/voice/transcribe",
            files={"audio": ("test.webm", b"0123456789" * 20, "audio/webm")},
            data={"language": "auto"},
        )
    assert unsupported_res.status_code == 503
    assert unsupported_res.json()["detail"] == unsupported_message

    synthesize_mock = AsyncMock(return_value=b"MP3DATA")
    with patch.object(VoiceService, "synthesize", synthesize_mock):
        tts_res = client.post(
            "/api/voice/tts",
            json={
                "text": "Admissions are open",
                "language": "en",
                "gender": "male",
                "style": "friendly",
                "speed": 1.2,
                "pitch": 0.8,
            },
        )
    assert tts_res.status_code == 200
    assert tts_res.content == b"MP3DATA"
    synthesize_mock.assert_awaited_once_with(
        "Admissions are open", "en", "male", "friendly", 1.2, 0.8
    )
