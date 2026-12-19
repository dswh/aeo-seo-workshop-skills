#!/usr/bin/env python3
"""Striking-distance + CTR-gap reports from a Google Search Console export.

Striking distance: queries+pages where position is 5-15 with >=N impressions.
The highest-ROI move in SEO. Pick 5-10 per cycle and rewrite title/meta/H1
to match the query intent.

CTR gap: queries+pages whose actual CTR is materially below the expected CTR
for that position. Almost always a title/meta rewrite job, not a content job.

Usage:
    python striking_distance.py --gsc-csv gsc_query_page.csv \
        --out-dir output/ [--min-impressions 100] [--ctr-ratio 0.6]
"""

import argparse
import sys
from pathlib import Path

THIS_DIR = Path(__file__).parent
sys.path.insert(0, str(THIS_DIR))
from _common import read_gsc_csv, expected_ctr, write_csv  # noqa: E402
from _gsc_export import detect_input_shape, list_bundle_files, shape_message  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsc-csv", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--min-impressions", type=int, default=100,
                    help="minimum impressions for a query+page to qualify (default 100)")
    ap.add_argument("--ctr-ratio", type=float, default=0.6,
                    help="CTR gap threshold: actual_ctr < ratio * expected_ctr (default 0.6)")
    args = ap.parse_args()

    # Detect input shape and emit a clear summary up-front so a 0-row CSV is
    # never silently confusing.
    shape = detect_input_shape(args.gsc_csv)
    files = list_bundle_files(args.gsc_csv) if shape == "ui_bundle" else None
    print(f"input shape: {shape}", file=sys.stderr)
    if shape in ("ui_bundle", "queries_only", "pages_only", "dates_only", "unknown"):
        print(shape_message(shape, files), file=sys.stderr)

    # If we got a UI bundle, route to Queries.csv (the only file with query+impr+pos signal).
    csv_path = args.gsc_csv
    if shape == "ui_bundle" and files and files.get("queries"):
        csv_path = str(files["queries"])
        print(f"reading Queries.csv from bundle: {csv_path}", file=sys.stderr)

    striking = []
    ctr_gap = []
    for r in read_gsc_csv(csv_path):
        pos = r["position"]
        impr = r["impressions"]
        if pos is None or impr < args.min_impressions:
            continue

        exp = expected_ctr(pos)
        ctr = r["ctr"]

        if 5 <= pos <= 15:
            row = {
                "query":         r["query"],
                "page":          r["page"],
                "position":      round(pos, 2),
                "impressions":   int(impr),
                "clicks":        int(r["clicks"]),
                "ctr":           round(ctr, 4) if ctr is not None else None,
                "expected_ctr":  round(exp, 4) if exp is not None else None,
                "click_uplift_to_pos3": int(impr * (expected_ctr(3) - (ctr or 0))) if ctr is not None else None,
            }
            row["priority_score"] = round(impr * (16 - pos), 1)
            striking.append(row)

        if ctr is not None and exp is not None and exp > 0 and ctr < args.ctr_ratio * exp:
            ctr_gap.append({
                "query":         r["query"],
                "page":          r["page"],
                "position":      round(pos, 2),
                "impressions":   int(impr),
                "ctr":           round(ctr, 4),
                "expected_ctr":  round(exp, 4),
                "ratio":         round(ctr / exp, 3) if exp else None,
                "missed_clicks": int(impr * (exp - ctr)),
                "suggestion":    "rewrite title + meta - content is fine, listing isn't earning the click",
            })

    striking.sort(key=lambda r: -r["priority_score"])
    ctr_gap.sort(key=lambda r: -r["missed_clicks"])

    out = Path(args.out_dir)
    write_csv(striking, out / "striking_distance.csv",
              ["query", "page", "position", "impressions", "clicks", "ctr",
               "expected_ctr", "click_uplift_to_pos3", "priority_score"])
    write_csv(ctr_gap, out / "ctr_gap.csv",
              ["query", "page", "position", "impressions", "ctr",
               "expected_ctr", "ratio", "missed_clicks", "suggestion"])

    print(f"striking_distance: {len(striking)} rows -> {out}/striking_distance.csv", file=sys.stderr)
    print(f"ctr_gap:           {len(ctr_gap)} rows -> {out}/ctr_gap.csv", file=sys.stderr)

    # Always write a short summary so a 0-row CSV is not confusing.
    summary_lines = ["# Striking distance + CTR gap - summary", ""]
    summary_lines.append(f"- Input shape: **{shape}**")
    summary_lines.append(f"- Striking-distance rows: **{len(striking)}**")
    summary_lines.append(f"- CTR-gap rows: **{len(ctr_gap)}**")
    summary_lines.append("")
    if len(striking) == 0 and len(ctr_gap) == 0:
        summary_lines.append("## Why is this empty?")
        summary_lines.append("")
        summary_lines.append(shape_message(shape, files))
        summary_lines.append("")
        if shape == "queries_only" or shape == "ui_bundle":
            summary_lines.append("If your site is small (<500 daily clicks), also try lowering "
                                  "`--min-impressions` (default 100) to 10–30. The current "
                                  "default is tuned for mid-sized sites.")
    elif len(striking) > 0:
        summary_lines.append("## Top 5 striking-distance opportunities")
        summary_lines.append("")
        summary_lines.append("| query | position | impressions | uplift to pos 3 |")
        summary_lines.append("|---|---|---|---|")
        for r in striking[:5]:
            summary_lines.append(
                f"| {r['query']} | {r['position']} | {r['impressions']} | "
                f"+{r['click_uplift_to_pos3']} clicks/mo |")
    Path(out).mkdir(parents=True, exist_ok=True)
    (out / "striking_distance_summary.md").write_text("\n".join(summary_lines), encoding="utf-8")
    print(f"summary:           {out}/striking_distance_summary.md", file=sys.stderr)


if __name__ == "__main__":
    main()
