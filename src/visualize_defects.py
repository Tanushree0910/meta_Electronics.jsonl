"""
Interactive heatmap of brand x defect-category shares, built from
data/brand_defect_matrix_full.csv (see scripts/build_matrix.py).

Color encodes each brand's *share* of its own flagged reviews that fall into
a given defect category (row-normalized to 100%), so brands of very different
review volume are directly comparable on complaint profile. Cell labels show
the underlying raw review count.

Usage:
    python src/visualize_defects.py
    python src/visualize_defects.py --top 10 --input data/brand_defect_matrix_full.csv
"""

import argparse
import math
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

# Sequential blue ramp, light -> dark (dataviz skill reference palette).
SEQUENTIAL_BLUE = [
    "#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7",
    "#3987e5", "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b",
]

CHART_SURFACE = "#fcfcfb"
INK_PRIMARY = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRIDLINE = "#e1e0d9"
FONT_FAMILY = 'system-ui, -apple-system, "Segoe UI", sans-serif'


def make_colorscale(hex_steps):
    n = len(hex_steps)
    return [[i / (n - 1), hex_steps[i]] for i in range(n)]


def main():
    parser = argparse.ArgumentParser(description="Brand x defect-category heatmap")
    parser.add_argument("--input", default="data/brand_defect_matrix_full.csv")
    parser.add_argument("--output", default="reports/brand_defect_heatmap.html")
    parser.add_argument("--top", type=int, default=15, help="Number of top brands to show (10-15 recommended)")
    args = parser.parse_args()

    in_path = Path(args.input)
    if not in_path.exists():
        raise SystemExit(f"Input file not found: {in_path}")

    df = pd.read_csv(in_path, index_col="brand")
    categories = [c for c in df.columns if c != "total"]

    df = df.sort_values("total", ascending=False).head(args.top)

    counts = df[categories]
    shares = counts.div(df["total"], axis=0) * 100  # row-normalized %

    category_labels = [c.replace("_", " ").title() for c in categories]

    zmax = max(10, math.ceil(shares.values.max() / 5) * 5)

    fig = go.Figure(
        data=go.Heatmap(
            z=shares.values,
            x=category_labels,
            y=list(df.index),
            customdata=counts.values,
            colorscale=make_colorscale(SEQUENTIAL_BLUE),
            zmin=0,
            zmax=zmax,
            xgap=3,
            ygap=3,
            hovertemplate=(
                "<b>%{y}</b><br>%{x}<br>"
                "Flagged reviews: %{customdata:,}<br>"
                "Share of brand's flagged reviews: %{z:.1f}%"
                "<extra></extra>"
            ),
            colorbar=dict(
                title=dict(text="Share of brand's<br>flagged reviews", font=dict(color=INK_SECONDARY, size=11)),
                ticksuffix="%",
                tickfont=dict(color=INK_SECONDARY, size=11),
                outlinewidth=0,
                len=0.75,
            ),
        )
    )

    # Direct-labeled counts, with text color chosen for contrast against each cell.
    for yi, brand in enumerate(df.index):
        for xi, cat in enumerate(categories):
            val = shares.iloc[yi, xi]
            normalized = val / zmax if zmax else 0
            text_color = "#ffffff" if normalized > 0.55 else INK_PRIMARY
            fig.add_annotation(
                x=category_labels[xi],
                y=brand,
                text=f"{counts.iloc[yi, xi]:,}",
                showarrow=False,
                font=dict(color=text_color, size=11, family=FONT_FAMILY),
            )

    fig.update_layout(
        title=dict(
            text=(
                f"Top {args.top} Brands — Product Defect Profile<br>"
                "<span style='font-size:12px;color:{}'>Color = share of each brand's flagged (1-3 star) "
                "reviews in that defect category · label = raw review count</span>"
            ).format(INK_SECONDARY),
            font=dict(color=INK_PRIMARY, size=18, family=FONT_FAMILY),
            x=0.02,
            xanchor="left",
        ),
        paper_bgcolor=CHART_SURFACE,
        plot_bgcolor=CHART_SURFACE,
        font=dict(family=FONT_FAMILY, color=INK_PRIMARY),
        xaxis=dict(
            side="top",
            tickfont=dict(color=INK_SECONDARY, size=12),
            showgrid=False,
            zeroline=False,
            linecolor=GRIDLINE,
        ),
        yaxis=dict(
            autorange="reversed",
            tickfont=dict(color=INK_SECONDARY, size=12),
            showgrid=False,
            zeroline=False,
            linecolor=GRIDLINE,
        ),
        margin=dict(l=140, r=40, t=120, b=40),
        height=90 * len(df) + 220,
        width=980,
    )

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(out_path, include_plotlyjs="cdn")

    print(f"Input:  {in_path}")
    print(f"Output: {out_path}")
    print(f"Brands plotted: {len(df)}")
    print(f"Categories: {', '.join(category_labels)}")


if __name__ == "__main__":
    main()
