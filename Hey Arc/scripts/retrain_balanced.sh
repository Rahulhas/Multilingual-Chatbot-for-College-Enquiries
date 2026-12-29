#!/usr/bin/env bash
set -euo pipefail

# Retrain using the already-computed .npy features with a balanced max_negative_weight (200)
# instead of 1500 (which escalated to 3000/6000 and crushed positive scores to ~0.003).
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
# shellcheck disable=SC1091
source "${VENV_DIR:-$HOME/.venvs/hey_arc}/bin/activate"

if [ -f "hey_arc.onnx" ] && [ ! -f "hey_arc_v1.onnx" ]; then
  cp "hey_arc.onnx" "hey_arc_v1.onnx"
  echo "Backed up previous model to hey_arc_v1.onnx"
fi

BAL_CFG="hey_arc_balanced.yml"
python -c "
import yaml
cfg = yaml.safe_load(open('hey_arc_resolved.yml'))
cfg['max_negative_weight'] = 200
cfg['target_false_positives_per_hour'] = 1.0
yaml.safe_dump(cfg, open('$BAL_CFG', 'w'), sort_keys=False)
print('Wrote $BAL_CFG (max_negative_weight=200, target_fp_per_hr=1.0, steps=', cfg['steps'], ')')
"

echo "=== Retraining (--train_model) ==="
python openWakeWord/openwakeword/train.py --training_config "$BAL_CFG" --train_model

test -f "output_hey_arc/hey_arc.onnx"
cp "output_hey_arc/hey_arc.onnx" "./hey_arc_v2.onnx"
ls -lh "./hey_arc_v1.onnx" "./hey_arc_v2.onnx"

echo "=== Comparing v1 vs v2 on 5000 pos / 5000 neg augmented test features ==="
python -c "
import numpy as np, onnxruntime as ort
pos = np.load('output_hey_arc/hey_arc/positive_features_test.npy').astype(np.float32)
neg = np.load('output_hey_arc/hey_arc/negative_features_test.npy').astype(np.float32)
for label in ['hey_arc_v1.onnx', 'hey_arc_v2.onnx']:
    s = ort.InferenceSession(label, providers=['CPUExecutionProvider'])
    inp = s.get_inputs()[0].name
    ps = np.array([float(s.run(None, {inp: x[None]})[0].squeeze()) for x in pos])
    ns = np.array([float(s.run(None, {inp: x[None]})[0].squeeze()) for x in neg])
    print(f'\n[{label}]')
    print('  pos median:', round(float(np.median(ps)), 4), '| >=0.5:', f'{(ps>=0.5).mean()*100:.1f}%', '| >=0.3:', f'{(ps>=0.3).mean()*100:.1f}%', '| >=0.1:', f'{(ps>=0.1).mean()*100:.1f}%')
    print('  neg >=0.5:', f'{(ns>=0.5).mean()*100:.2f}%', '| >=0.3:', f'{(ns>=0.3).mean()*100:.2f}%', '| >=0.1:', f'{(ns>=0.1).mean()*100:.2f}%')
"
