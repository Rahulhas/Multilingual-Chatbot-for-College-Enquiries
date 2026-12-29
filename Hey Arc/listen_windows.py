#!/usr/bin/env python3
"""Standalone Windows live microphone detector for hey_arc.onnx.

Uses only numpy + onnxruntime + sounddevice (no PyTorch, no WSL2, no openwakeword install).
Matches openWakeWord's streaming melspectrogram -> embedding -> wake-word ONNX pipeline.
"""

import argparse
import sys
import time
import wave
from pathlib import Path

import numpy as np
import onnxruntime as ort
import sounddevice as sd

ROOT = Path(__file__).resolve().parent
DEFAULT_MODELS_DIR = ROOT / "openWakeWord" / "openwakeword" / "resources" / "models"


class HeyArcDetector:
    """Minimal ONNX-only implementation of openWakeWord streaming inference."""

    def __init__(self, model_path: Path, melspec_path: Path, embedding_path: Path) -> None:
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1
        providers = ["CPUExecutionProvider"]

        self.mel_sess = ort.InferenceSession(str(melspec_path), sess_options=opts, providers=providers)
        self.emb_sess = ort.InferenceSession(str(embedding_path), sess_options=opts, providers=providers)
        self.ww_sess = ort.InferenceSession(str(model_path), sess_options=opts, providers=providers)

        self.mel_in = self.mel_sess.get_inputs()[0].name
        self.emb_in = self.emb_sess.get_inputs()[0].name
        self.ww_in = self.ww_sess.get_inputs()[0].name
        self.ww_window = int(self.ww_sess.get_inputs()[0].shape[1])

        self.reset()

    def reset(self) -> None:
        self.raw_audio_buffer = np.zeros(0, dtype=np.int16)
        self.mel_buffer = np.ones((76, 32), dtype=np.float32)
        self.feature_buffer = np.zeros((self.ww_window, 96), dtype=np.float32)

    def _melspec(self, pcm_int16: np.ndarray) -> np.ndarray:
        x = pcm_int16.astype(np.float32)[None, :]
        spec = np.squeeze(self.mel_sess.run(None, {self.mel_in: x})[0])
        return spec / 10.0 + 2.0

    def predict(self, chunk_int16: np.ndarray) -> float:
        # Match openWakeWord streaming melspectrogram framing:
        # 480-sample context overlap + 1280 new samples = 1760 samples -> 8 mel frames (80 ms).
        if len(self.raw_audio_buffer) < 480:
            self.raw_audio_buffer = np.pad(self.raw_audio_buffer, (480 - len(self.raw_audio_buffer), 0))
        audio = np.concatenate([self.raw_audio_buffer, chunk_int16])
        if len(audio) < 480 + 1280:
            self.raw_audio_buffer = audio
            return 0.0

        spec_input = audio[: 480 + 1280]
        spec = self._melspec(spec_input)
        self.raw_audio_buffer = audio[1280 : 1280 + 480]

        if spec.ndim == 1:
            spec = spec[None, :]
        self.mel_buffer = np.vstack([self.mel_buffer, spec])[-970:]

        # Compute embedding from the latest 76x32 mel window
        win = self.mel_buffer[-76:].astype(np.float32)[None, :, :, None]
        emb = np.squeeze(self.emb_sess.run(None, {self.emb_in: win})[0])
        self.feature_buffer = np.vstack([self.feature_buffer, emb[None, :]])[-self.ww_window :]

        ww_in = self.feature_buffer[None, :, :].astype(np.float32)
        score = float(np.squeeze(self.ww_sess.run(None, {self.ww_in: ww_in})[0]))
        return score


