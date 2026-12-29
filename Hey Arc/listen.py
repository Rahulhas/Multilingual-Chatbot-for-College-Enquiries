#!/usr/bin/env python3
"""Real-time microphone wake-word listener for hey_arc.onnx (ONNX Runtime)."""

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pyaudio
from openwakeword.model import Model


def main() -> None:
    parser = argparse.ArgumentParser(description="Listen for 'Hey Arc' from the microphone.")
    parser.add_argument(
        "--model_path",
        type=str,
        default=str(Path(__file__).parent / "hey_arc.onnx"),
        help="Path to hey_arc.onnx model file",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="Detection score threshold (0.0 - 1.0)",
    )
    parser.add_argument(
        "--cooldown",
        type=float,
        default=1.5,
        help="Minimum seconds between repeated detections",
    )
    parser.add_argument(
        "--chunk_size",
        type=int,
        default=1280,
        help="Audio samples per prediction frame (1280 = 80 ms @ 16 kHz)",
    )
    parser.add_argument(
        "--device_index",
        type=int,
        default=None,
        help="Optional PyAudio input device index",
    )
    args = parser.parse_args()

    model_path = Path(args.model_path)
    if not model_path.exists():
        sys.exit(f"Model file not found: {model_path}")

    oww = Model(wakeword_models=[str(model_path)], inference_framework="onnx")
    model_key = next(iter(oww.models.keys()))

    pa = pyaudio.PyAudio()
    stream = pa.open(
        format=pyaudio.paInt16,
        channels=1,
        rate=16000,
        input=True,
        input_device_index=args.device_index,
        frames_per_buffer=args.chunk_size,
    )

    print(f"Listening with {model_path.name} (threshold={args.threshold:.2f}, Ctrl+C to stop)...")
    last_trigger = 0.0
    try:
        while True:
            pcm = stream.read(args.chunk_size, exception_on_overflow=False)
            audio = np.frombuffer(pcm, dtype=np.int16)
            oww.predict(audio)
            score = float(oww.prediction_buffer[model_key][-1])
            now = time.monotonic()
            if score >= args.threshold and (now - last_trigger) >= args.cooldown:
                last_trigger = now
                ts = time.strftime("%H:%M:%S")
                print(f"\n[{ts}] HEY ARC detected! (score={score:.3f})")
            else:
                print(f"\rscore={score:.3f}  ", end="", flush=True)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()


if __name__ == "__main__":
    main()
