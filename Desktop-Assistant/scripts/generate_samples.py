import random
import os
import uuid
import wave
from pathlib import Path
from typing import Iterable

from piper_tts.voice import PiperVoice


def generate_samples(
    text: str | list[str],
    max_samples: int,
    batch_size: int = 32,
    noise_scales=None,
    noise_scale_ws=None,
    length_scales=None,
    output_dir: str = "",
    auto_reduce_batch_size: bool = False,
    file_names: list[str] | None = None,
    **kwargs,
) -> int:
    """Piper-backed positive/adversarial clip generator compatible with openWakeWord."""
    if not output_dir:
        raise ValueError("output_dir is required.")
    model_override = kwargs.pop("piper_model", None) or os.getenv("PIPER_HEY_ARC_MODEL")
    if not model_override:
        raise ValueError(
            "Set --piper-model and provide PIPER_HEY_ARC_MODEL in the environment "
            "before openWakeWord clip generation."
        )

    voice = PiperVoice.load(str(model_override), use_cuda=False)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    phrases = [text] if isinstance(text, str) else list(text)
    lengths = length_scales or [0.75, 1.0, 1.25]
    names = file_names or [uuid.uuid4().hex + ".wav" for _ in range(max_samples)]

    generated = 0
    for index in range(max_samples):
        phrase = random.choice(phrases)
        length_scale = random.choice(lengths)
        wav_path = destination / names[index]
        try:
            with wave.open(str(wav_path), "wb") as wav_file:
                voice.synthesize_wav(
                    phrase,
                    wav_file,
                    length_scale=float(length_scale),
                )
            generated += 1
        except Exception:
            continue
    return generated