def run_wav_check(det: HeyArcDetector, wav_dir: Path, threshold: float) -> None:
    wavs = sorted(wav_dir.glob("*.wav"))
    if not wavs:
        sys.exit(f"No WAV files found in {wav_dir}")
    hits = 0
    lead = np.zeros(1280 * 6, dtype=np.int16)
    pad = np.zeros(1280 * 10, dtype=np.int16)
    for w in wavs:
        with wave.open(str(w), "rb") as wf:
            assert wf.getframerate() == 16000 and wf.getnchannels() == 1 and wf.getsampwidth() == 2
            a = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16)
        det.reset()
        stream = np.concatenate([lead, a, pad])
        max_score = 0.0
        for i in range(0, len(stream) - 1280 + 1, 1280):
            s = det.predict(stream[i : i + 1280])
            if s > max_score:
                max_score = s
        if max_score >= threshold:
            hits += 1
        print(f"  {w.name:8s} -> max={max_score:.4f}")
    print(f"Summary @ threshold={threshold:.2f}: {hits}/{len(wavs)} detected ({100.0 * hits / len(wavs):.1f}%)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Real-time Windows mic detector for 'Hey Arc'.")
    parser.add_argument("--model", type=Path, default=ROOT / "hey_arc.onnx")
    parser.add_argument("--melspec", type=Path, default=DEFAULT_MODELS_DIR / "melspectrogram.onnx")
    parser.add_argument("--embedding", type=Path, default=DEFAULT_MODELS_DIR / "embedding_model.onnx")
    parser.add_argument("--threshold", type=float, default=0.35, help="Detection threshold (0.0-1.0)")
    parser.add_argument("--gain", type=float, default=1.0, help="Software mic gain multiplier (e.g. 5.0 if mic is quiet)")
    parser.add_argument("--cooldown", type=float, default=1.5, help="Seconds between detections")
    parser.add_argument("--device", type=int, default=None, help="Input device index")
    parser.add_argument("--list-devices", action="store_true", help="List audio devices and exit")
    parser.add_argument("--test-wav-dir", type=Path, default=None, help="Score WAV files instead of mic")
    parser.add_argument("--duration", type=float, default=0.0, help="Stop after N seconds (0 = forever)")
    args = parser.parse_args()

    if args.list_devices:
        print(sd.query_devices())
        return

    for p in (args.model, args.melspec, args.embedding):
        if not p.exists():
            sys.exit(f"Missing model file: {p}")

    det = HeyArcDetector(args.model, args.melspec, args.embedding)

    if args.test_wav_dir is not None:
        run_wav_check(det, args.test_wav_dir, args.threshold)
        return

    chunk = 1280  # 80 ms @ 16 kHz
    print(f"Listening on microphone (model={args.model.name}, threshold={args.threshold:.2f}, gain={args.gain:.1f}x, Ctrl+C to stop)...")
    print("Say 'Hey Arc' now!")
    last_trigger = 0.0
    start_t = time.monotonic()
    detections = 0
    peak_score = 0.0

    with sd.InputStream(
        samplerate=16000,
        channels=1,
        dtype="int16",
        blocksize=chunk,
        device=args.device,
    ) as stream:
        try:
            while True:
                if args.duration > 0 and (time.monotonic() - start_t) >= args.duration:
                    break
                data, overflowed = stream.read(chunk)
                pcm = data[:, 0]
                if args.gain != 1.0:
                    pcm = np.clip(pcm.astype(np.float32) * args.gain, -32768, 32767).astype(np.int16)
                rms = float(np.sqrt(np.mean(pcm.astype(np.float32) ** 2)))
                score = det.predict(pcm)
                if score > peak_score:
                    peak_score = score
                now = time.monotonic()
                if score >= args.threshold and (now - last_trigger) >= args.cooldown:
                    last_trigger = now
                    detections += 1
                    ts = time.strftime("%H:%M:%S")
                    print(f"\n[{ts}] HEY ARC detected! (score={score:.3f}, rms={rms:.0f})")
                else:
                    bar = "#" * int(min(20, round(score * 20)))
                    ovf = "!" if overflowed else " "
                    print(f"\rscore={score:.3f} peak={peak_score:.3f} rms={rms:6.0f} [{bar:<20}]{ovf}", end="", flush=True)
        except KeyboardInterrupt:
            pass
    print(f"\nStopped. Total detections: {detections}, peak score: {peak_score:.3f}")


if __name__ == "__main__":
    main()
