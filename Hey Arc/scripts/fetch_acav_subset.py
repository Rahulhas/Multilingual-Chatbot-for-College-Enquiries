#!/usr/bin/env python3
"""Download a ~25% (~4.3 GB) evenly spaced row-block subset of
openwakeword_features_ACAV100M_2000_hrs_16bit.npy using HTTP Range requests.

Never downloads the full 17.3 GB file. Preserves exact row shape and dtype.
"""

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from numpy.lib.format import read_array_header_1_0, read_array_header_2_0, write_array_header_1_0
import io
import requests

DEFAULT_URL = (
    "https://huggingface.co/datasets/davidscripka/openwakeword_features/"
    "resolve/main/openwakeword_features_ACAV100M_2000_hrs_16bit.npy"
)


def parse_npy_header(header_bytes: bytes):
    bio = io.BytesIO(header_bytes)
    major, minor = np.lib.format.read_magic(bio)
    if (major, minor) == (1, 0):
        shape, fortran_order, dtype = read_array_header_1_0(bio)
    elif (major, minor) == (2, 0):
        shape, fortran_order, dtype = read_array_header_2_0(bio)
    else:
        shape, fortran_order, dtype = np.lib.format._read_array_header(bio, version=(major, minor))
    data_offset = bio.tell()
    return shape, fortran_order, dtype, data_offset


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument(
        "--output",
        default="data/openwakeword_features_ACAV100M_quarter.npy",
    )
    parser.add_argument(
        "--target-gb",
        type=float,
        default=4.3,
        help="Approximate subset size in decimal GB (default: 4.3 GB ~= 25%%)",
    )
    parser.add_argument(
        "--num-blocks",
        type=int,
        default=64,
        help="Number of evenly spaced contiguous row blocks to fetch",
    )
    parser.add_argument(
        "--chunk-bytes",
        type=int,
        default=8 * 1024 * 1024,
        help="HTTP stream read chunk size in bytes",
    )
    args = parser.parse_args()

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    session = requests.Session()

    # Read the first 4 KB to parse the .npy header (usually 128 bytes)
    resp = session.get(args.url, headers={"Range": "bytes=0-4095"}, timeout=60, allow_redirects=True)
    resp.raise_for_status()
    if resp.status_code not in (200, 206):
        raise RuntimeError(f"Unexpected HTTP status for header fetch: {resp.status_code}")

    shape, fortran_order, dtype, data_offset = parse_npy_header(resp.content)
    if fortran_order:
        raise RuntimeError("Fortran-order arrays are not supported by this row-block fetcher.")

    n_rows_total = shape[0]
    row_shape = shape[1:]
    row_bytes = int(np.prod(row_shape)) * np.dtype(dtype).itemsize
    total_data_bytes = n_rows_total * row_bytes

    target_bytes = int(args.target_gb * 1e9)
    target_rows = min(n_rows_total, max(args.num_blocks, target_bytes // row_bytes))
    num_blocks = min(args.num_blocks, target_rows)
    rows_per_block = target_rows // num_blocks
    kept_rows = rows_per_block * num_blocks

    # Evenly spaced block start rows across [0, n_rows_total - rows_per_block]
    if num_blocks == 1:
        block_starts = [0]
    else:
        max_start = n_rows_total - rows_per_block
        block_starts = [
            int(round(i * max_start / (num_blocks - 1))) for i in range(num_blocks)
        ]

    print(f"Remote shape: {shape}, dtype: {dtype}, header offset: {data_offset} bytes")
    print(f"Remote data size: {total_data_bytes / 1e9:.2f} GB ({row_bytes} bytes/row)")
    print(
        f"Fetching {num_blocks} evenly spaced blocks x {rows_per_block} rows = "
        f"{kept_rows} rows ({kept_rows * row_bytes / 1e9:.2f} GB)"
    )

    # Resolve final redirect URL once so Range requests go directly to the CDN
    head_r = session.head(args.url, allow_redirects=True, timeout=60)
    direct_url = head_r.url if head_r.ok else args.url

    out_shape = (kept_rows,) + row_shape
    header_buf = io.BytesIO()
    write_array_header_1_0(
        header_buf,
        {"descr": np.lib.format.dtype_to_descr(np.dtype(dtype)), "fortran_order": False, "shape": out_shape},
    )

    tmp_path = out_path.with_suffix(".npy.part")
    bytes_written = 0
    with open(tmp_path, "wb") as f:
        f.write(header_buf.getvalue())
        for idx, start_row in enumerate(block_starts):
            byte_start = data_offset + start_row * row_bytes
            byte_end = byte_start + rows_per_block * row_bytes - 1
            expected = byte_end - byte_start + 1

            r = session.get(
                direct_url,
                headers={"Range": f"bytes={byte_start}-{byte_end}"},
                stream=True,
                timeout=120,
            )
            if r.status_code != 206:
                raise RuntimeError(
                    f"Server did not honor HTTP Range request (status={r.status_code}). Aborting."
                )
            got = 0
            for chunk in r.iter_content(chunk_size=args.chunk_bytes):
                if chunk:
                    f.write(chunk)
                    got += len(chunk)
            if got != expected:
                raise RuntimeError(
                    f"Short read on block {idx}: expected {expected} bytes, got {got} bytes"
                )
            bytes_written += got
            if (idx + 1) % 8 == 0 or (idx + 1) == num_blocks:
                pct = 100.0 * (idx + 1) / num_blocks
                print(f"  Block {idx + 1:3d}/{num_blocks} ({pct:5.1f}%) - {bytes_written / 1e9:.2f} GB written")

    tmp_path.replace(out_path)

    # Verify the resulting .npy file loads cleanly via memmap
    arr = np.load(out_path, mmap_mode="r")
    assert arr.shape == out_shape, f"Shape mismatch: {arr.shape} vs {out_shape}"
    assert arr.dtype == np.dtype(dtype), f"Dtype mismatch: {arr.dtype} vs {dtype}"
    sample_first = np.array(arr[0])
    sample_last = np.array(arr[-1])
    assert np.isfinite(sample_first).all(), "First row contains non-finite values"
    assert np.isfinite(sample_last).all(), "Last row contains non-finite values"
    print(f"VERIFIED: {out_path} -> shape={arr.shape}, dtype={arr.dtype}, size={out_path.stat().st_size / 1e9:.2f} GB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
