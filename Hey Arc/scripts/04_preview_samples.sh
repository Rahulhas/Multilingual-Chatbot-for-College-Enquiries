#!/usr/bin/env bash
set -euo pipefail

# Generate 20 "hey arc" preview clips and STOP so you can listen before full training.
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
# shellcheck disable=SC1091
source "${VENV_DIR:-$HOME/.venvs/hey_arc}/bin/activate"

OUT_DIR="preview_hey_arc"
rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR"

python piper-sample-generator-master/generate_samples.py "hey arc" \
  --max-samples 20 \
  --batch-size 4 \
  --noise-scales 0.98 \
  --noise-scale-ws 0.98 \
  --length-scales 0.75 1.0 1.25 \
  --output-dir "$OUT_DIR"

echo "Generated $(find "$OUT_DIR" -name '*.wav' | wc -l) preview clips in $OUT_DIR/"
echo "STOP here and listen to the clips before running scripts/05_smoke_test.sh or scripts/06_train.sh."
