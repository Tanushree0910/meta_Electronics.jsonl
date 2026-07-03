# Amazon Electronics Reviews

Analysis project built on the Amazon Reviews 2023 (McAuley Lab) dataset, Electronics category.

## Data

This repo does **not** commit the raw dataset (it's multi-GB and gitignored under `data/`).

- `meta_Electronics.jsonl` — product **metadata** (title, description, price, images, category, aggregate `average_rating` / `rating_number`). This is what's currently downloaded.
- Individual review-level data (per-user text + rating) is a **separate file** from the same dataset and hasn't been added yet — needed if the project requires review text/sentiment rather than just product info.

Point the code at your local copy via the `DATA_PATH` environment variable (see `.env.example`) rather than hardcoding a path, so the repo stays portable.

## Setup

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env   # then edit DATA_PATH to point at your local jsonl file
```

## Usage

Inspect the dataset (streams the file, does not load it fully into memory):

```bash
python scripts/inspect_data.py
```

Prints record count, field coverage, and a few sample records.

## Project structure

```
scripts/    - standalone data scripts (inspection, cleaning, conversion)
src/        - reusable project code (added as the project grows)
data/       - local-only data folder (gitignored)
```

## Status

Early setup — repo scaffolded, metadata file downloaded. Next: decide the concrete analysis goal (recommendation, trend extraction, price analysis, etc.) and pull in review-level data if sentiment/text analysis is in scope.
