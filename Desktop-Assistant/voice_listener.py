import logging
import queue
import threading
import time
import uuid
from typing import Callable, List, Optional
import numpy as np
import requests
from wake_word import WakeWordDetector, WakeWordError
from audio.microphone import MicrophoneAccessError, verify_microphone
from audio.audio_utils import pcm_frames_to_wav_bytes as modular_pcm_frames_to_wav_bytes
from audio.recorder import QuestionRecorder
from audio.speech_output import speak_text_windows as modular_speak_text_windows

logger = logging.getLogger(__name__)


class BackendAssistantClient:
    """Sends post-wake-word audio and chat requests to the FastAPI backend."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000/api",
        access_token: Optional[str] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.conversation_id: Optional[str] = None
        self.access_token = access_token

    def set_access_token(self, access_token: Optional[str]) -> None:
        self.access_token = access_token

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.access_token}"} if self.access_token else {}

    def transcribe_and_ask(self, wav_bytes: bytes, preferred_language: str = "auto") -> dict:
        if not wav_bytes:
            raise ValueError("Empty audio buffer cannot be transcribed.")

        stt_res = requests.post(
            f"{self.base_url}/voice/transcribe",
            headers=self._headers(),
            files={"audio": ("question.wav", wav_bytes, "audio/wav")},
            data={"language": preferred_language},
            timeout=45,
        )
        if stt_res.status_code != 200:
            detail = stt_res.json().get("detail", stt_res.text) if stt_res.headers.get("content-type", "").startswith("application/json") else stt_res.text
            raise RuntimeError(f"Speech-to-Text error ({stt_res.status_code}): {detail}")

        stt_data = stt_res.json()
        transcript = (stt_data.get("text") or "").strip()
        if not transcript:
            raise RuntimeError("Could not recognize any speech after the wake word.")

        request_id = uuid.uuid4().hex
        payload = {
            "message": transcript,
            "preferredLanguage": preferred_language,
            "conversationId": self.conversation_id,
            "source": "desktop",
            "requestId": request_id,
        }
        chat_res = None
        retryable_statuses = {408, 429}
        for attempt in range(3):
            try:
                chat_res = requests.post(
                    f"{self.base_url}/chat",
                    headers=self._headers(),
                    json=payload,
                    timeout=60,
                )
                if chat_res.status_code == 200:
                    break
                if chat_res.status_code not in retryable_statuses and chat_res.status_code < 500:
                    raise RuntimeError(f"Chat API error ({chat_res.status_code}): {chat_res.text}")
            except requests.RequestException as exc:
                if attempt == 2:
                    raise RuntimeError(f"Chat API network error: {exc}") from exc
            if attempt < 2:
                time.sleep(0.25 * (attempt + 1))
        if chat_res is None or chat_res.status_code != 200:
            raise RuntimeError(
                f"Chat API error ({getattr(chat_res, 'status_code', 'network')}: "
                f"{getattr(chat_res, 'text', 'request retries exhausted')}"
            )

        chat_data = chat_res.json()
        chat_data["transcript"] = transcript
        conversation_id = chat_data.get("conversationId")
        if conversation_id:
            self.conversation_id = conversation_id
        return chat_data


def pcm_frames_to_wav_bytes(frames: List[np.ndarray], sample_rate: int = 16000) -> bytes:
    """Convert recorded int16 PCM numpy arrays into WAV bytes in memory."""
    return modular_pcm_frames_to_wav_bytes(frames, sample_rate)


def speak_text_windows(text: str, volume: float = 1.0, speed: float = 1.0) -> None:
    """Speak reply using Windows built-in SAPI speech synthesizer."""
    modular_speak_text_windows(text, volume=volume, speed=speed)


class DesktopVoiceListener:
    """
    Background voice assistant controller.
    Privacy rule: Audio frames are inspected strictly in memory for wake-word
    detection and discarded immediately; recording and network transmission begin
    ONLY after the wake word is detected.
    """

    def __init__(
        self,
        detector: WakeWordDetector,
        client: BackendAssistantClient,
        on_status: Callable[[str, str], None],
        on_result: Callable[[dict], None],
        on_error: Callable[[str], None],
        get_language: Callable[[], str],
        microphone_device: Optional[str] = None,
        cooldown_seconds: float = 2.0,
        input_volume: float = 1.0,
        max_record_seconds: float = 10.0,
        silence_seconds: float = 1.4,
        speech_volume: float = 1.0,
        speech_speed: float = 1.0,
    ) -> None:
        self.detector = detector
        self.client = client
        self.on_status = on_status
        self.on_result = on_result
        self.on_error = on_error
        self.get_language = get_language
        self.microphone_device = microphone_device
        self.cooldown_seconds = cooldown_seconds
        self.input_volume = input_volume
        self.max_record_seconds = max_record_seconds
        self.silence_seconds = silence_seconds
        self.speech_volume = speech_volume
        self.speech_speed = speech_speed
        self._last_activation = 0.0
        self._muted = False

        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def set_muted(self, muted: bool) -> None:
        self._muted = bool(muted)

    def set_microphone_device(self, device: Optional[str]) -> None:
        self.microphone_device = device

    def set_input_volume(self, volume: float) -> None:
        self.input_volume = max(0.0, min(2.0, float(volume)))

    def set_speech_settings(self, volume: float, speed: float) -> None:
        self.speech_volume = max(0.0, min(1.0, float(volume)))
        self.speech_speed = max(0.5, min(2.0, float(speed)))

    def accept_activation(self, now: Optional[float] = None) -> bool:
        current = time.monotonic() if now is None else now
        if self._muted:
            return False
        if current - self._last_activation < self.cooldown_seconds:
            return False
        self._last_activation = current
        return True

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    @staticmethod
    def verify_microphone(device: Optional[str] = None) -> None:
        """Check that a microphone input device is accessible."""
        verify_microphone(
            device=device,
            sample_rate=WakeWordDetector.SAMPLE_RATE,
            blocksize=WakeWordDetector.FRAME_SAMPLES,
        )

    def start(self) -> None:
        if self.is_running:
            return
        self.verify_microphone(self.microphone_device)
        self.detector.load()
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.5)
        self._thread = None
        self.on_status("stopped", "Stopped (Microphone Off)")

    def _capture_question_audio(self, audio_queue: "queue.Queue[np.ndarray]") -> Optional[bytes]:
        """Record spoken query AFTER wake word until silence (~1.4s) or 10s max."""
        recorder = QuestionRecorder(
            sample_rate=WakeWordDetector.SAMPLE_RATE,
            frame_seconds=0.08,
            max_seconds=self.max_record_seconds,
            silence_seconds=self.silence_seconds,
            input_volume=self.input_volume,
        )
        return recorder.capture(
            audio_queue,
            self._stop_event,
            pcm_frames_to_wav_bytes,
        )

    def _run_loop(self) -> None:
        import sounddevice as sd

        audio_queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=64)

        def audio_callback(indata, frames, time_info, status):
            if self._stop_event.is_set() or self._muted:
                return
            try:
                audio_queue.put_nowait(indata[:, 0].copy())
            except queue.Full:
                pass

        retry_delay = 1.0
        while not self._stop_event.is_set():
            try:
                with sd.InputStream(
                    samplerate=WakeWordDetector.SAMPLE_RATE,
                    channels=1,
                    dtype="int16",
                    blocksize=WakeWordDetector.FRAME_SAMPLES,
                    device=self.microphone_device,
                    callback=audio_callback,
                ):
                    self.on_status(
                        "listening",
                        f'Listening for "{self.detector.wake_word}"...',
                    )

                    while not self._stop_event.is_set():
                        try:
                            frame = audio_queue.get(timeout=0.25)
                        except queue.Empty:
                            continue

                        # Strictly local wake-word check; frame is never saved or transmitted
                        detected, _score = self.detector.process_frame(frame)
                        if not detected:
                            continue
                        if not self.accept_activation():
                            continue

                        self.on_status("wake_detected", "Wake word detected — Get ready...")
                        self.on_status("recording", "Speak your question...")
                        wav_bytes = self._capture_question_audio(audio_queue)
                        self.detector.reset()

                        if not wav_bytes:
                            self.on_status(
                                "listening",
                                f'No question heard. Listening for "{self.detector.wake_word}"...',
                            )
                            continue

                        self.on_status("processing", "Transcribing & searching college sources...")
                        try:
                            lang = self.get_language()
                            self.on_status("searching", "Searching existing knowledge sources...")
                            result = self.client.transcribe_and_ask(wav_bytes, preferred_language=lang)
                            self.on_result(result)
                            self.on_status("speaking", "Speaking response...")
                            speak_text_windows(
                                result.get("reply", ""),
                                volume=self.speech_volume,
                                speed=self.speech_speed,
                            )
                        except Exception as exc:
                            self.on_error(str(exc))

                        # Drain stale frames while speaking/processing
                        while not audio_queue.empty():
                            try:
                                audio_queue.get_nowait()
                            except queue.Empty:
                                break

                        if not self._stop_event.is_set():
                            self.on_status(
                                "listening",
                                f'Listening for "{self.detector.wake_word}"...',
                            )
                retry_delay = 1.0
            except Exception as exc:
                if self._stop_event.is_set():
                    break
                self.on_error(f"Audio stream error: {exc}")
                self.on_status("paused", f"Microphone unavailable; retrying in {retry_delay:.1f}s...")
                self._stop_event.wait(retry_delay)
                retry_delay = min(10.0, retry_delay * 2.0)
