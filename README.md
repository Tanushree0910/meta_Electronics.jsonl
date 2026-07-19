# Amazon Electronics Product Pulse: Automated Customer Intelligence & Defect Pipeline

An end-to-end pipeline that mines negative Amazon Electronics reviews at scale to surface
which brands and products suffer from which specific technical flaws — battery, connectivity,
screen, durability, and more — turning raw review text into a structured, queryable defect
signal that a brand or manufacturer could act on.

Built on the [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/) dataset (McAuley Lab),
Electronics category: **43.9M reviews** joined against **~256K unique products**.

## Executive Summary

Scanning all 43.9M Electronics reviews for rating ≤ 3 and a defect-keyword match surfaced
**1.27M flagged reviews** (12.1% of low-rated reviews) across 78,677 products and 22,361 brands.
A few patterns stood out clearly once brands were compared on *complaint composition*
(each brand's defect mentions as a share of its own flagged reviews, not raw volume):

| Finding | Detail |
|---|---|
| **SanDisk runs hot** | 11.3% of SanDisk's flagged reviews cite overheating (950 of 8,410) — roughly 6x the ~1.9% baseline seen for a broad-line brand like Amazon. |
| **ASUS has a screen *and* heat problem** | 11.3% of ASUS's flagged reviews are screen complaints (1,763 of 15,599) versus ~4% for most other brands, and its overheating share (4.9%) is also elevated versus the ~2% norm. |
| **NETGEAR's complaints are almost entirely connectivity** | 12.1% of NETGEAR's flagged reviews are connectivity issues (1,017 of 8,404) — by far the highest connectivity share of any top-15 brand, consistent with it being a router/networking-focused brand. |
| **Durability dominates overall** | 54.2% of all flagged reviews (690,385) cite durability ("stopped working," "fell apart," "cheaply made"), making it the single largest defect category industry-wide. |
| **Battery is the #1 complaint for Amazon's own device line** | Fire tablets, Fire TV Stick, and Kindle models each show battery as their leading flagged category — a pattern specific to that product line rather than the brand overall. |

See [`reports/brand_defect_heatmap.html`](reports/brand_defect_heatmap.html) for the full interactive breakdown across the top 15 brands and all 8 defect categories.

## Data Architecture

```
Hugging Face / McAuley Lab "Amazon Reviews 2023"
        │
        ├── Electronics.jsonl (22.6 GB, 43.9M reviews: rating, title, text, asin, parent_asin, ...)
        │        │
        │        ▼
        │   scripts/defect_scan.py
        │   Streams the file line-by-line (never loaded fully into memory), keeps
        │   reviews with rating <= 3, and text-matches an 8-category defect-keyword
        │   taxonomy (battery, connectivity, screen, audio, durability, overheating,
        │   software, dead-on-arrival) against the review title + body.
        │        │
        │        ▼  data/defect_matches_full.jsonl (1.27M tagged reviews)
        │
        └── meta_Electronics.jsonl (5.2 GB, product metadata: store/brand, title, category, price, ...)
                 │
                 ▼
            scripts/join_metadata.py
            Collects the small set of parent_asins actually referenced by the
            tagged reviews, then does a single streaming pass over the metadata
            file to attach brand (store), product title, and category — 100%
            match rate, no metadata file ever fully loaded into memory.
                 │
                 ▼  data/defect_matches_joined_full.jsonl
                 │
                 ▼
            scripts/build_matrix.py
            Aggregates into brand x category and product x category pivot
            tables (counts), filtered to rows with >= 3 matched reviews.
                 │
                 ▼  data/brand_defect_matrix_full.csv (22,361 brands)
                    data/product_defect_matrix_full.csv (78,677 products)
                 │
                 ▼
            src/visualize_defects.py
            Renders the top 15 brands x 8 categories as an interactive
            Plotly heatmap (color = share of each brand's flagged reviews;
            label = raw review count).
                 │
                 ▼  reports/brand_defect_heatmap.html
```

Every stage that touches the multi-gigabyte source files streams line-by-line rather than
loading the file into pandas — this is what makes the pipeline runnable on a laptop against
a 22.6 GB input.

## Deliverables

| File | Purpose |
|---|---|
| [`scripts/inspect_data.py`](scripts/inspect_data.py) | Streaming structural inspection of the metadata file (record count, field coverage, sample records). |
| [`scripts/field_stats.py`](scripts/field_stats.py) | Null-rate and category-distribution report for product metadata. |
| [`scripts/defect_scan.py`](scripts/defect_scan.py) | Streams the review-level file, filters to rating ≤ 3, tags reviews against the defect-keyword taxonomy. Supports `--limit` for sample runs. |
| [`scripts/join_metadata.py`](scripts/join_metadata.py) | Joins tagged reviews to product metadata (brand, title, category) via `parent_asin`. |
| [`scripts/build_matrix.py`](scripts/build_matrix.py) | Builds the brand x category and product x category defect-count matrices as CSV. |
| [`src/visualize_defects.py`](src/visualize_defects.py) | Generates the interactive Plotly heatmap report from the brand matrix. |
| [`reports/brand_defect_heatmap.html`](reports/brand_defect_heatmap.html) | **Key deliverable** — self-contained interactive heatmap of the top 15 brands' defect profiles, with hover detail on exact counts and category share. |

## Setup

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env   # then edit DATA_PATH / REVIEWS_PATH to point at your local jsonl files
```

## Data

This repo does **not** commit the raw dataset (multi-GB, gitignored under `data/`). Both files
come from the Amazon Reviews 2023 (McAuley Lab) dataset, Electronics category:

- `meta_Electronics.jsonl` — product **metadata** (title, description, price, images, category, store/brand, aggregate `average_rating` / `rating_number`). Path set via `DATA_PATH`.
- `Electronics.jsonl` — **review-level** data (per-review rating, title, text, verified purchase). Path set via `REVIEWS_PATH`.

## Usage

```bash
# Inspect the metadata file's structure and field coverage
python scripts/inspect_data.py
python scripts/field_stats.py

# Run the defect-scan pipeline end to end (sample first, then full)
python scripts/defect_scan.py --limit 500000 --output data/defect_matches_sample.jsonl
python scripts/defect_scan.py --output data/defect_matches_full.jsonl

# Join to metadata and build the matrices
python scripts/join_metadata.py --matches data/defect_matches_full.jsonl --output data/defect_matches_joined_full.jsonl
python scripts/build_matrix.py --input data/defect_matches_joined_full.jsonl \
    --brand-output data/brand_defect_matrix_full.csv \
    --product-output data/product_defect_matrix_full.csv

# Generate the interactive heatmap
python src/visualize_defects.py --input data/brand_defect_matrix_full.csv --top 15
```

## Project Structure

```
scripts/    - pipeline stages: inspection, defect scan, metadata join, matrix build
src/        - visualization / reporting code
reports/    - generated HTML reports (interactive heatmap)
data/       - local-only data folder, inputs and generated intermediates (gitignored)
```

## Status

Pipeline complete: defect-scan → metadata-join → brand/product matrices → interactive
heatmap, validated on a 500K-review sample and then run against the full 43.9M-review file.
