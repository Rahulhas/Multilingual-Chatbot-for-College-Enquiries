#!/usr/bin/env python3
"""Stream MIT Room Impulse Responses + up to --max-gb (default 2.0 GB) of mixed
noise/speech/music (AudioSet + FMA) as 16 kHz mono 16-bit PCM WAVs.

No archives or Hugging Face download caches are kept on disk.
"""

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

import datasets
import numpy as np
import scipy.io.wavfile
from tqdm import tqdm


def write_wav_16k(path: Path, arr: np.ndarray) -> int:
    arr = np.asarray(arr, dtype=np.float32)
    if arr.ndim > 1:
        arr = arr.mean(axis=0 if arr.shape[0] < arr.shape[1] else 1)
    pcm = np.clip(arr * 32767.0, -32768, 32767).astype(np.int16)
    scipy.io.wavfile.write(str(path), 16000, pcm)
    return path.stat().st_size


def fetch_mit_rirs(out_dir: Path) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    existing = list(out_dir.glob("*.wav"))
    if len(existing) >= 200:
        total = sum(p.stat().st_size for p in existing)
        print(f"[RIR] Skipping; {len(existing)} WAVs already in {out_dir} ({total/1e6:.1f} MB)")
        return total

    print("[RIR] Streaming davidscripka/MIT_environmental_impulse_responses ...")
    ds = datasets.load_dataset(
        "davidscripka/MIT_environmental_impulse_responses",
        split="train",
        streaming=True,
    )
    ds = ds.cast_column("audio", datasets.Audio(sampling_rate=16000))
    total = 0
    for idx, row in enumerate(tqdm(ds, desc="MIT RIRs")):
        name = Path(row["audio"].get("path") or f"rir_{idx:05d}.wav").name
        if not name.endswith(".wav"):
            name += ".wav"
        dest = out_dir / name
        if dest.exists():
            total += dest.stat().st_size
            continue
        total += write_wav_16k(dest, row["audio"]["array"])
    print(f"[RIR] Done: {total/1e6:.1f} MB in {out_dir}")
    return total


