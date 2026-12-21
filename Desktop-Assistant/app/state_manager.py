from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True)
class AssistantState:
    name: str
    message: str


class AssistantStateManager:
    """Thread-safe desktop assistant state for UI and controller updates."""

    VALID_STATES = {
        "initializing",
        "ready",
        "stopped",
        "listening",
        "wake_detected",
        "recording",
        "processing",
        "searching",
        "speaking",
        "error",
        "paused",
    }

    def __init__(self) -> None:
        self._state = AssistantState("initializing", "Initializing...")
        self._lock = Lock()

    @property
    def current(self) -> AssistantState:
        with self._lock:
            return self._state

    def set(self, name: str, message: str = "") -> AssistantState:
        if name not in self.VALID_STATES:
            raise ValueError(f"Unknown assistant state: {name}")
        with self._lock:
            self._state = AssistantState(name, message)
        return self._state
