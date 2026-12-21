"""Compatibility wrapper for the modular wake_word package."""

from wake_word.detector import WakeWordDetector, WakeWordError


__all__ = ["WakeWordDetector", "WakeWordError"]
