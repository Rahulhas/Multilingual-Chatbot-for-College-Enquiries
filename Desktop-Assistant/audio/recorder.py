import queue
from typing import Optional

import numpy as np


class QuestionRecorder:
    def __init__(
        self,
        sample_rate: int = 16000,
        frame_seconds: float = 0.08,
        max_seconds: float = 10.0,
        silence_seconds: float = 1.4,
        rms_threshold: float = 350.0,
        input_volume: float = 1.0,
    ) -> None:
        self.sample_rate = sample_rate
        self.frame_seconds = frame_seconds
        self.max_seconds = max_seconds
        self.silence_seconds = silence_seconds
        self.rms_threshold = rms_threshold
        self.input_volume = max(0.0, min(2.0, input_volume))

    def capture(
        self,
        audio_queue: "queue.Queue[np.ndarray]",
        should_stop,
        pcm_to_wav,
    ) -> Optional[bytes]:
        recorded: list[np.ndarray] = []
        silent_frames = 0
        max_frames = int(self.max_seconds / self.frame_seconds)
        silence_limit = int(self.silence_seconds / self.frame_seconds)
        speech_started = False

        for _ in range(max_frames):
            if should_stop.is_set():
                return None
            try:
                frame = audio_queue.get(timeout=0.3)
            except queue.Empty:
                continue

            adjusted = np.clip(frame.astype(np.float32) * self.input_volume, -32768, 32767).astype(np.int16)
            recorded.append(adjusted)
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
        return pcm_to_wav(recorded, self.sample_rate)
