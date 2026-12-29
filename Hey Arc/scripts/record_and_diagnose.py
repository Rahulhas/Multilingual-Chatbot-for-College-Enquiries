#!/usr/bin/env python3
"""Record 4 seconds from the Windows mic into debug_mic.wav and score it with
HeyArcDetector so we can verify whether the issue is audio capture or model mismatch.
"""

import time
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

from listen_windows import HeyArcDetector, DEFAULT_MODELS_DIR, ROOT

OUT = ROOT / "debug_mic.wav"
SR = 16000
SECS = 4.0

print(f"Device: {sd.query_devices(sd.default.device[0])['name']}")
print("Recording 4 seconds starting in 1 second... Say 'Hey Arc' clearly twice!")
time.sleep(1.0)
print(">>> RECORDING NOW <<<")
audio = sd.rec(int(SR * SECS), samplerate=SR, channels=1, dtype="int16")
sd.wait()
print("<<< DONE >>>")

pcm = audio[:, 0]
with wave.open(str(OUT), "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())

rms = float(np.sqrt(np.mean(pcm.astype(np.float32) ** 2)))
print(f"Saved {OUT.name}: len={len(pcm)/SR:.2f}s, min={pcm.min()}, max={pcm.max()}, rms={rms:.1f}")

for name in ["hey_arc_v1.onnx", "hey_arc_v2.onnx"]:
    mp = ROOT / name
    if not mp.exists():
        continue
    det = HeyArcDetector(mp, DEFAULT_MODELS_DIR / "melspectrogram.onnx", DEFAULT_MODELS_DIR / "embedding_model.onnx")
    scores = []
    for i in range(0, len(pcm) - 1280 + 1, 1280):
        scores.append(det.predict(pcm[i : i + 1280]))
    scores = np.array(scores)
    top5 = np.round(np.sort(scores)[-5:][::-1], 4)
    print(f"  [{name}] max={scores.max():.4f}, top5={top5}")
