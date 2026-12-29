#!/usr/bin/env bash
set -euo pipefail

# Smoke test: 1000 clips, 2000 steps, separate output folder (output_smoke/), then delete output.
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
# shellcheck disable=SC1091
source "${VENV_DIR:-$HOME/.venvs/hey_arc}/bin/activate"

RESOLVED_CFG="hey_arc_smoke_resolved.yml"
python -c "
import yaml
cfg = yaml.safe_load(open('hey_arc_smoke.yml'))
assert all('hey ark' not in p.lower() for p in cfg['custom_negative_phrases'])
cfg['custom_negative_phrases'] = cfg['custom_negative_phrases'] * 20
yaml.safe_dump(cfg, open('$RESOLVED_CFG', 'w'), sort_keys=False)
print('Wrote $RESOLVED_CFG with', len(cfg['custom_negative_phrases']), 'custom negative entries')
"

echo "=== Smoke test 1/3: --generate_clips ==="
python openWakeWord/openwakeword/train.py --training_config "$RESOLVED_CFG" --generate_clips

echo "=== Smoke test 2/3: --augment_clips ==="
python openWakeWord/openwakeword/train.py --training_config "$RESOLVED_CFG" --augment_clips

echo "=== Smoke test 3/3: --train_model ==="
python openWakeWord/openwakeword/train.py --training_config "$RESOLVED_CFG" --train_model

test -f "output_smoke/hey_arc.onnx"
ls -lh "output_smoke/hey_arc.onnx"
echo "Smoke test PASSED. Cleaning up output_smoke/ and $RESOLVED_CFG ..."
rm -rf output_smoke "$RESOLVED_CFG"
du -sh . 2>/dev/null || true
