#!/usr/bin/env python3
"""Keyword cannibalization detector.

Detects two patterns:

A) RANK SWAP - two URLs both rank in the top-10 for the same query, often
   trading positions over time. Splits CTR and confuses Google's intent
   matching. Resolution: consolidate, redirect, or split intent.

B) DEVICE SPLIT - for the same query, mobile and desktop rank DIFFERENT URLs.
   Invisible in the GSC UI without explicitly cross-referencing devices.
   Resolution: usually a responsive/template issue or a misaligned canonical.

Usage:
    python cannibalization.py --gsc-csv gsc_query_page_device.csv \
        --out-dir output/
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

THIS_DIR = Path(__file__).parent
sys.path.insert(0, str(THIS_DIR))
from _common import read_gsc_csv, write_csv  # noqa: E402
from _gsc_export import detect_input_shape, list_bundle_files, shape_message  # noqa: E402


def _write_unsupported_summary(out_dir, shape, files):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    msg = ("# Cannibalization - summary\n\n"
           f"- Input shape: **{shape}**\n"
           "- rank-swap rows: **0**\n"
           "- device-split rows: **0**\n\n"
           "## Why\n\n"
           "Cannibalization detection requires `query x page` (rank-swap) and "
           "`query x page x device` (device-split). The Search Console "
           "Performance UI export ships single-dimension CSVs that don't "
           "preserve those joins.\n\n"
           f"{shape_message(shape, files)}\n\n"
           "## Fix\n\n"
           "Use the GSC API or BigQuery export. See `GSC-GA4-SETUP.md` "
           "-> Section 1.B for setup.")
    for name in ("cannibalization_rank_swap.csv", "cannibalization_device_split.csv"):
        (Path(out_dir) / name).write_text("query\n", encoding="utf-8")
    (Path(out_dir) / "cannibalization_summary.md").write_text(msg, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsc-csv", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--min-impressions-each", type=int, default=30,
                    help="each URL must have >=N impressions for the query (default 30)")
    args = ap.parse_args()

    shape = detect_input_shape(args.gsc_csv)
    files = list_bundle_files(args.gsc_csv) if shape == "ui_bundle" else None
    print(f"input shape: {shape}", file=sys.stderr)
    if shape != "joined_csv":
        print(shape_message(shape, files), file=sys.stderr)
        print("WARN: cannibalization analysis requires joined query x page x device "
              "data. Writing summary and exiting.", file=sys.stderr)
        _write_unsupported_summary(args.out_dir, shape, files)
        return

    agg = defaultdict(lambda: defaultdict(lambda: {
        "impressions": 0.0, "clicks": 0.0, "position_sum": 0.0, "position_n": 0,
        "by_device": defaultdict(lambda: {"impressions": 0.0, "position_sum": 0.0, "position_n": 0}),
    }))

    for r in read_gsc_csv(args.gsc_csv):
        q = r["query"]
        u = r["page"]
        if not q or not u:
            continue
        e = agg[q][u]
        e["impressions"] += r["impressions"]
        e["clicks"] += r["clicks"]
        if r["position"] is not None:
            e["position_sum"] += r["position"]
            e["position_n"] += 1
        if r["device"] and r["position"] is not None:
            d = e["by_device"][r["device"]]
            d["impressions"] += r["impressions"]
            d["position_sum"] += r["position"]
            d["position_n"] += 1

    swap_rows = []
    device_rows = []

    for q, urls in agg.items():
        good = []
        for u, e in urls.items():
            if e["impressions"] >= args.min_impressions_each and e["position_n"] > 0:
                avg_pos = e["position_sum"] / e["position_n"]
                good.append((u, e, avg_pos))

        top10 = [g for g in good if g[2] <= 10]
        if len(top10) >= 2:
            top10.sort(key=lambda g: g[2])
            a_url, a_e, a_pos = top10[0]
            b_url, b_e, b_pos = top10[1]
            swap_rows.append({
                "query":              q,
                "url_a":              a_url,
                "url_a_avg_position": round(a_pos, 1),
                "url_a_impressions":  int(a_e["impressions"]),
                "url_b":              b_url,
                "url_b_avg_position": round(b_pos, 1),
                "url_b_impressions":  int(b_e["impressions"]),
                "type":               "rank_swap_top10",
                "evidence":           f"both URLs rank top-10 for '{q}' simultaneously",
                "recommended_action": "consolidate, redirect, or differentiate intent",
            })

        mobile_top = None
        desktop_top = None
        for u, e, _ in good:
            md = e["by_device"].get("mobile") or {}
            dd = e["by_device"].get("desktop") or {}
            if md.get("position_n"):
                pos = md["position_sum"] / md["position_n"]
                if mobile_top is None or pos < mobile_top[1]:
                    mobile_top = (u, pos, md["impressions"])
            if dd.get("position_n"):
                pos = dd["position_sum"] / dd["position_n"]
                if desktop_top is None or pos < desktop_top[1]:
                    desktop_top = (u, pos, dd["impressions"])
        if (mobile_top and desktop_top and mobile_top[0] != desktop_top[0]
                and mobile_top[1] <= 10 and desktop_top[1] <= 10):
            device_rows.append({
                "query":                q,
                "mobile_url":           mobile_top[0],
                "mobile_avg_position":  round(mobile_top[1], 1),
                "mobile_impressions":   int(mobile_top[2]),
                "desktop_url":          desktop_top[0],
                "desktop_avg_position": round(desktop_top[1], 1),
                "desktop_impressions":  int(desktop_top[2]),
                "type":                 "device_split",
                "evidence":             "different URL ranks on mobile vs desktop",
                "recommended_action":   "check responsive vs separate-mobile templates; verify canonical alignment across devices",
            })

    swap_rows.sort(key=lambda r: -(r["url_a_impressions"] + r["url_b_impressions"]))
    device_rows.sort(key=lambda r: -(r["mobile_impressions"] + r["desktop_impressions"]))

    out = Path(args.out_dir)
    write_csv(swap_rows, out / "cannibalization_rank_swap.csv",
              ["query", "url_a", "url_a_avg_position", "url_a_impressions",
               "url_b", "url_b_avg_position", "url_b_impressions",
               "type", "evidence", "recommended_action"])
    write_csv(device_rows, out / "cannibalization_device_split.csv",
              ["query", "mobile_url", "mobile_avg_position", "mobile_impressions",
               "desktop_url", "desktop_avg_position", "desktop_impressions",
               "type", "evidence", "recommended_action"])
    print(f"cannibalization rank-swap:    {len(swap_rows)} rows -> {out}/cannibalization_rank_swap.csv",
          file=sys.stderr)
    print(f"cannibalization device-split: {len(device_rows)} rows -> {out}/cannibalization_device_split.csv",
          file=sys.stderr)


if __name__ == "__main__":
    main()
