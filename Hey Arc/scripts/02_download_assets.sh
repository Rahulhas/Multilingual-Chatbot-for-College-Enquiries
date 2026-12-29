#!/usr/bin/env bash
set -euo pipefail

# Download models, validation features, 1/4 ACAV100M features (HTTP Range),
# MIT RIRs, and <=2 GB streamed background audio (16 kHz mono WAV).
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
# shellcheck disable=SC1091
source "${VENV_DIR:-$HOME/.venvs/hey_arc}/bin/activate"

mkdir -p piper-sample-generator-master/models
mkdir -p openWakeWord/openwakeword/resources/models
mkdir -p data

echo "=== 1/5 Piper v1.0.0 en-us-libritts-high.pt ==="
PIPER_PT="piper-sample-generator-master/models/en-us-libritts-high.pt"
if [ ! -f "$PIPER_PT" ]; then
  curl -L --fail --retry 3 -o "$PIPER_PT" \
    "https://github.com/rhasspy/piper-sample-generator/releases/download/v1.0.0/en-us-libritts-high.pt"
fi
ls -lh "$PIPER_PT"

echo "=== 2/5 openWakeWord v0.5.1 ONNX feature models ==="
OWW_MODELS="openWakeWord/openwakeword/resources/models"
for f in melspectrogram.onnx embedding_model.onnx; do
  if [ ! -f "$OWW_MODELS/$f" ]; then
    curl -L --fail --retry 3 -o "$OWW_MODELS/$f" \
      "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/$f"
  fi
  ls -lh "$OWW_MODELS/$f"
done

echo "=== 3/5 validation_set_features.npy (full) ==="
VAL_NPY="data/validation_set_features.npy"
if [ ! -f "$VAL_NPY" ]; then
  curl -L --fail --retry 3 -o "$VAL_NPY" \
    "https://huggingface.co/datasets/davidscripka/openwakeword_features/resolve/main/validation_set_features.npy"
fi
python -c "import numpy as np; a=np.load('$VAL_NPY', mmap_mode='r'); print('validation_set_features:', a.shape, a.dtype)"

echo "=== 4/5 ACAV100M features (~4.3 GB, 25% evenly spaced blocks via HTTP Range) ==="
ACAV_NPY="data/openwakeword_features_ACAV100M_quarter.npy"
if [ ! -f "$ACAV_NPY" ]; then
  python scripts/fetch_acav_subset.py --output "$ACAV_NPY" --target-gb 4.3 --num-blocks 64
else
  python -c "import numpy as np; a=np.load('$ACAV_NPY', mmap_mode='r'); print('ACAV subset already exists:', a.shape, a.dtype)"
fi

echo "=== 5/5 MIT RIRs + <=2 GB streamed background audio (AudioSet + FMA) ==="
python scripts/fetch_bg_audio.py --data-dir data --max-gb 2.0

echo "=== Disk usage summary ==="
du -sh . data piper-sample-generator-master openWakeWord .venv 2>/dev/null || true
