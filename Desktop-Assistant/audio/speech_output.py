import logging
import subprocess
import sys


logger = logging.getLogger(__name__)


def speak_text_windows(text: str, volume: float = 1.0, speed: float = 1.0) -> None:
    clean = " ".join(text.replace("*", "").replace("#", "").replace("`", "").split())[:600]
    if not clean or sys.platform != "win32":
        return
    escaped = clean.replace("'", "''")
    volume_percent = max(0, min(100, int(volume * 100)))
    rate = max(-10, min(10, int(round((speed - 1.0) * 10))))
    ps_cmd = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.Volume = {volume_percent}; "
        f"$s.Rate = {rate}; "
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


class SpeechOutputService:
    def speak(self, text: str, volume: float = 1.0, speed: float = 1.0) -> None:
        speak_text_windows(text, volume=volume, speed=speed)
