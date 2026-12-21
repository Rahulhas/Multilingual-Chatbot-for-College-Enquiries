from typing import Optional


class MicrophoneAccessError(Exception):
    pass


def list_input_devices() -> list:
    try:
        import sounddevice as sd

        return [
            {"index": index, "name": device.get("name", "Microphone")}
            for index, device in enumerate(sd.query_devices())
            if device.get("max_input_channels", 0) > 0
        ]
    except Exception as exc:
        raise MicrophoneAccessError(f"Could not query microphone devices: {exc}") from exc


def verify_microphone(device: Optional[str] = None, sample_rate: int = 16000, blocksize: int = 1280) -> None:
    try:
        import sounddevice as sd

        if not list_input_devices():
            raise MicrophoneAccessError(
                "No microphone input device was found. Please connect a microphone."
            )
        with sd.InputStream(
            samplerate=sample_rate,
            channels=1,
            dtype="int16",
            blocksize=blocksize,
            device=device,
        ):
            pass
    except MicrophoneAccessError:
        raise
    except Exception as exc:
        raise MicrophoneAccessError(
            f"Microphone permission denied or device busy: {exc}"
        ) from exc
