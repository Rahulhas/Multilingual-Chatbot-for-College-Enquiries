import json
from unittest.mock import MagicMock, patch
import numpy as np
import pytest
from pathlib import Path
from main import DesktopAssistantApp
from voice_listener import BackendAssistantClient, DesktopVoiceListener, pcm_frames_to_wav_bytes
from wake_word import WakeWordDetector, WakeWordError
from config.settings import AssistantSettings
from backend.authentication_service import DesktopAuthenticationService
from backend.history_service import HistoryService
from app.state_manager import AssistantStateManager
from app.conversation_manager import ConversationManager
from wake_word.configuration import resolve_hey_arc_model
from wake_word.trainer import training_status
from wake_word.evaluator import describe_evaluation_status
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prepare_dataset import split_counts
from train_hey_arc import validate_dataset
from audio.recorder import QuestionRecorder
from audio.speech_output import speak_text_windows
import queue
import requests


def test_app_defaults_to_hey_arc_and_starts_listening_automatically(monkeypatch):
    monkeypatch.delenv("WAKE_WORD_NAME", raising=False)
    monkeypatch.delenv("WAKE_WORD_MODEL_PATH", raising=False)
    monkeypatch.delenv("ASSISTANT_AUTO_LISTEN", raising=False)
    root = MagicMock()

    with (
        patch.object(DesktopAssistantApp, "_build_ui"),
        patch("main.tk.StringVar"),
        patch("main.WakeWordDetector") as detector,
        patch("main.BackendAssistantClient"),
        patch("main.DesktopVoiceListener"),
    ):
        app = DesktopAssistantApp(root)

    detector.assert_called_once_with(
        wake_word="Hey ARC",
        custom_model_path=str(Path(__file__).resolve().parents[1] / "models" / "hey_arc.onnx"),
        threshold=0.5,
    )
    root.after.assert_called_once_with(500, app._start_listening)


def test_muted_app_does_not_claim_to_listen_and_unmute_starts_listener():
    app = DesktopAssistantApp.__new__(DesktopAssistantApp)
    app.settings = AssistantSettings(muted=True)
    app.listener = MagicMock()
    app.listener.is_running = False
    app.root = MagicMock()
    app.mute_btn = MagicMock()
    app._update_status = MagicMock()
    app._append_log = MagicMock()

    app._start_listening()

    app._update_status.assert_called_once_with("paused", "Paused (Microphone Muted)")
    app.listener.start.assert_not_called()

    with patch.object(AssistantSettings, "save"):
        app._toggle_mute()

    assert app.settings.muted is False
    app.listener.set_muted.assert_called_once_with(False)
    app.listener.start.assert_called_once()


def test_wake_word_detector_requires_load_before_predict():
    detector = WakeWordDetector(wake_word="hey_jarvis", threshold=0.5)
    frame = np.zeros(WakeWordDetector.FRAME_SAMPLES, dtype=np.int16)
    with pytest.raises(WakeWordError):
        detector.process_frame(frame)


def test_wake_word_detector_thresholds_scores_locally():
    detector = WakeWordDetector(wake_word="hey_jarvis", threshold=0.5)
    mock_model = MagicMock()
    mock_model.predict.side_effect = [
        {"hey_jarvis": 0.12},
        {"hey_jarvis": 0.87},
    ]
    detector._model = mock_model

    frame = np.zeros(WakeWordDetector.FRAME_SAMPLES, dtype=np.int16)
    assert detector.process_frame(frame) == (False, 0.12)
    assert detector.process_frame(frame) == (True, 0.87)


