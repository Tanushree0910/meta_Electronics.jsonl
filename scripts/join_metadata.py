"""
Join defect-tagged reviews (from defect_scan.py) to product metadata.

Reads the small matches file into memory to collect the set of parent_asins
we actually need, then does a single streaming pass over the (large)
meta_Electronics.jsonl file, picking out only those records. This avoids
ever loading the full metadata file into memory.

Usage:
    python scripts/join_metadata.py \
        --matches data/defect_matches_sample.jsonl \
        --output data/defect_matches_joined.jsonl

Reads the metadata path from the DATA_PATH env var (see .env.example) or --meta-path.
"""

import argparse
import os
from pathlib import Path

try:
    import orjson as json_lib

    def loads(line: bytes):
        return json_lib.loads(line)

    def dumps(obj) -> bytes:
        return json_lib.dumps(obj)
except ImportError:
    import json as json_lib

    def loads(line: bytes):
        return json_lib.loads(line)

    def dumps(obj) -> bytes:
        return json_lib.dumps(obj).encode("utf-8")

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

try:
    from tqdm import tqdm
except ImportError:
    tqdm = None


def main():
    parser = argparse.ArgumentParser(description="Join defect matches to product metadata")
    parser.add_argument("--matches", default="data/defect_matches_sample.jsonl")
    parser.add_argument("--meta-path", default=os.environ.get("DATA_PATH"))
    parser.add_argument("--output", default="data/defect_matches_joined.jsonl")
    args = parser.parse_args()

    if not args.meta_path:
        raise SystemExit("No metadata path given. Set DATA_PATH in .env or pass --meta-path.")

    matches_path = Path(args.matches)
    meta_path = Path(args.meta_path)
    if not matches_path.exists():
        raise SystemExit(f"Matches file not found: {matches_path}")
    if not meta_path.exists():
        raise SystemExit(f"Metadata file not found: {meta_path}")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    matches = []
    needed_asins = set()
    with open(matches_path, "rb") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            m = loads(line)
            matches.append(m)
            if m.get("parent_asin"):
                needed_asins.add(m["parent_asin"])

    print(f"Loaded {len(matches):,} matched reviews, {len(needed_asins):,} unique parent_asins to look up.")

    meta_lookup = {}
    file_size = meta_path.stat().st_size
    progress = None
    if tqdm is not None:
        progress = tqdm(total=file_size, unit="B", unit_scale=True, desc="Scanning metadata")

    with open(meta_path, "rb") as f:
        for raw_line in f:
            if progress is not None:
                progress.update(len(raw_line))
            line = raw_line.strip()
            if not line:
                continue
            try:
                r = loads(line)
            except Exception:
                continue
            pa = r.get("parent_asin")
            if pa in needed_asins:
                cats = r.get("categories") or []
                meta_lookup[pa] = {
                    "store": r.get("store"),
                    "title": r.get("title"),
                    "main_category": r.get("main_category"),
                    "category": cats[1] if len(cats) > 1 else (cats[0] if cats else None),
                }
                if len(meta_lookup) == len(needed_asins):
                    break

    if progress is not None:
        progress.close()

    print(f"Found metadata for {len(meta_lookup):,} / {len(needed_asins):,} parent_asins.")

    n_written = 0
    n_missing_meta = 0
    with open(out_path, "wb") as out:
        for m in matches:
            meta = meta_lookup.get(m.get("parent_asin"))
            if meta is None:
                n_missing_meta += 1
                continue
            record = {**m, **meta}
            out.write(dumps(record))
            out.write(b"\n")
            n_written += 1

    print(f"\nOutput: {out_path}")
    print(f"Joined records written: {n_written:,}")
    print(f"Matches with no metadata match: {n_missing_meta:,}")


if __name__ == "__main__":
    main()
