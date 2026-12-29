#!/usr/bin/env bash
set -euo pipefail

# Resume negative generation in OOM-safe chunks, then run augment/verify/cleanup/train.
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

echo "=== Generating remaining negative clips in OOM-safe chunks (2000/proc, batch=8) ==="
python scripts/gen_negatives_chunked.py --config "$RESOLVED_CFG" --chunk-size 2000 --batch-size 8

echo "=== Running 06_train.sh (will skip generation, run augment -> verify -> delete WAVs -> train) ==="
bash scripts/06_train.sh
