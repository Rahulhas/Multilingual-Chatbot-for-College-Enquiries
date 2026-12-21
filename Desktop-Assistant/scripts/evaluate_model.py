import argparse
import json
import time
import hashlib
from pathlib import Path

import numpy as np
from scipy.io import wavfile


def load_wav(path: Path) -> np.ndarray:
    rate, data = wavfile.read(path)
    if rate != 16000:
        raise ValueError(f"{path} has sample rate {rate}; expected 16000")
    if data.ndim > 1:
        data = data.mean(axis=1)
    return data.astype(np.int16)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate a trained Hey Arc openWakeWord ONNX model.")
    parser.add_argument("--model", default="models/hey_arc.onnx")
    parser.add_argument("--test-positive", default="data/training/positive/test")
    parser.add_argument("--test-negative", default="data/training/negative/test")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--output", default="data/evaluation/metrics.json")
    parser.add_argument("--thresholds", default="0.3,0.5,0.7")
    parser.add_argument("--continuous-negative-wav", default="")
    parser.add_argument("--continuous-negative-duration-hours", type=float, default=0.0)
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    model_path = root / args.model
    if not model_path.exists():
        raise SystemExit(f"ONNX model not found: {model_path}")

    from openwakeword.model import Model

    model = Model(wakeword_models=[str(model_path)], inference_framework="onnx")
    positive = list((root / args.test_positive).glob("*.wav"))
    negative = list((root / args.test_negative).glob("*.wav"))
    if not positive or not negative:
        raise SystemExit("Independent positive and negative test directories must contain WAV files.")

    threshold_values = []
    for value in args.thresholds.split(","):
        try:
            threshold_values.append(float(value))
        except ValueError:
            continue

    positive_scores = []
    negative_scores = []
    latency_ms = []
    for wav_path in positive:
        start = time.perf_counter()
        score = max(model.predict(load_wav(wav_path)).values())
        latency_ms.append((time.perf_counter() - start) * 1000)
        positive_scores.append(score)
    for wav_path in negative:
        start = time.perf_counter()
        score = max(model.predict(load_wav(wav_path)).values())
        latency_ms.append((time.perf_counter() - start) * 1000)
        negative_scores.append(score)

    threshold_metrics = {}
    for threshold in threshold_values:
        tp = sum(score >= threshold for score in positive_scores)
        fn = len(positive_scores) - tp
        fp = sum(score >= threshold for score in negative_scores)
        tn = len(negative_scores) - fp
        total = tp + fp + fn + tn
        threshold_metrics[str(threshold)] = {
            "accuracy": (tp + tn) / total,
            "false_positive_rate": fp / (fp + tn),
            "false_negative_rate": fn / (fn + tp),
            "true_positives": tp,
            "false_positives": fp,
            "true_negatives": tn,
            "false_negatives": fn,
        }

    if str(args.threshold) not in threshold_metrics:
        threshold_metrics[str(args.threshold)] = threshold_metrics[
            min(threshold_metrics, key=lambda value: abs(float(value) - args.threshold))
        ]
    selected = threshold_metrics[str(args.threshold)]
    fp_per_hour = None
    continuous_negative_seconds = None
    if args.continuous_negative_wav:
        continuous_path = root / args.continuous_negative_wav
        if not continuous_path.exists():
            raise SystemExit(f"Continuous negative WAV not found: {continuous_path}")
        rate, data = wavfile.read(continuous_path)
        continuous_seconds = len(data) / rate
        continuous_negative_seconds = continuous_seconds
        continuous_samples = int(continuous_seconds / 0.08)
        detected = 0
        frame_samples = int(rate * 0.08)
        for index in range(continuous_samples):
            frame = data[index * frame_samples:(index + 1) * frame_samples]
            if len(frame) < frame_samples:
                break
            if frame.ndim > 1:
                frame = frame.mean(axis=1)
            if max(model.predict(frame.astype(np.int16)).values()) >= args.threshold:
                detected += 1
        if continuous_seconds > 0:
            fp_per_hour = detected / (continuous_seconds / 3600)

    model_hash = hashlib.sha256(model_path.read_bytes()).hexdigest()
    metrics = {
        "model": str(model_path),
        "model_sha256": model_hash,
        "threshold": args.threshold,
        **selected,
        "detection_latency_ms_average": sum(latency_ms) / len(latency_ms),
        "positive_test_files": len(positive),
        "negative_test_files": len(negative),
        "threshold_sweep": threshold_metrics,
        "false_positives_per_hour": fp_per_hour,
        "speaker_and_noise_breakdown": "Pending representative real-speaker and room/noise recordings.",
        "continuous_negative_seconds": continuous_negative_seconds if args.continuous_negative_wav else None,
        "status": "evaluated",
    }
    output = root / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    metadata_path = root / "models" / "model_metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.exists() else {}
    metadata.update(
        {
            "wake_word": "Hey Arc",
            "model_status": "evaluated",
            "model_format": "onnx",
            "onnx_path": str(model_path.relative_to(root)).replace("\\", "/"),
            "independent_evaluation_completed": True,
            "metrics_path": str(output.relative_to(root)).replace("\\", "/"),
        }
    )
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
