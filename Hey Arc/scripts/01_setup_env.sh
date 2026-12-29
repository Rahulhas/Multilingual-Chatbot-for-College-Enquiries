#!/usr/bin/env bash
set -euo pipefail

# Re-runnable environment setup for Linux / WSL2 (Ubuntu 22.04, Python 3.10)
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "=== System resources ==="
df -h "$ROOT_DIR"
free -h

echo "=== Installing system packages (espeak-ng, ffmpeg, portaudio, build tools) ==="
if ! command -v espeak-ng >/dev/null 2>&1 || ! command -v ffmpeg >/dev/null 2>&1 || ! command -v gcc >/dev/null 2>&1; then
  sudo apt-get update -y
  sudo apt-get install -y --no-install-recommends \
    python3.10 python3.10-venv python3.10-dev \
    espeak-ng ffmpeg portaudio19-dev build-essential curl git
else
  echo "System packages already installed, skipping apt-get."
fi

echo "=== Creating Python 3.10 venv (\$VENV_DIR) on native ext4 ==="
VENV_DIR="${VENV_DIR:-$HOME/.venvs/hey_arc}"
mkdir -p "$(dirname "$VENV_DIR")"
if [ ! -d "$VENV_DIR" ]; then
  python3.10 -m venv "$VENV_DIR"
fi
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"
python --version

echo "=== Upgrading pip (no cache) ==="
pip install --no-cache-dir --upgrade "pip<25" wheel "setuptools<81"

echo "=== Installing PyTorch 2.1.x + torchaudio 2.1.x (GPU if nvidia-smi present, else CPU) ==="
if command -v nvidia-smi >/dev/null 2>&1; then
  pip install --no-cache-dir "torch==2.1.2" "torchaudio==2.1.2"
else
  pip install --no-cache-dir "torch==2.1.2+cpu" "torchaudio==2.1.2+cpu" \
    --index-url https://download.pytorch.org/whl/cpu
fi

echo "=== Installing openWakeWord (editable, no cache) ==="
pip install --no-cache-dir -e ./openWakeWord

echo "=== Installing pinned requirements (numpy<2, no TensorFlow) ==="
pip install --no-cache-dir -r requirements.txt

echo "=== Verifying patches ==="
python scripts/03_apply_patches.py

echo "=== Sanity check imports ==="
python -c "
import numpy, torch, torchaudio, onnx, openwakeword, webrtcvad, espeak_phonemizer
print('numpy:', numpy.__version__)
print('torch:', torch.__version__, 'cuda:', torch.cuda.is_available())
print('torchaudio:', torchaudio.__version__)
print('onnx:', onnx.__version__)
"
echo "Done. Activate with: source $VENV_DIR/bin/activate"