def fetch_audioset_stream(out_dir: Path, budget_bytes: int) -> int:
    """Stream AudioSet balanced_train parquet shards one by one into a temp
    file (deleted immediately after decoding audio -> 16 kHz mono WAV).
    Bypasses datasets==2.14.6 parquet metadata incompatibility; no caches kept.
    """
    import io
    from math import gcd

    import pyarrow.parquet as pq
    import requests
    import soundfile as sf
    from scipy.signal import resample_poly

    out_dir.mkdir(parents=True, exist_ok=True)
    total = sum(p.stat().st_size for p in out_dir.glob("*.wav"))
    if total >= budget_bytes:
        print(f"[AudioSet] Skipping; {total/1e9:.2f} GB already in {out_dir}")
        return total

    base_url = "https://huggingface.co/datasets/agkphysics/AudioSet/resolve/main/data/bal_train/"
    count = 0
    for shard_idx in range(38):
        if total >= budget_bytes:
            break
        if shard_idx < 5:
            continue  # shards 00-04 already decoded in previous run
        shard = f"{shard_idx:02d}.parquet"
        url = base_url + shard
        print(f"[AudioSet] Fetching {shard} (current={total/1e9:.2f}/{budget_bytes/1e9:.2f} GB) ...", flush=True)
        with tempfile.NamedTemporaryFile(suffix=".parquet", delete=True) as tmp:
            downloaded = False
            for attempt in range(1, 4):
                try:
                    tmp.seek(0)
                    tmp.truncate()
                    with requests.get(url, stream=True, timeout=120, allow_redirects=True) as resp:
                        if resp.status_code != 200:
                            print(f"[AudioSet] Shard {shard} returned HTTP {resp.status_code}, stopping shard loop.", flush=True)
                            break
                        for chunk in resp.iter_content(chunk_size=4 * 1024 * 1024):
                            if chunk:
                                tmp.write(chunk)
                    tmp.flush()
                    downloaded = True
                    break
                except Exception as exc:
                    print(f"[AudioSet] Shard {shard} attempt {attempt}/3 failed: {exc}", file=sys.stderr, flush=True)
            if not downloaded:
                print(f"[AudioSet] Skipping shard {shard} after retries.", file=sys.stderr, flush=True)
                continue

            table = pq.read_table(tmp.name, columns=["video_id", "audio"])
            video_ids = table["video_id"].to_pylist()
            audios = table["audio"].to_pylist()
            for vid, audio_obj in zip(video_ids, audios):
                if total >= budget_bytes:
                    break
                if not audio_obj or not audio_obj.get("bytes"):
                    continue
                safe_id = str(vid).replace("/", "_")
                dest = out_dir / f"{safe_id}.wav"
                if dest.exists():
                    continue
                try:
                    data, sr = sf.read(io.BytesIO(audio_obj["bytes"]), dtype="float32", always_2d=False)
                    if data.ndim > 1:
                        data = data.mean(axis=1)
                    if sr != 16000:
                        g = gcd(sr, 16000)
                        data = resample_poly(data, 16000 // g, sr // g)
                    total += write_wav_16k(dest, data)
                    count += 1
                    if count % 250 == 0:
                        print(f"  [AudioSet] {count} clips saved ({total/1e9:.2f}/{budget_bytes/1e9:.2f} GB)")
                except Exception as exc:
                    print(f"[AudioSet] Skipped {safe_id}: {exc}", file=sys.stderr)
    print(f"[AudioSet] Added {count} clips; total {total/1e9:.2f} GB in {out_dir}")
    return total


def fetch_fma_stream(out_dir: Path, budget_bytes: int) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    total = sum(p.stat().st_size for p in out_dir.glob("*.wav"))
    if total >= budget_bytes:
        print(f"[FMA] Skipping; {total/1e9:.2f} GB already in {out_dir}")
        return total

    print(f"[FMA] Streaming rudraml/fma (small) up to {budget_bytes/1e9:.2f} GB ...")
    ds = datasets.load_dataset("rudraml/fma", name="small", split="train", streaming=True)
    ds = ds.cast_column("audio", datasets.Audio(sampling_rate=16000))
    count = 0
    for idx, row in enumerate(tqdm(ds, desc="FMA 16k")):
        if total >= budget_bytes:
            break
        raw_name = Path(row["audio"].get("path") or f"fma_{idx:06d}.wav").stem
        dest = out_dir / f"{raw_name}.wav"
        if dest.exists():
            continue
        try:
            total += write_wav_16k(dest, row["audio"]["array"])
            count += 1
        except Exception as exc:
            print(f"[FMA] Skipped clip {idx}: {exc}", file=sys.stderr)
    print(f"[FMA] Added {count} clips; total {total/1e9:.2f} GB in {out_dir}")
    return total


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument(
        "--max-gb",
        type=float,
        default=2.0,
        help="Maximum total GB for AudioSet + FMA background WAVs combined (default: 2.0)",
    )
    parser.add_argument(
        "--audioset-share",
        type=float,
        default=0.65,
        help="Fraction of background budget allocated to AudioSet (remainder to FMA)",
    )
    args = parser.parse_args()

    # Keep Hugging Face temp cache ephemeral so no caches linger on disk
    tmp_cache = tempfile.mkdtemp(prefix="hf_stream_")
    os.environ["HF_DATASETS_CACHE"] = tmp_cache
    os.environ["HF_HOME"] = tmp_cache

    data_dir = Path(args.data_dir)
    try:
        fetch_mit_rirs(data_dir / "mit_rirs")
        total_budget = int(args.max_gb * 1e9)
        audioset_budget = int(total_budget * args.audioset_share)
        fma_budget = total_budget - audioset_budget

        a_bytes = fetch_audioset_stream(data_dir / "audioset_16k", audioset_budget)
        f_bytes = fetch_fma_stream(data_dir / "fma_16k", fma_budget)
        print(f"Background audio total (AudioSet + FMA): {(a_bytes + f_bytes)/1e9:.2f} GB (cap {args.max_gb:.2f} GB)")
    finally:
        shutil.rmtree(tmp_cache, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
