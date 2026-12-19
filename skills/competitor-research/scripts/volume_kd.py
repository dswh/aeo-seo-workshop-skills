#!/usr/bin/env python3
"""Volume + KD enrichment via the Ahrefs/Apify actor.

Reads a keyword list and calls the actor's `keyword_metrics` endpoint once per
keyword. Writes volume_kd.json. Output is consumed by Content Planner ingest_signals.py
via --ahrefs-volume-json.

Actor returns per call:
    {keyword, country, difficulty, estimatedCpcUsd, searchVolume,
     serpResults[], shortage, trafficPotential, searchType}

Usage:
    python volume_kd.py --keywords-csv kws.csv --out output/volume_kd.json
    python volume_kd.py --keywords-txt kws.txt --country us
"""

import argparse
import csv
import json
import sys
from pathlib import Path

THIS_DIR = Path(__file__).parent
sys.path.insert(0, str(THIS_DIR))
from apify_client import cached_run, ApifyError  # noqa: E402


def _read_keywords(args):
    if args.keywords_csv:
        with open(args.keywords_csv, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            cmap = {k.strip().lower(): k for k in (reader.fieldnames or [])}
            col = cmap.get("keyword") or cmap.get("query") or cmap.get("term")
            if not col:
                print("ERROR: --keywords-csv needs a `keyword`/`query`/`term` column",
                      file=sys.stderr)
                sys.exit(2)
            return [r[col].strip() for r in reader if r.get(col)]
    if args.keywords_txt:
        return [line.strip() for line in
                Path(args.keywords_txt).read_text(encoding="utf-8").splitlines()
                if line.strip()]
    print("ERROR: pass --keywords-csv or --keywords-txt", file=sys.stderr)
    sys.exit(2)


def _normalize_record(raw):
    """Map actor's keyword_metrics fields to canonical fields ingest_signals.py expects."""
    return {
        "keyword":    raw.get("keyword"),
        "volume":     raw.get("searchVolume"),
        "difficulty": raw.get("difficulty"),
        "cpc":        raw.get("estimatedCpcUsd"),
        "traffic_potential": raw.get("trafficPotential"),
        "country":    raw.get("country"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keywords-csv")
    ap.add_argument("--keywords-txt")
    ap.add_argument("--country", default=None,
                    help="optional ISO country code; if omitted the search is global")
    ap.add_argument("--cache-dir", default="output/cache/")
    ap.add_argument("--out", default="output/volume_kd.json")
    args = ap.parse_args()

    keywords = _read_keywords(args)
    print(f"Fetching keyword_metrics for {len(keywords)} keywords ...", file=sys.stderr)

    items = []
    failures = []
    for i, kw in enumerate(keywords, 1):
        payload = {"searchType": "keyword_metrics", "keyword": kw}
        if args.country:
            payload["country"] = args.country
        cache_key = kw.lower().replace(" ", "_").replace("/", "_")[:80]
        cache_path = Path(args.cache_dir) / f"keyword_metrics__{cache_key}.json"
        try:
            raw = cached_run(payload, cache_path=cache_path)
        except ApifyError as e:
            failures.append({"keyword": kw, "error": str(e)[:300]})
            continue

        record = raw[0] if isinstance(raw, list) and raw else (raw if isinstance(raw, dict) else None)
        if not record or not isinstance(record, dict):
            failures.append({"keyword": kw, "error": "actor returned no data"})
            continue
        items.append(_normalize_record(record))
        if i % 5 == 0:
            print(f"  {i}/{len(keywords)} fetched", file=sys.stderr)

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(
        json.dumps({"items": items, "failures": failures, "_count": len(items)},
                   indent=2, ensure_ascii=False),
        encoding="utf-8")
    print(f"Wrote {len(items)} records ({len(failures)} failed) -> {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
