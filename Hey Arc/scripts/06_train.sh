#!/usr/bin/env bash
set -euo pipefail

# Full training run: --generate_clips, --augment_clips, feature check, WAV cleanup, --train_model.
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
# shellcheck disable=SC1091
source "${VENV_DIR:-$HOME/.venvs/hey_arc}/bin/activate"

KEEP_WAVS=0
if [ "${1:-}" = "--keep-wavs" ]; then
  KEEP_WAVS=1
fi

RESOLVED_CFG="hey_arc_resolved.yml"
python -c "
import yaml
cfg = yaml.safe_load(open('hey_arc.yml'))
assert all('hey ark' not in p.lower() for p in cfg['custom_negative_phrases'])
# Repeat 7 confusable negatives 300x each -> 2100 entries (~6.5% alongside ~30k auto-generated)
cfg['custom_negative_phrases'] = cfg['custom_negative_phrases'] * 300
yaml.safe_dump(cfg, open('$RESOLVED_CFG', 'w'), sort_keys=False)
print('Wrote $RESOLVED_CFG with', len(cfg['custom_negative_phrases']), 'custom negative entries')
"

echo "=== Stage 1/3: --generate_clips ==="
python openWakeWord/openwakeword/train.py --training_config "$RESOLVED_CFG" --generate_clips

echo "=== Stage 2/3: --augment_clips ==="
python openWakeWord/openwakeword/train.py --training_config "$RESOLVED_CFG" --augment_clips

echo "=== Verifying computed .npy features ==="
FEAT_DIR="output_hey_arc/hey_arc"
python -c "
import numpy as np, pathlib
feat_dir = pathlib.Path('$FEAT_DIR')
for name in ['positive_features_train.npy', 'negative_features_train.npy', 'positive_features_test.npy', 'negative_features_test.npy']:
    p = feat_dir / name
    assert p.exists(), f'Missing {p}'
    a = np.load(p, mmap_mode='r')
    assert a.shape[0] > 0 and np.isfinite(a[0]).all(), f'Invalid array in {p}'
    print(f'OK {name}: shape={a.shape}, dtype={a.dtype}, size={p.stat().st_size/1e6:.1f} MB')
"

if [ "$KEEP_WAVS" -eq 0 ]; then
  echo "=== Deleting generated WAV folders to stay low-storage ==="
  rm -rf "$FEAT_DIR/positive_train" "$FEAT_DIR/positive_test" \
         "$FEAT_DIR/negative_train" "$FEAT_DIR/negative_test"
fi

echo "=== Stage 3/3: --train_model ==="
python openWakeWord/openwakeword/train.py --training_config "$RESOLVED_CFG" --train_model

test -f "output_hey_arc/hey_arc.onnx"
cp "output_hey_arc/hey_arc.onnx" "./hey_arc.onnx"
ls -lh "./hey_arc.onnx"
du -sh . data output_hey_arc 2>/dev/null || true
echo "Training complete! Model saved to ./hey_arc.onnx"