def test_pcm_frames_converted_to_valid_wav_and_sent_to_backend():
    frames = [np.ones(1280, dtype=np.int16) * 500]
    wav_bytes = pcm_frames_to_wav_bytes(frames, sample_rate=16000)
    assert wav_bytes[:4] == b"RIFF"

    client = BackendAssistantClient("http://127.0.0.1:8000/api")
    stt_resp = MagicMock(status_code=200)
    stt_resp.json.return_value = {"text": "What are the hostel rules?", "language": "en"}

    chat_resp = MagicMock(status_code=200)
    chat_resp.json.return_value = {
        "conversationId": "guest-123",
        "reply": "Hostels provide Wi-Fi and 24/7 security.",
        "language": "en",
        "sources": [],
    }

    stt_resp_2 = MagicMock(status_code=200)
    stt_resp_2.json.return_value = {"text": "What about its hostel fee?", "language": "en"}

    chat_resp_2 = MagicMock(status_code=200)
    chat_resp_2.json.return_value = {
        "conversationId": "guest-123",
        "reply": "Hostel fees vary by room type.",
        "language": "en",
        "sources": [],
    }

    with patch(
        "voice_listener.requests.post",
        side_effect=[stt_resp, chat_resp, stt_resp_2, chat_resp_2],
    ) as mock_post:
        result = client.transcribe_and_ask(wav_bytes, preferred_language="en")
        follow_up = client.transcribe_and_ask(wav_bytes, preferred_language="en")

    assert mock_post.call_count == 4
    assert result["transcript"] == "What are the hostel rules?"
    assert "Wi-Fi" in result["reply"]
    assert follow_up["transcript"] == "What about its hostel fee?"
    assert mock_post.call_args_list[1].kwargs["json"]["conversationId"] is None
    assert mock_post.call_args_list[3].kwargs["json"]["conversationId"] == "guest-123"


def test_desktop_settings_round_trip(tmp_path):
    path = tmp_path / "settings.json"
    settings = AssistantSettings(
        wake_word_threshold=0.65,
        microphone_device="7",
        preferred_language="kn",
        automatic_listening=False,
    )
    settings.save(path)
    loaded = AssistantSettings.load(path)
    assert loaded.wake_word_threshold == 0.65
    assert loaded.microphone_device == "7"
    assert loaded.preferred_language == "kn"
    assert loaded.automatic_listening is False


def test_desktop_auth_validates_saved_token(tmp_path):
    token_path = tmp_path / "desktop_auth.json"
    token_path.write_text('{"accessToken":"saved-token"}', encoding="utf-8")
    auth = DesktopAuthenticationService("http://127.0.0.1:8000/api", token_path)
    response = MagicMock(status_code=200)
    response.json.return_value = {"id": "u1", "fullName": "Signed User"}
    with patch("backend.authentication_service.requests.get", return_value=response):
        user = auth.load_existing_session()
    assert user["fullName"] == "Signed User"
    assert auth.access_token == "saved-token"


def test_desktop_auth_keeps_token_during_network_error(tmp_path):
    token_path = tmp_path / "desktop_auth.json"
    token_path.write_text('{"accessToken":"saved-token"}', encoding="utf-8")
    auth = DesktopAuthenticationService("http://127.0.0.1:8000/api", token_path)
    with patch(
        "backend.authentication_service.requests.get",
        side_effect=requests.ConnectionError("offline"),
    ):
        assert auth.load_existing_session() is None
    assert auth.access_token == "saved-token"
    assert token_path.exists()


def test_desktop_auth_clears_token_when_rejected(tmp_path):
    token_path = tmp_path / "desktop_auth.json"
    token_path.write_text('{"accessToken":"expired-token"}', encoding="utf-8")
    auth = DesktopAuthenticationService("http://127.0.0.1:8000/api", token_path)
    response = MagicMock(status_code=401)
    with patch("backend.authentication_service.requests.get", return_value=response):
        assert auth.load_existing_session() is None
    assert auth.access_token is None
    assert not token_path.exists()


def test_desktop_auth_saves_local_refresh_token(tmp_path):
    token_path = tmp_path / "desktop_auth.json"
    auth = DesktopAuthenticationService("http://127.0.0.1:8000/api", token_path)
    response = MagicMock(status_code=200)
    response.json.return_value = {
        "accessToken": "access-token",
        "refreshToken": "refresh-token",
        "user": {"id": "u1", "fullName": "Signed User"},
    }

    with patch("backend.authentication_service.requests.post", return_value=response):
        user = auth.login("signed@example.com", "password")

    saved = json.loads(token_path.read_text(encoding="utf-8"))
    assert user["fullName"] == "Signed User"
    assert saved["accessToken"] == "access-token"
    assert saved["refreshToken"] == "refresh-token"


