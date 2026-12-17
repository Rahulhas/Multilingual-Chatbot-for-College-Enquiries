from pathlib import Path
from typing import Dict, Optional


class WakeWordError(Exception):
    """Raised when wake-word model loading or inference fails."""


class WakeWordDetector:
    """
    Local openWakeWord detector.
    Processes 16 kHz mono 80ms PCM frames strictly on-device without
    recording or transmitting audio prior to wake-word activation.
    """

    SAMPLE_RATE = 16000
    FRAME_SAMPLES = 1280  # 80ms at 16 kHz

    def __init__(
        self,
        wake_word: str = "hey_jarvis",
        custom_model_path: str = "",
        threshold: float = 0.5,
    ) -> None:
        self.wake_word = wake_word.strip() or "hey_jarvis"
        self.custom_model_path = custom_model_path.strip()
        self.threshold = threshold
        self._model = None

    def load(self) -> None:
        """Initialize the ONNX openWakeWord model locally."""
        try:
            import openwakeword
            from openwakeword.model import Model

            if self.custom_model_path:
                model_path = Path(self.custom_model_path)
                if not model_path.exists():
                    raise WakeWordError(f"Custom wake-word model not found: {model_path}")
                self._model = Model(
                    wakeword_models=[str(model_path)],
                    inference_framework="onnx",
                )
            else:
                try:
                    openwakeword.utils.download_models([self.wake_word])
                except Exception:
                    # Models may already be cached locally
                    pass
                self._model = Model(
                    wakeword_models=[self.wake_word],
                    inference_framework="onnx",
                )
        except WakeWordError:
            raise
        except Exception as exc:
            raise WakeWordError(f"Could not initialize openWakeWord: {exc}") from exc

    def reset(self) -> None:
        if self._model is not None and hasattr(self._model, "reset"):
            self._model.reset()

    def process_frame(self, pcm_int16) -> tuple[bool, float]:
        """
        Evaluate a single 80ms int16 frame locally.
        Returns (detected, max_score).
        """
        if self._model is None:
            raise WakeWordError("WakeWordDetector.load() must be called before processing audio.")

        scores: Dict[str, float] = self._model.predict(pcm_int16)
        if not scores:
            return False, 0.0

        top_score = float(max(scores.values()))
        return top_score >= self.threshold, top_score
