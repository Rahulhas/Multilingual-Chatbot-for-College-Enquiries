#!/usr/bin/env bash
set -euo pipefail

# Run Stage 3/3 (--train_model) using already-verified feature .npy files.
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
# shellcheck disable=SC1091
source "${VENV_DIR:-$HOME/.venvs/hey_arc}/bin/activate"

RESOLVED_CFG="hey_arc_resolved.yml"
if [ ! -f "$RESOLVED_CFG" ]; then
  python -c "
import yaml
cfg = yaml.safe_load(open('hey_arc.yml'))
assert all('hey ark' not in p.lower() for p in cfg['custom_negative_phrases'])
cfg['custom_negative_phrases'] = cfg['custom_negative_phrases'] * 300
yaml.safe_dump(cfg, open('$RESOLVED_CFG', 'w'), sort_keys=False)
"
fi

echo "=== Stage 3/3: --train_model ==="
python openWakeWord/openwakeword/train.py --training_config "$RESOLVED_CFG" --train_model

test -f "output_hey_arc/hey_arc.onnx"
cp "output_hey_arc/hey_arc.onnx" "./hey_arc.onnx"
ls -lh "./hey_arc.onnx"
du -sh . data output_hey_arc 2>/dev/null || true
echo "Training complete! Model saved to ./hey_arc.onnx"
