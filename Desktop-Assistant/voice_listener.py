import io
import logging
import queue
import subprocess
import sys
import threading
import wave
from typing import Callable, List, Optional
import numpy as np
import requests
from wake_word import WakeWordDetector, WakeWordError

logger = logging.getLogger(__name__)


class MicrophoneAccessError(Exception):
    """Raised when no microphone is found or OS permission is denied."""


class BackendAssistantClient:
    """Sends post-wake-word audio and chat requests to the FastAPI backend."""

    def __init__(self, base_url: str = "http://127.0.0.1:8000/api") -> None:
        self.base_url = base_url.rstrip("/")
        self.conversation_id: Optional[str] = None

    def transcribe_and_ask(self, wav_bytes: bytes, preferred_language: str = "auto") -> dict:
        if not wav_bytes:
            raise ValueError("Empty audio buffer cannot be transcribed.")

        stt_res = requests.post(
            f"{self.base_url}/voice/transcribe",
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

        chat_res = requests.post(
            f"{self.base_url}/chat",
            json={
                "message": transcript,
                "preferredLanguage": preferred_language,
                "conversationId": self.conversation_id,
            },
            timeout=60,
        )
        if chat_res.status_code != 200:
            raise RuntimeError(f"Chat API error ({chat_res.status_code}): {chat_res.text}")

        chat_data = chat_res.json()
        chat_data["transcript"] = transcript
        conversation_id = chat_data.get("conversationId")
        if conversation_id:
            self.conversation_id = conversation_id
        return chat_data


def pcm_frames_to_wav_bytes(frames: List[np.ndarray], sample_rate: int = 16000) -> bytes:
    """Convert recorded int16 PCM numpy arrays into WAV bytes in memory."""
    audio = np.concatenate(frames).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio.tobytes())
    return buf.getvalue()


def speak_text_windows(text: str) -> None:
    """Speak reply using Windows built-in SAPI speech synthesizer."""
    clean = " ".join(text.replace("*", "").replace("#", "").replace("`", "").split())[:600]
    if not clean or sys.platform != "win32":
        return

    escaped = clean.replace("'", "''")
    ps_cmd = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.Speak('{escaped}')"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            timeout=30,
            check=False,
        )
    except Exception as exc:
        logger.warning("Local TTS playback failed: %s", exc)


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
    ) -> None:
        self.detector = detector
        self.client = client
        self.on_status = on_status
        self.on_result = on_result
        self.on_error = on_error
        self.get_language = get_language

        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    @staticmethod
    def verify_microphone() -> None:
        """Check that a microphone input device is accessible."""
        try:
            import sounddevice as sd

            devices = sd.query_devices()
            input_devices = [d for d in devices if d.get("max_input_channels", 0) > 0]
            if not input_devices:
                raise MicrophoneAccessError(
                    "No microphone input device was found. Please connect a microphone."
                )
            # Probe opening an input stream briefly to verify OS permission
            with sd.InputStream(
                samplerate=WakeWordDetector.SAMPLE_RATE,
                channels=1,
                dtype="int16",
                blocksize=WakeWordDetector.FRAME_SAMPLES,
            ):
                pass
        except MicrophoneAccessError:
            raise
        except Exception as exc:
            raise MicrophoneAccessError(
                f"Microphone permission denied or device busy: {exc}"
            ) from exc

    def start(self) -> None:
        if self.is_running:
            return
        self.verify_microphone()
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
        recorded: List[np.ndarray] = []
        silent_frames = 0
        max_frames = int(10.0 / 0.08)  # 10 seconds
        silence_limit = int(1.4 / 0.08)  # 1.4 seconds of silence
        speech_started = False

        for _ in range(max_frames):
            if self._stop_event.is_set():
                return None
            try:
                frame = audio_queue.get(timeout=0.3)
            except queue.Empty:
                continue

            recorded.append(frame.copy())
            rms = float(np.sqrt(np.mean(frame.astype(np.float32) ** 2)))
            if rms > 350.0:
                speech_started = True
                silent_frames = 0
            elif speech_started:
                silent_frames += 1
                if silent_frames >= silence_limit:
                    break

        if not recorded or not speech_started:
            return None
        return pcm_frames_to_wav_bytes(recorded, WakeWordDetector.SAMPLE_RATE)

    def _run_loop(self) -> None:
        import sounddevice as sd

        audio_queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=64)

        def audio_callback(indata, frames, time_info, status):
            if self._stop_event.is_set():
                return
            try:
                audio_queue.put_nowait(indata[:, 0].copy())
            except queue.Full:
                pass

        try:
            with sd.InputStream(
                samplerate=WakeWordDetector.SAMPLE_RATE,
                channels=1,
                dtype="int16",
                blocksize=WakeWordDetector.FRAME_SAMPLES,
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

                    self.on_status("recording", "Wake word detected — Speak your question...")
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
                        result = self.client.transcribe_and_ask(wav_bytes, preferred_language=lang)
                        self.on_result(result)
                        self.on_status("speaking", "Speaking response...")
                        speak_text_windows(result.get("reply", ""))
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
        except Exception as exc:
            self.on_error(f"Audio stream error: {exc}")
            self.on_status("stopped", "Stopped (Audio Error)")
