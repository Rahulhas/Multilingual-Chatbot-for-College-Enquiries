import argparse
import hashlib
import json
import random
import subprocess
from pathlib import Path
from typing import Iterable


PHRASES = [
    "Hey Arc",
    "Hey Ark",
    "A Hey Arc",
    "Okay Arc",
    "Hi Arc",
]

ACCENTS = ["en_US", "en_GB", "en_IN", "kn_IN", "hi_IN"]


def split_counts(count: int, train_ratio: float = 0.8, validation_ratio: float = 0.1) -> tuple[int, int, int]:
    train = int(count * train_ratio)
    validation = int(count * validation_ratio)
    test = count - train - validation
    return train, validation, test


def generate_with_piper_python(model_path: Path, output_path: Path, phrase: str, length_scale: float) -> bool:
    try:
        from piper_tts.voice import PiperVoice
        import wave

        voice = PiperVoice.load(str(model_path), use_cuda=False)
        with wave.open(str(output_path), "wb") as wav_file:
            voice.synthesize_wav(
                phrase,
                wav_file,
                length_scale=length_scale,
            )
        return output_path.exists() and output_path.stat().st_size > 44
    except Exception:
        return False


def generate_with_executable(piper_executable: str, model_path: str, output_path: Path, phrase: str) -> bool:
    command = [piper_executable, "--model", model_path, "--output_file", str(output_path)]
    try:
        subprocess.run(
            command,
            input=(phrase + "\n").encode("utf-8"),
            check=True,
            timeout=30,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        return output_path.exists() and output_path.stat().st_size > 44
    except (FileNotFoundError, subprocess.SubprocessError, TimeoutError):
        return False


def generate_piper_samples(piper_executable: str, model_path: str, output_dir: Path, count: int, seed: int) -> int:
    random.seed(seed)
    output_dir.mkdir(parents=True, exist_ok=True)
    generated = 0
    model = Path(model_path)
    for index in range(count):
        phrase = random.choice(PHRASES)
        accent = ACCENTS[index % len(ACCENTS)]
        length_scale = random.choice([0.75, 0.88, 1.0, 1.12, 1.25])
        wav_path = output_dir / f"hey_arc_{index:05d}.wav"
        ok = False
        if model.exists():
            ok = generate_with_piper_python(model, wav_path, phrase, length_scale)
        if not ok:
            ok = generate_with_executable(piper_executable, model_path, wav_path, phrase)
        if not ok:
            continue
        generated += 1
    return generated


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare the Hey Arc positive dataset with Piper.")
    parser.add_argument("--piper", default="piper")
    parser.add_argument("--piper-model", required=True)
    parser.add_argument("--count", type=int, default=20000)
    parser.add_argument("--output", default="data/training/positive")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--train-ratio", type=float, default=0.8)
    parser.add_argument("--validation-ratio", type=float, default=0.1)
    args = parser.parse_args()

    if args.train_ratio + args.validation_ratio >= 1.0:
        raise SystemExit("train-ratio plus validation-ratio must be less than 1.0.")

    root = Path(__file__).resolve().parent.parent
    base_dir = root / args.output
    train_dir = base_dir / "train"
    validation_dir = base_dir / "validation"
    test_dir = base_dir / "test"
    train_count, validation_count, test_count = split_counts(
        args.count,
        args.train_ratio,
        args.validation_ratio,
    )

    for directory in (train_dir, validation_dir, test_dir):
        directory.mkdir(parents=True, exist_ok=True)

    train_generated = generate_piper_samples(
        args.piper,
        args.piper_model,
        train_dir,
        train_count,
        args.seed,
    )
    validation_generated = generate_piper_samples(
        args.piper,
        args.piper_model,
        validation_dir,
        validation_count,
        args.seed + 1,
    )
    test_generated = generate_piper_samples(
        args.piper,
        args.piper_model,
        test_dir,
        test_count,
        args.seed + 2,
    )
    generated = train_generated + validation_generated + test_generated
    manifest = {
        "wake_word": "Hey Arc",
        "source": "Piper",
        "model_path": str(Path(args.piper_model).resolve()),
        "target_sample_count": args.count,
        "seed": args.seed,
        "splits": {
            "train": {"target": train_count, "generated": train_generated},
            "validation": {"target": validation_count, "generated": validation_generated},
            "test": {"target": test_count, "generated": test_generated},
        },
        "phrases": PHRASES,
        "accent_tags": ACCENTS,
        "speaker_overlap": "must be independently verified; no real-speaker identities are known",
        "status": "generated" if generated == args.count else "partial",
    }
    manifest_path = base_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Generated {generated}/{args.count} positive Hey Arc samples.")
    print(json.dumps(manifest["splits"], indent=2))
    print(f"Manifest: {manifest_path}")
    if generated == 0:
        raise SystemExit(
            "Piper generated no samples. Verify the Piper executable and ONNX voice model, then rerun."
        )


if __name__ == "__main__":
    main()
