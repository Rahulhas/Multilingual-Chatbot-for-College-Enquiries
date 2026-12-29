#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
source "${VENV_DIR:-$HOME/.venvs/hey_arc}/bin/activate"
python -c "
from pathlib import Path
import numpy as np, soundfile as sf
from openwakeword.model import Model

oww = Model(wakeword_models=['hey_arc.onnx'], inference_framework='onnx')
print('Loaded models:', list(oww.models.keys()))
key = next(iter(oww.models.keys()))
pad = np.zeros(1280 * 10, dtype=np.int16)
lead = np.zeros(1280 * 6, dtype=np.int16)

wavs = sorted(Path('preview_hey_arc').glob('*.wav'))
maxes = []
for w in wavs:
    a, sr = sf.read(str(w), dtype='int16')
    assert sr == 16000
    stream = np.concatenate([lead, a, pad])
    oww.reset()
    scores = []
    for i in range(0, len(stream) - 1280 + 1, 1280):
        oww.predict(stream[i:i+1280])
        scores.append(float(oww.prediction_buffer[key][-1]))
    m = max(scores)
    maxes.append(m)
    print(f'  {w.name:8s} -> max={m:.4f}')

maxes = np.array(maxes)
print()
for t in [0.05, 0.1, 0.2, 0.3, 0.5]:
    print(f'  thr={t:.2f}: {(maxes >= t).sum():2d}/{len(maxes)} detected ({100*(maxes >= t).mean():.1f}%)')
"
