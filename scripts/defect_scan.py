"""
Scan Electronics.jsonl reviews for defect-related keywords.

Streams the review file line by line (safe for multi-GB files), keeps
reviews with rating <= 3, and tags each one with any matched defect
categories/keywords from the taxonomy below. Matched reviews are written
to an output JSONL file for the later metadata-join / matrix step.

Usage:
    python scripts/defect_scan.py --limit 500000              # sample test run
    python scripts/defect_scan.py                              # full run

Reads the input path from the REVIEWS_PATH env var (see .env.example) or --path.
"""

import argparse
import os
from collections import Counter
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


TAXONOMY = {
    "battery": [
        "battery life", "battery drain", "won't charge", "wont charge",
        "does not charge", "doesn't charge", "battery dies", "battery swelling",
        "dead battery", "poor battery",
    ],
    "connectivity": [
        "bluetooth disconnect", "keeps disconnecting", "won't pair", "wont pair",
        "wifi drops", "wi-fi drops", "connection drops", "won't connect", "wont connect",
        "keeps dropping connection",
    ],
    "screen": [
        "screen glare", "dead pixel", "screen flicker", "cracked screen",
        "screen went black", "unresponsive touchscreen", "screen freezes",
        "screen stopped working",
    ],
    "audio": [
        "no sound", "static noise", "distorted audio", "speaker crackle",
        "mic doesn't work", "mic does not work", "audio cuts out",
    ],
    "durability": [
        "stopped working", "broke after", "fell apart", "cheaply made",
        "quit working", "died after", "stopped functioning",
    ],
    "overheating": [
        "overheats", "gets hot", "overheating", "runs hot",
    ],
    "software": [
        "won't update", "wont update", "keeps crashing", "software bug",
        "app doesn't work", "app does not work", "keeps freezing",
    ],
    "dead_on_arrival": [
        "arrived broken", "defective", "doesn't turn on", "does not turn on",
        "dead on arrival", " doa ", "arrived dead",
    ],
}


def build_matchers():
    """category -> list of lowercase phrases, ready for substring matching."""
    return {cat: [p.lower() for p in phrases] for cat, phrases in TAXONOMY.items()}


def main():
    parser = argparse.ArgumentParser(description="Defect keyword scan over review text")
    parser.add_argument("--path", default=os.environ.get("REVIEWS_PATH"))
    parser.add_argument("--output", default="data/defect_matches.jsonl")
    parser.add_argument("--limit", type=int, default=None, help="Only read first N records (for sample test runs)")
    parser.add_argument("--max-rating", type=float, default=3.0, help="Keep reviews with rating <= this value")
    args = parser.parse_args()

    if not args.path:
        raise SystemExit("No reviews path given. Set REVIEWS_PATH in .env or pass --path.")

    path = Path(args.path)
    if not path.exists():
        raise SystemExit(f"File not found: {path}")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    matchers = build_matchers()

    file_size = path.stat().st_size
    n_scanned = 0
    n_kept_rating = 0
    n_matched = 0
    category_counts = Counter()

    progress = None
    if tqdm is not None:
        progress = tqdm(total=file_size, unit="B", unit_scale=True, desc="Scanning")

    with open(path, "rb") as f, open(out_path, "wb") as out:
        for i, raw_line in enumerate(f):
            if args.limit is not None and i >= args.limit:
                break
            if progress is not None:
                progress.update(len(raw_line))

            line = raw_line.strip()
            if not line:
                continue
            try:
                r = loads(line)
            except Exception:
                continue

            n_scanned += 1

            rating = r.get("rating")
            if rating is None or rating > args.max_rating:
                continue
            n_kept_rating += 1

            text = f"{r.get('title') or ''} {r.get('text') or ''}".lower()

            matched_categories = []
            matched_keywords = []
            for cat, phrases in matchers.items():
                for phrase in phrases:
                    if phrase in text:
                        matched_categories.append(cat)
                        matched_keywords.append(phrase)
                        break

            if not matched_categories:
                continue

            n_matched += 1
            for cat in matched_categories:
                category_counts[cat] += 1

            record = {
                "parent_asin": r.get("parent_asin"),
                "asin": r.get("asin"),
                "rating": rating,
                "verified_purchase": r.get("verified_purchase"),
                "matched_categories": matched_categories,
                "matched_keywords": matched_keywords,
            }
            out.write(dumps(record))
            out.write(b"\n")

    if progress is not None:
        progress.close()

    def pct(x, denom):
        return f"{100 * x / denom:5.1f}%" if denom else "  n/a"

    print(f"\nInput:  {path}  ({file_size / 1e9:.2f} GB)")
    print(f"Output: {out_path}")
    print(f"\nReviews scanned:        {n_scanned:,}")
    print(f"Rating <= {args.max_rating}:          {n_kept_rating:,}  ({pct(n_kept_rating, n_scanned)})")
    print(f"Matched >=1 defect kw:  {n_matched:,}  ({pct(n_matched, n_kept_rating)})")

    print("\nMatches by category:")
    for cat, count in category_counts.most_common():
        print(f"  {cat:<18} {count:>10,}  ({pct(count, n_matched)})")


if __name__ == "__main__":
    main()
