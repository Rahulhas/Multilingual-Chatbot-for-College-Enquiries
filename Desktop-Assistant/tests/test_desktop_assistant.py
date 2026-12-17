from unittest.mock import MagicMock, patch
import numpy as np
import pytest
from pathlib import Path
from main import DesktopAssistantApp
from voice_listener import BackendAssistantClient, pcm_frames_to_wav_bytes
from wake_word import WakeWordDetector, WakeWordError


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