def test_desktop_auth_refreshes_expired_local_token(tmp_path):
    token_path = tmp_path / "desktop_auth.json"
    token_path.write_text(
        json.dumps({"accessToken": "expired-token", "refreshToken": "refresh-token"}),
        encoding="utf-8",
    )
    auth = DesktopAuthenticationService("http://127.0.0.1:8000/api", token_path)
    rejected = MagicMock(status_code=401)
    refreshed = MagicMock(status_code=200)
    refreshed.json.return_value = {
        "accessToken": "fresh-token",
        "refreshToken": "rotated-refresh-token",
        "user": {"id": "u1", "fullName": "Signed User"},
    }
    valid = MagicMock(status_code=200)
    valid.json.return_value = {"id": "u1", "fullName": "Signed User"}

    with (
        patch(
            "backend.authentication_service.requests.get",
            side_effect=[rejected, valid],
        ),
        patch("backend.authentication_service.requests.post", return_value=refreshed),
    ):
        user = auth.load_existing_session()

    assert user["fullName"] == "Signed User"
    assert auth.access_token == "fresh-token"
    assert auth.refresh_token == "rotated-refresh-token"


def test_guest_history_is_not_requested():
    history = HistoryService("http://127.0.0.1:8000/api", None)
    assert history.list_conversations() == []


def test_assistant_state_manager_accepts_phase_2_states():
    states = AssistantStateManager()
    state = states.set("listening", "Listening for Hey ARC")
    assert state.name == "listening"
    assert states.current.message == "Listening for Hey ARC"


def test_conversation_manager_preserves_active_conversation():
    conversation = ConversationManager()
    conversation.set_conversation_id("conversation-123")
    conversation.add_turn("user", "What is MCA?", "en")
    conversation.add_turn("assistant", "MCA is a postgraduate degree.", "en")
    assert conversation.conversation_id == "conversation-123"
    assert [turn.role for turn in conversation.turns] == ["user", "assistant"]


def test_hey_arc_model_resolution_is_explicit():
    root = Path("/tmp/campusai-desktop")
    resolved = Path(resolve_hey_arc_model(root, "Hey ARC"))
    assert resolved.name == "hey_arc.onnx"
    assert resolved.parent.name == "models"
    assert resolve_hey_arc_model(root, "Hey Jarvis") == ""


def test_training_status_does_not_claim_a_model(tmp_path):
    status = training_status(tmp_path)
    assert status["model_exists"] is False
    assert "pending" in describe_evaluation_status().lower()


def test_positive_dataset_split_is_reproducible():
    assert split_counts(20000) == (16000, 2000, 2000)
    assert split_counts(17, 0.8, 0.1) == (13, 1, 3)


def test_training_refuses_incomplete_dataset(tmp_path):
    (tmp_path / "data" / "training" / "positive" / "train").mkdir(parents=True)
    (tmp_path / "data" / "training" / "negative" / "train").mkdir(parents=True)
    with pytest.raises(SystemExit, match="datasets"):
        validate_dataset(tmp_path)


def test_activation_cooldown_and_mute():
    detector = MagicMock()
    listener = DesktopVoiceListener(
        detector=detector,
        client=MagicMock(),
        on_status=MagicMock(),
        on_result=MagicMock(),
        on_error=MagicMock(),
        get_language=lambda: "en",
        cooldown_seconds=2.0,
    )
    assert listener.accept_activation(now=100.0) is True
    assert listener.accept_activation(now=101.0) is False
    listener.set_muted(True)
    assert listener.accept_activation(now=103.0) is False
    listener.set_muted(False)
    assert listener.accept_activation(now=103.0) is True


def test_question_recorder_returns_none_for_silence():
    audio_queue = queue.Queue()
    recorder = QuestionRecorder(
        sample_rate=16000,
        frame_seconds=0.08,
        max_seconds=0.16,
        silence_seconds=0.08,
    )
    silent = np.zeros(1280, dtype=np.int16)
    audio_queue.put(silent)
    audio_queue.put(silent)
    result = recorder.capture(
        audio_queue,
        __import__("threading").Event(),
        pcm_frames_to_wav_bytes,
    )
    assert result is None


def test_question_recorder_uses_configured_volume_and_timeout():
    recorder = QuestionRecorder(
        sample_rate=16000,
        frame_seconds=0.08,
        max_seconds=0.16,
        silence_seconds=0.08,
        input_volume=1.5,
    )
    assert recorder.input_volume == 1.5
    assert recorder.max_seconds == 0.16


