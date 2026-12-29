#!/usr/bin/env bash
set -euo pipefail
source "${VENV_DIR:-$HOME/.venvs/hey_arc}/bin/activate"
pip install --no-cache-dir "setuptools<81" "pyarrow<21"
python -c "
import numpy, torch, torchaudio, onnx, openwakeword, webrtcvad, espeak_phonemizer, datasets, soundfile, scipy
print('OK numpy:', numpy.__version__)
print('OK torch:', torch.__version__, 'cuda:', torch.cuda.is_available())
print('OK torchaudio:', torchaudio.__version__)
print('OK onnx:', onnx.__version__)
"
