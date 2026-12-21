# Phase 3 - Genuine Hey Arc Wake-Word Training

## Status

The repository does not include and must not claim a trained Hey Arc model. The training pipeline is complete, but a genuine ONNX model remains pending Piper voice models, negative audio resources, and independent execution.

## Positive Data

Generate diverse positive samples using `prepare_dataset.py`:

```powershell
cd Desktop-Assistant
.\.venv\Scripts\python.exe scripts\prepare_dataset.py `
  --piper piper `
  --piper-model C:\Models\en_US-voice.onnx `
  --count 20000 `
  --seed 2026
```

The script creates 80% train, 10% validation, and 10% test WAV data and writes `data/training/positive/manifest.json`. It varies phrases, length/speed, and supports multiple Piper voice models across separate runs.

## Negative Data

Populate the following directories with authorized content:

- `data/training/negative/train`
- `data/training/negative/validation`
- `data/training/negative/test`

Include normal conversation, music, room noise, environmental noise, and similar-sounding phrases. Use independent speakers/sources and no train/test overlap.

## openWakeWord Training

Provide:

- Room impulse responses in `data/acoustics/rir/`
- Background speech/music/noise in `data/acoustics/background/`
- `data/acoustics/false_positive_validation.npy`
- `PIPER_HEY_ARC_MODEL` for openWakeWord synthetic clip generation

Then run:

```powershell
$env:PIPER_HEY_ARC_MODEL="C:\Models\en_US-voice.onnx"
.\.venv\Scripts\python.exe scripts\train_hey_arc.py `
  --config config\hey_arc_training.json `
  --training-config config\openwakeword_hey_arc.yml
```

The script stages positive and negative files into openWakeWord directories, validates split and resource requirements, runs augmentation and training, exports ONNX, and marks the result `trained_unverified`.

## Independent Evaluation

```powershell
.\.venv\Scripts\python.exe scripts\evaluate_model.py `
  --model models\hey_arc.onnx `
  --threshold 0.5 `
  --thresholds 0.3,0.5,0.7
```

For false activations per hour, add an independently recorded continuous negative WAV:

```powershell
.\.venv\Scripts\python.exe scripts\evaluate_model.py `
  --model models\hey_arc.onnx `
  --continuous-negative-wav C:\Data\negative_continuous.wav
```

Evaluation writes real metrics to `data/evaluation/metrics.json` and hashes the ONNX file. The script does not fabricate false-activation-per-hour or speaker/noise metrics.

## Reproducibility

Keep the training config, random seed, positive manifest, negative source manifest, package versions, model SHA-256, and evaluation output together. Never overwrite test data with training or validation data.