def test_desktop_chat_retries_use_the_same_request_id():
    wav_bytes = pcm_frames_to_wav_bytes(
        [np.ones(1280, dtype=np.int16) * 500],
        sample_rate=16000,
    )
    client = BackendAssistantClient("http://127.0.0.1:8000/api")

    stt_response = MagicMock(status_code=200)
    stt_response.json.return_value = {"text": "What is MCA?", "language": "en"}
    retry_response = MagicMock(status_code=503, text="temporarily unavailable")
    retry_response.json.return_value = {}
    success_response = MagicMock(status_code=200)
    success_response.json.return_value = {
        "conversationId": "conversation-1",
        "reply": "MCA is a postgraduate degree.",
        "language": "en",
        "sources": [],
    }

    with (
        patch("voice_listener.requests.post", side_effect=[
            stt_response,
            retry_response,
            success_response,
        ]) as mock_post,
        patch("voice_listener.time.sleep"),
    ):
        result = client.transcribe_and_ask(wav_bytes)

    assert result["conversationId"] == "conversation-1"
    assert mock_post.call_count == 3
    first_chat_payload = mock_post.call_args_list[1].kwargs["json"]
    retry_chat_payload = mock_post.call_args_list[2].kwargs["json"]
    assert first_chat_payload["requestId"]
    assert retry_chat_payload["requestId"] == first_chat_payload["requestId"]


def test_phase_5_state_names_are_supported():
    states = AssistantStateManager()
    required = {
        "initializing",
        "ready",
        "listening",
        "wake_detected",
        "recording",
        "processing",
        "searching",
        "speaking",
        "error",
        "paused",
    }
    assert required.issubset(states.VALID_STATES)


def test_speech_output_applies_volume_and_speed():
    with patch("audio.speech_output.sys.platform", "win32"), patch(
        "audio.speech_output.subprocess.run"
    ) as run:
        speak_text_windows("CampusAI test", volume=0.75, speed=1.5)
    command = run.call_args.args[0]
    powershell = command[3]
    assert "$s.Volume = 75" in powershell
    assert "$s.Rate = 5" in powershell


def test_listener_accepts_speech_settings():
    listener = DesktopVoiceListener(
        detector=MagicMock(),
        client=MagicMock(),
        on_status=MagicMock(),
        on_result=MagicMock(),
        on_error=MagicMock(),
        get_language=lambda: "en",
    )
    listener.set_speech_settings(volume=0.8, speed=1.25)
    assert listener.speech_volume == 0.8
    assert listener.speech_speed == 1.25


def test_settings_clamps_invalid_values_and_never_enables_raw_audio(tmp_path):
    settings = AssistantSettings(
        wake_word_threshold=9.0,
        input_volume=-4.0,
        speech_volume=8.0,
        speech_speed=-1.0,
        preferred_language="invalid",
        privacy_store_raw_audio=True,
        microphone_device=" ",
    )
    settings.save(tmp_path / "settings.json")
    loaded = AssistantSettings.load(tmp_path / "settings.json")
    assert loaded.wake_word_threshold == 0.95
    assert loaded.input_volume == 0.0
    assert loaded.speech_volume == 1.0
    assert loaded.speech_speed == 0.5
    assert loaded.preferred_language == "auto"
    assert loaded.privacy_store_raw_audio is False
    assert loaded.microphone_device is None


def test_settings_loads_environment_speech_defaults(monkeypatch, tmp_path):
    monkeypatch.setenv("ASSISTANT_PREFERRED_LANGUAGE", "kn")
    monkeypatch.setenv("ASSISTANT_INPUT_VOLUME", "1.25")
    monkeypatch.setenv("ASSISTANT_SPEECH_VOLUME", "0.65")
    monkeypatch.setenv("ASSISTANT_SPEECH_SPEED", "1.20")
    settings = AssistantSettings.load(tmp_path / "missing.json")
    assert settings.preferred_language == "kn"
    assert settings.input_volume == 1.25
    assert settings.speech_volume == 0.65
    assert settings.speech_speed == 1.20


def test_settings_file_is_valid_after_round_trip(tmp_path):
    path = tmp_path / "settings.json"
    settings = AssistantSettings(
        wake_word_enabled=False,
        wake_word_threshold=0.7,
        preferred_language="hi",
        automatic_listening=False,
        online_research_enabled=False,
    )
    settings.save(path)
    loaded = AssistantSettings.load(path)
    assert loaded.wake_word_enabled is False
    assert loaded.wake_word_threshold == 0.7
    assert loaded.preferred_language == "hi"
    assert loaded.automatic_listening is False
    assert loaded.online_research_enabled is False
