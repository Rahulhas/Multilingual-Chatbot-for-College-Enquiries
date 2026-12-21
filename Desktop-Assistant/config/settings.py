import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional


DESKTOP_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SETTINGS_PATH = DESKTOP_DIR / "data" / "settings.json"


@dataclass
class AssistantSettings:
    wake_word_enabled: bool = True
    muted: bool = False
    wake_word_threshold: float = 0.5
    microphone_device: Optional[str] = None
    input_volume: float = 1.0
    speech_volume: float = 1.0
    speech_speed: float = 1.0
    preferred_language: str = "auto"
    automatic_listening: bool = True
    startup_with_system: bool = False
    online_research_enabled: bool = True
    privacy_store_transcripts: bool = True
    privacy_store_raw_audio: bool = False

    def save(self, path: Path = DEFAULT_SETTINGS_PATH) -> None:
        self.validate()
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = path.with_suffix(path.suffix + ".tmp")
        temporary_path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        temporary_path.replace(path)

    def validate(self) -> None:
        self.wake_word_threshold = max(0.1, min(0.95, float(self.wake_word_threshold)))
        self.input_volume = max(0.0, min(2.0, float(self.input_volume)))
        self.speech_volume = max(0.0, min(1.0, float(self.speech_volume)))
        self.speech_speed = max(0.5, min(2.0, float(self.speech_speed)))
        if self.preferred_language not in {"auto", "en", "hi", "kn"}:
            self.preferred_language = "auto"
        if self.microphone_device is not None:
            self.microphone_device = str(self.microphone_device).strip() or None
        self.privacy_store_raw_audio = False

    @classmethod
    def load(cls, path: Path = DEFAULT_SETTINGS_PATH) -> "AssistantSettings":
        if not path.exists():
            return cls(
                wake_word_enabled=os.getenv("ASSISTANT_AUTO_LISTEN", "true").lower()
                in {"1", "true", "yes", "on"},
                wake_word_threshold=float(os.getenv("WAKE_WORD_THRESHOLD", "0.5")),
                preferred_language=os.getenv("ASSISTANT_PREFERRED_LANGUAGE", "auto"),
                input_volume=float(os.getenv("ASSISTANT_INPUT_VOLUME", "1.0")),
                speech_volume=float(os.getenv("ASSISTANT_SPEECH_VOLUME", "1.0")),
                speech_speed=float(os.getenv("ASSISTANT_SPEECH_SPEED", "1.0")),
            )
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            allowed = {key: data[key] for key in cls.__annotations__ if key in data}
            settings = cls(**allowed)
            settings.validate()
            return settings
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return cls()
