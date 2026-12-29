#!/usr/bin/env python3
"""Generate remaining negative_train / negative_test clips in small fresh
subprocesses so WSL2 (7.6 GiB RAM) never OOM-kills a long Piper CPU run.
"""

import argparse
import os
import subprocess
import sys
import uuid
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def run_chunk(
    resolved_cfg: str,
    split: str,
    n_chunk: int,
    batch_size: int,
    noise_scale: float,
    out_dir: Path,
) -> None:
    code = f"""
import os, sys, uuid, yaml
sys.path.insert(0, os.path.abspath(r"{ROOT / 'piper-sample-generator-master'}"))
from generate_samples import generate_samples
from openwakeword.data import generate_adversarial_texts

cfg = yaml.safe_load(open({resolved_cfg!r}))
n_target = cfg["n_samples"] if {split!r} == "train" else cfg["n_samples_val"]
adversarial_texts = list(cfg["custom_negative_phrases"])
assert all("hey ark" not in p.lower() for p in adversarial_texts)
for target_phrase in cfg["target_phrase"]:
    adversarial_texts.extend(generate_adversarial_texts(
        input_text=target_phrase,
        N=n_target // len(cfg["target_phrase"]),
        include_partial_phrase=1.0,
        include_input_words=0.2,
    ))
# Shuffle with fixed-ish chunk offset so chunks sample the full phrase mix
import random
random.Random(len(os.listdir({str(out_dir)!r})) + 1337).shuffle(adversarial_texts)

generate_samples(
    text=adversarial_texts,
    max_samples={n_chunk},
    batch_size={batch_size},
    noise_scales=[{noise_scale}],
    noise_scale_ws=[{noise_scale}],
    length_scales=[0.75, 1.0, 1.25],
    output_dir={str(out_dir)!r},
    auto_reduce_batch_size=True,
    file_names=[uuid.uuid4().hex + ".wav" for _ in range({n_chunk})],
)
"""
    subprocess.run([sys.executable, "-c", code], check=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(ROOT / "hey_arc_resolved.yml"))
    parser.add_argument("--chunk-size", type=int, default=2000)
    parser.add_argument("--batch-size", type=int, default=8)
    args = parser.parse_args()

    cfg = yaml.safe_load(open(args.config))
    base = Path(cfg["output_dir"]) / cfg["model_name"]

    for split, target, noise_scale in [
        ("train", int(cfg["n_samples"]), 0.98),
        ("test", int(cfg["n_samples_val"]), 1.0),
    ]:
        out_dir = base / f"negative_{split}"
        out_dir.mkdir(parents=True, exist_ok=True)
        while True:
            cur = len(list(out_dir.glob("*.wav")))
            rem = target - cur
            if rem <= 0:
                print(f"[neg_{split}] Complete: {cur}/{target} WAVs", flush=True)
                break
            n_chunk = min(args.chunk_size, rem)
            print(f"[neg_{split}] {cur}/{target} done -> generating chunk of {n_chunk} (batch={args.batch_size})", flush=True)
            run_chunk(args.config, split, n_chunk, args.batch_size, noise_scale, out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
