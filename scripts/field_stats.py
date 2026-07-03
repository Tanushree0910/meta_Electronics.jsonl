"""
Null-rate and category-distribution report for meta_Electronics.jsonl.

Streams the file line by line (safe for multi-GB files) and reports:
  - % missing/empty for the fields most likely to matter for analysis
  - main_category distribution
  - second-level category distribution (categories[1])

Usage:
    python scripts/field_stats.py [--limit N] [--top N]

Reads the path from the DATA_PATH env var (see .env.example) or --path.
"""

import argparse
import os
from collections import Counter
from pathlib import Path

try:
    import orjson as json_lib

    def loads(line: bytes):
        return json_lib.loads(line)
except ImportError:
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


def main():
    parser = argparse.ArgumentParser(description="Null-rate and category stats")
    parser.add_argument("--path", default=os.environ.get("DATA_PATH"))
    parser.add_argument("--limit", type=int, default=None, help="Only read first N records")
    parser.add_argument("--top", type=int, default=15, help="Top N categories to show")
    args = parser.parse_args()

    if not args.path:
        raise SystemExit("No data path given. Set DATA_PATH in .env or pass --path.")

    path = Path(args.path)
    if not path.exists():
        raise SystemExit(f"File not found: {path}")

    file_size = path.stat().st_size

    n = 0
    price_null = 0
    description_empty = 0
    features_empty = 0
    images_empty = 0
    details_empty = 0
    store_missing = 0
    rating_number_zero = 0
    average_rating_null = 0
    bought_together_present = 0

    main_category_counts = Counter()
    subcategory_counts = Counter()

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
                r = loads(line)
            except Exception:
                continue

            n += 1

            if r.get("price") is None:
                price_null += 1
            if not r.get("description"):
                description_empty += 1
            if not r.get("features"):
                features_empty += 1
            if not r.get("images"):
                images_empty += 1
            if not r.get("details"):
                details_empty += 1
            if not r.get("store"):
                store_missing += 1
            if not r.get("rating_number"):
                rating_number_zero += 1
            if r.get("average_rating") is None:
                average_rating_null += 1
            if r.get("bought_together"):
                bought_together_present += 1

            main_category_counts[r.get("main_category") or "(missing)"] += 1

            cats = r.get("categories") or []
            sub = cats[1] if len(cats) > 1 else "(none)"
            subcategory_counts[sub] += 1

    if progress is not None:
        progress.close()

    def pct(x):
        return f"{100 * x / n:5.1f}%" if n else "  n/a"

    print(f"\nFile: {path}  ({file_size / 1e9:.2f} GB)")
    print(f"Records scanned: {n:,}\n")

    print("Null / empty rates:")
    print(f"  price            null:   {price_null:>10,}  ({pct(price_null)})")
    print(f"  description      empty:  {description_empty:>10,}  ({pct(description_empty)})")
    print(f"  features         empty:  {features_empty:>10,}  ({pct(features_empty)})")
    print(f"  images           empty:  {images_empty:>10,}  ({pct(images_empty)})")
    print(f"  details          empty:  {details_empty:>10,}  ({pct(details_empty)})")
    print(f"  store            missing: {store_missing:>9,}  ({pct(store_missing)})")
    print(f"  rating_number    zero:   {rating_number_zero:>10,}  ({pct(rating_number_zero)})")
    print(f"  average_rating   null:   {average_rating_null:>10,}  ({pct(average_rating_null)})")
    print(f"  bought_together  present: {bought_together_present:>9,}  ({pct(bought_together_present)})")

    print(f"\nTop {args.top} main_category values:")
    for cat, count in main_category_counts.most_common(args.top):
        print(f"  {cat:<30} {count:>10,}  ({pct(count)})")

    print(f"\nTop {args.top} second-level category values (categories[1]):")
    for cat, count in subcategory_counts.most_common(args.top):
        print(f"  {cat:<30} {count:>10,}  ({pct(count)})")


if __name__ == "__main__":
    main()
