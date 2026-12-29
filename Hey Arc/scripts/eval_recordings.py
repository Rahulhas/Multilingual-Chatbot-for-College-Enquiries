#!/usr/bin/env python3
"""Evaluate hey_arc.onnx on real positive WAVs (50+ 'Hey Arc') and negative
audio (30+ min of speech/TV). Reports recall and false activations per hour
across several thresholds.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from openwakeword.model import Model

TARGET_SR = 16000
CHUNK = 1280  # 80 ms @ 16 kHz


def load_16k_int16(path: Path) -> np.ndarray:
    audio, sr = sf.read(str(path), dtype="float32", always_2d=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if sr != TARGET_SR:
        from math import gcd

        g = gcd(sr, TARGET_SR)
        audio = resample_poly(audio, TARGET_SR // g, sr // g)
    return np.clip(audio * 32767.0, -32768, 32767).astype(np.int16)


def score_stream(oww: Model, model_key: str, audio: np.ndarray) -> np.ndarray:
    oww.reset()
    scores = []
    # Pad trailing silence slightly so short clips flush cleanly
    pad = np.zeros(CHUNK * 4, dtype=np.int16)
    stream = np.concatenate([audio, pad])
    for i in range(0, len(stream) - CHUNK + 1, CHUNK):
        oww.predict(stream[i : i + CHUNK])
        scores.append(float(oww.prediction_buffer[model_key][-1]))
    return np.array(scores, dtype=np.float32)


def count_events(scores: np.ndarray, threshold: float, cooldown_frames: int = 19) -> int:
    events = 0
    last = -cooldown_frames
    for idx, s in enumerate(scores):
        if s >= threshold and (idx - last) >= cooldown_frames:
            events += 1
            last = idx
    return events


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="hey_arc.onnx")
    parser.add_argument("--pos-dir", required=True, help="Directory of positive 'Hey Arc' WAV/FLAC clips")
    parser.add_argument("--neg-dir", required=True, help="Directory of negative speech/TV WAV/FLAC files")
    parser.add_argument(
        "--thresholds",
        nargs="+",
        type=float,
        default=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9],
    )
    args = parser.parse_args()

    model_path = Path(args.model)
    if not model_path.exists():
        sys.exit(f"Model not found: {model_path}")

    pos_files = sorted(p for p in Path(args.pos_dir).rglob("*") if p.suffix.lower() in {".wav", ".flac"})
    neg_files = sorted(p for p in Path(args.neg_dir).rglob("*") if p.suffix.lower() in {".wav", ".flac"})
    if not pos_files:
        sys.exit(f"No positive audio files found in {args.pos_dir}")
    if not neg_files:
        sys.exit(f"No negative audio files found in {args.neg_dir}")

    oww = Model(wakeword_models=[str(model_path)], inference_framework="onnx")
    model_key = next(iter(oww.models.keys()))

    print(f"Scoring {len(pos_files)} positive clips ...")
    pos_max = []
    for p in pos_files:
        scores = score_stream(oww, model_key, load_16k_int16(p))
        pos_max.append(float(scores.max()) if len(scores) else 0.0)
    pos_max = np.array(pos_max)

    print(f"Scoring {len(neg_files)} negative recordings ...")
    neg_streams = []
    total_neg_sec = 0.0
    for p in neg_files:
        audio = load_16k_int16(p)
        total_neg_sec += len(audio) / TARGET_SR
        neg_streams.append(score_stream(oww, model_key, audio))
    neg_hours = total_neg_sec / 3600.0

    print(f"\nModel: {model_path}")
    print(f"Positive clips: {len(pos_files)} | Negative duration: {total_neg_sec/60:.1f} min ({neg_hours:.3f} hr)\n")
    print(f"{'Threshold':>9} | {'Recall':>8} | {'Hits':>7} | {'False Acts':>10} | {'FA / hour':>10}")
    print("-" * 56)
    for thr in args.thresholds:
        hits = int((pos_max >= thr).sum())
        recall = 100.0 * hits / len(pos_max)
        fa = sum(count_events(s, thr) for s in neg_streams)
        fa_hr = fa / neg_hours if neg_hours > 0 else float("nan")
        print(f"{thr:9.2f} | {recall:7.1f}% | {hits:3d}/{len(pos_max):<3d} | {fa:10d} | {fa_hr:10.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
