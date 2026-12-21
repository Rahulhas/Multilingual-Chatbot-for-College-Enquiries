import io
import wave
from typing import Iterable

import numpy as np


def pcm_frames_to_wav_bytes(frames: Iterable[np.ndarray], sample_rate: int = 16000) -> bytes:
    audio = np.concatenate(list(frames)).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio.tobytes())
    return buf.getvalue()
