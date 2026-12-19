#!/usr/bin/env python3
"""Content decay report.

Compares the trailing 6 months of click data to the previous 6 months on the
same GSC export. A decaying page is one whose clicks fell more than `--drop-pct`
percent. When --ga4-csv is supplied, decay severity is also ranked by lost
revenue (revenue_per_session * lost_clicks).

The GSC export must include a `Date` column. Pages without enough date
coverage are skipped.

Usage:
    python decay.py --gsc-csv gsc_page_16mo.csv \
        --ga4-csv ga4_pages_16mo.csv \
        --out-dir output/ [--drop-pct 20]
"""

import argparse
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

THIS_DIR = Path(__file__).parent
sys.path.insert(0, str(THIS_DIR))
from _common import read_gsc_csv, read_ga4_csv, normalize_path, write_csv  # noqa: E402
from _gsc_export import detect_input_shape, list_bundle_files, shape_message  # noqa: E402


def _write_unsupported_summary(out_dir, shape, files):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    msg = ("# Content decay - summary\n\n"
           f"- Input shape: **{shape}**\n"
           "- decay rows: **0** (analysis not supported on this input)\n\n"
           "## Why\n\n"
           "Decay analysis requires a CSV that includes a `Date` column and "
           "page-level data so we can compare clicks period-over-period per "
           "page. The Search Console Performance UI export does not provide a "
           "joined query x page x date dataset - it ships separate single-dimension "
           "CSVs.\n\n"
           f"{shape_message(shape, files)}\n\n"
           "## Fix\n\n"
           "Use the GSC API or BigQuery export to produce a joined CSV. See "
           "`GSC-GA4-SETUP.md` -> Section 1.B for both setup paths.")
    (Path(out_dir) / "decay.csv").write_text(
        "page,top_query,clicks_recent_6mo,clicks_prior_6mo,drop_pct,"
        "ga4_sessions_total,ga4_revenue_total,lost_revenue_estimate,"
        "recommended_action\n", encoding="utf-8")
    (Path(out_dir) / "decay_summary.md").write_text(msg, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsc-csv", required=True)
    ap.add_argument("--ga4-csv", default=None)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--drop-pct", type=float, default=20.0,
                    help="minimum click drop percent to flag (default 20)")
    args = ap.parse_args()

    # Decay needs Date dimension. Detect shape and bail early with a clear
    # explanation if the input doesn't have it.
    shape = detect_input_shape(args.gsc_csv)
    files = list_bundle_files(args.gsc_csv) if shape == "ui_bundle" else None
    print(f"input shape: {shape}", file=sys.stderr)
    if shape in ("queries_only", "pages_only", "ui_bundle"):
        print(shape_message(shape, files), file=sys.stderr)
        print("WARN: decay analysis NOT supported on this input shape. "
              "Writing summary and exiting.", file=sys.stderr)
        _write_unsupported_summary(args.out_dir, shape, files)
        return

    now = datetime.now(timezone.utc)
    boundary = now - timedelta(days=180)
    early = now - timedelta(days=365)

    by_page_h1 = defaultdict(lambda: {"clicks": 0.0, "impressions": 0.0,
                                       "queries": defaultdict(float)})
    by_page_h2 = defaultdict(lambda: {"clicks": 0.0, "impressions": 0.0})
    skipped_no_date = 0

    for r in read_gsc_csv(args.gsc_csv):
        if not r["date"]:
            skipped_no_date += 1
            continue
        try:
            dt = datetime.fromisoformat(r["date"].replace("Z", "+00:00"))
        except ValueError:
            skipped_no_date += 1
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        page = r["page"]
        if not page:
            continue

        if dt >= boundary:
            by_page_h1[page]["clicks"] += r["clicks"]
            by_page_h1[page]["impressions"] += r["impressions"]
            if r["query"]:
                by_page_h1[page]["queries"][r["query"]] += r["clicks"]
        elif dt >= early:
            by_page_h2[page]["clicks"] += r["clicks"]
            by_page_h2[page]["impressions"] += r["impressions"]

    if skipped_no_date:
        print(f"warn: skipped {skipped_no_date} rows with missing/unparseable Date",
              file=sys.stderr)

    ga4 = read_ga4_csv(args.ga4_csv)

    rows = []
    for page in set(list(by_page_h1) + list(by_page_h2)):
        c1 = by_page_h1[page]["clicks"]
        c2 = by_page_h2[page]["clicks"]
        if c2 < 5:
            continue
        drop_pct = round(100 * (c2 - c1) / c2, 1) if c2 else None
        if drop_pct is None or drop_pct < args.drop_pct:
            continue

        q_counter = by_page_h1[page]["queries"] or by_page_h2[page]["queries"]
        top_q = max(q_counter.items(), key=lambda kv: kv[1])[0] if q_counter else None

        ga4_row = ga4.get(normalize_path(page)) or {}
        sessions = ga4_row.get("sessions") or 0
        revenue = ga4_row.get("revenue") or 0
        rev_per_session = (revenue / sessions) if sessions > 0 else 0
        lost_clicks = c2 - c1
        lost_revenue = round(rev_per_session * lost_clicks, 2)

        rows.append({
            "page":                  page,
            "top_query":             top_q,
            "clicks_recent_6mo":     int(c1),
            "clicks_prior_6mo":      int(c2),
            "drop_pct":              drop_pct,
            "ga4_sessions_total":    int(sessions),
            "ga4_revenue_total":     round(revenue, 2),
            "lost_revenue_estimate": lost_revenue,
            "recommended_action":    "refresh (not rewrite) - update stats/examples, fix broken links, re-publish dateModified",
        })

    rows.sort(key=lambda r: (-r["lost_revenue_estimate"], -r["drop_pct"]))

    out = Path(args.out_dir)
    write_csv(rows, out / "decay.csv",
              ["page", "top_query", "clicks_recent_6mo", "clicks_prior_6mo",
               "drop_pct", "ga4_sessions_total", "ga4_revenue_total",
               "lost_revenue_estimate", "recommended_action"])
    print(f"decay: {len(rows)} pages flagged -> {out}/decay.csv", file=sys.stderr)


if __name__ == "__main__":
    main()
