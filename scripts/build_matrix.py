"""
Build the brand x defect-category matrix from joined defect matches.

Reads the output of join_metadata.py and produces:
  - data/brand_defect_matrix.csv    (rows: store/brand, cols: defect category, values: match count)
  - data/product_defect_matrix.csv  (rows: product title, cols: defect category, values: match count)

Only brands/products with at least --min-matches matched reviews are kept,
to avoid single-review noise dominating the table.

Usage:
    python scripts/build_matrix.py --input data/defect_matches_joined_sample.jsonl
"""

import argparse
from collections import Counter
from pathlib import Path

import pandas as pd

try:
    import orjson as json_lib

    def loads(line: bytes):
        return json_lib.loads(line)
except ImportError:
    import json as json_lib

    def loads(line: bytes):
        return json_lib.loads(line)


def main():
    parser = argparse.ArgumentParser(description="Build brand/product x defect-category matrix")
    parser.add_argument("--input", default="data/defect_matches_joined_sample.jsonl")
    parser.add_argument("--brand-output", default="data/brand_defect_matrix.csv")
    parser.add_argument("--product-output", default="data/product_defect_matrix.csv")
    parser.add_argument("--min-matches", type=int, default=3, help="Minimum matched reviews to keep a brand/product row")
    parser.add_argument("--top", type=int, default=20, help="Top N rows to print to console")
    args = parser.parse_args()

    in_path = Path(args.input)
    if not in_path.exists():
        raise SystemExit(f"Input file not found: {in_path}")

    rows_brand = []
    rows_product = []

    with open(in_path, "rb") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            r = loads(line)
            brand = r.get("store") or "(unknown brand)"
            title = r.get("title") or "(unknown product)"
            for cat in r.get("matched_categories") or []:
                rows_brand.append((brand, cat))
                rows_product.append((title, brand, cat))

    if not rows_brand:
        raise SystemExit("No matched defect rows found in input.")

    # --- brand x category matrix ---
    brand_df = pd.DataFrame(rows_brand, columns=["brand", "category"])
    brand_totals = brand_df.groupby("brand").size()
    keep_brands = brand_totals[brand_totals >= args.min_matches].index
    brand_df = brand_df[brand_df["brand"].isin(keep_brands)]

    brand_matrix = pd.crosstab(brand_df["brand"], brand_df["category"])
    brand_matrix["total"] = brand_matrix.sum(axis=1)
    brand_matrix = brand_matrix.sort_values("total", ascending=False)

    Path(args.brand_output).parent.mkdir(parents=True, exist_ok=True)
    brand_matrix.to_csv(args.brand_output)

    # --- product x category matrix ---
    product_df = pd.DataFrame(rows_product, columns=["product", "brand", "category"])
    product_totals = product_df.groupby("product").size()
    keep_products = product_totals[product_totals >= args.min_matches].index
    product_df = product_df[product_df["product"].isin(keep_products)]

    product_matrix = pd.crosstab(
        [product_df["product"], product_df["brand"]], product_df["category"]
    )
    product_matrix["total"] = product_matrix.sum(axis=1)
    product_matrix = product_matrix.sort_values("total", ascending=False)
    product_matrix.to_csv(args.product_output)

    print(f"Brand matrix:   {args.brand_output}  ({brand_matrix.shape[0]} brands, min {args.min_matches} matches)")
    print(f"Product matrix: {args.product_output}  ({product_matrix.shape[0]} products, min {args.min_matches} matches)")

    print(f"\nTop {args.top} brands by total matched defect mentions:")
    print(brand_matrix.head(args.top).to_string())

    print(f"\nTop {args.top} products by total matched defect mentions:")
    print(product_matrix.head(args.top).to_string())


if __name__ == "__main__":
    main()
