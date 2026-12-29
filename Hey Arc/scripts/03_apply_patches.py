#!/usr/bin/env python3
"""Idempotent patches for piper-sample-generator (v1) and openWakeWord."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent


def patch_generate_samples() -> None:
    path = ROOT / "piper-sample-generator-master" / "generate_samples.py"
    text = path.read_text(encoding="utf-8")
    orig = text

    if "import random" not in text:
        text = text.replace("import logging\n", "import logging\nimport random\n", 1)

    old_iter = "speakers_iter = it.cycle(it.product(range(num_speakers), range(num_speakers)))"
    new_iter = (
        "speaker_pairs = list(it.product(range(num_speakers), range(num_speakers)))\n"
        "    random.Random(42).shuffle(speaker_pairs)\n"
        "    speakers_iter = it.cycle(speaker_pairs)"
    )
    if old_iter in text:
        text = text.replace(old_iter, new_iter, 1)

    # Only add weights_only=False if running under PyTorch 2.6+
    try:
        import torch

        major, minor = (int(p) for p in torch.__version__.split(".")[:2])
        if (major, minor) >= (2, 6):
            old_load = "model = torch.load(model_path)"
            new_load = "model = torch.load(model_path, weights_only=False)"
            if old_load in text:
                text = text.replace(old_load, new_load, 1)
                print(f"[patch] Added weights_only=False for torch {torch.__version__}")
    except ImportError:
        pass

    if text != orig:
        path.write_text(text, encoding="utf-8")
        print(f"[patch] Updated {path}")
    else:
        print(f"[patch] Already patched: {path}")


def patch_train_py() -> None:
    path = ROOT / "openWakeWord" / "openwakeword" / "train.py"
    text = path.read_text(encoding="utf-8")
    orig = text

    text = text.replace('default="False"', "default=False")
    old_dur = (
        '    duration_in_samples = []\n'
        '    for i in range(n):\n'
        '        sr, dat = scipy.io.wavfile.read(positive_clips[np.random.randint(0, len(positive_clips))])\n'
        '        duration_in_samples.append(len(dat))\n'
        '\n'
        '    config["total_length"] = int(round(np.median(duration_in_samples)/1000)*1000) + 12000  # add 750 ms to clip duration as buffer\n'
        '    if config["total_length"] < 32000:\n'
        '        config["total_length"] = 32000  # set a minimum of 32000 samples (2 seconds)\n'
        '    elif abs(config["total_length"] - 32000) <= 4000:\n'
        '        config["total_length"] = 32000'
    )
    new_dur = (
        '    if len(positive_clips) > 0:\n'
        + "\n".join("    " + line if line else "" for line in old_dur.splitlines())
        + '\n    else:\n'
        '        config["total_length"] = 32000'
    )
    if old_dur in text and "if len(positive_clips) > 0:" not in text:
        text = text.replace(old_dur, new_dur, 1)
    if text != orig:
        path.write_text(text, encoding="utf-8")
        print(f"[patch] Updated boolean defaults to False in {path}")
    else:
        print(f"[patch] Already patched: {path}")


def main() -> int:
    patch_generate_samples()
    patch_train_py()
    return 0


if __name__ == "__main__":
    sys.exit(main())
