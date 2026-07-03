"""
Stream meta_Electronics.jsonl and report basic stats without loading the
whole file into memory. The file is several GB, so we read it line by line.

Usage:
    python scripts/inspect_data.py [--limit N] [--sample N]

Reads the path from the DATA_PATH env var (see .env.example) or falls back
to a --path argument.
"""

import argparse
import os
from collections import Counter
from pathlib import Path

try:
    import orjson as json_lib

    def loads(line: bytes):
        return json_lib.loads(line)
except ImportError:  # fall back to stdlib if orjson isn't installed
    import json as json_lib

    def loads(line: bytes):
        return json_lib.loads(line)

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

try:
    from tqdm import tqdm
except ImportError:
    tqdm = None


def iter_records(path: Path, limit: int | None = None):
    """Yield parsed JSON records one line at a time."""
    with open(path, "rb") as f:
        for i, line in enumerate(f):
            if limit is not None and i >= limit:
                break
            line = line.strip()
            if not line:
                continue
            try:
                yield loads(line)
            except Exception as e:
                print(f"  [line {i}] failed to parse: {e}")


def main():
    parser = argparse.ArgumentParser(description="Inspect meta_Electronics.jsonl")
    parser.add_argument(
        "--path",
        default=os.environ.get("DATA_PATH"),
        help="Path to the jsonl file (defaults to DATA_PATH env var)",
    )
    parser.add_argument(
        "--limit", type=int, default=None, help="Only read the first N records"
    )
    parser.add_argument(
        "--sample", type=int, default=3, help="Number of sample records to print"
    )
    args = parser.parse_args()

    if not args.path:
        raise SystemExit(
            "No data path given. Set DATA_PATH in .env or pass --path explicitly."
        )

    path = Path(args.path)
    if not path.exists():
        raise SystemExit(f"File not found: {path}")

    file_size = path.stat().st_size
    print(f"File: {path}  ({file_size / 1e9:.2f} GB)")

    field_counts: Counter = Counter()
    record_count = 0
    samples = []

    progress = None
    if tqdm is not None:
        progress = tqdm(total=file_size, unit="B", unit_scale=True, desc="Scanning")

    with open(path, "rb") as f:
        for i, raw_line in enumerate(f):
            if args.limit is not None and i >= args.limit:
                break
            if progress is not None:
                progress.update(len(raw_line))

            line = raw_line.strip()
            if not line:
                continue

            try:
                record = loads(line)
            except Exception as e:
                print(f"  [line {i}] failed to parse: {e}")
                continue

            record_count += 1
            field_counts.update(record.keys())

            if len(samples) < args.sample:
                samples.append(record)

    if progress is not None:
        progress.close()

    print(f"\nTotal records: {record_count:,}")
    print("\nField coverage (present in N of the records read):")
    for field, count in field_counts.most_common():
        pct = 100 * count / record_count if record_count else 0
        print(f"  {field:<20} {count:>10,}  ({pct:5.1f}%)")

    print(f"\nSample records (first {len(samples)}):")
    for i, s in enumerate(samples, 1):
        print(f"\n--- sample {i} ---")
        for k, v in s.items():
            v_repr = repr(v)
            if len(v_repr) > 120:
                v_repr = v_repr[:120] + "..."
            print(f"  {k}: {v_repr}")


if __name__ == "__main__":
    main()
