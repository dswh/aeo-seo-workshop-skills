#!/usr/bin/env python3
"""Content gap report - keywords competitors rank for that we don't.

The Apify Ahrefs actor's `keyword_rank` and `linkIntersect`-style endpoints
return empty results in practice. This skill instead derives the content gap
from `website_details` for each competitor: each call returns each domain's
`topKeywords` list with positions, traffic, and volume. Keywords ranked by
>=1 competitor where our domain isn't in any competitor's top list are gap
candidates.

Output feeds Content Planner ingest_signals.py via --ahrefs-content-gap-json.

Usage:
    python content_gap.py --our-domain yourbrand.com \\
        --competitor-domains "competitor1.com,competitor2.com" \\
        --out output/content_gap.json
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

THIS_DIR = Path(__file__).parent
sys.path.insert(0, str(THIS_DIR))
from apify_client import cached_run, ApifyError  # noqa: E402


def _website_details(domain, country, cache_dir):
    payload = {"searchType": "website_details", "domain": domain}
    if country:
        payload["country"] = country
    cache_key = domain.replace("/", "_").replace(":", "_")[:80]
    cache_path = Path(cache_dir) / f"website_details__{cache_key}.json"
    try:
        raw = cached_run(payload, cache_path=cache_path)
    except ApifyError as e:
        print(f"  warn: {domain} -> {e}", file=sys.stderr)
        return None
    record = raw[0] if isinstance(raw, list) and raw else (raw if isinstance(raw, dict) else None)
    return record


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--our-domain", required=True)
    ap.add_argument("--competitor-domains", required=True,
                    help="comma-separated competitor domains")
    ap.add_argument("--country", default=None,
                    help="optional ISO country code; if omitted the search is global")
    ap.add_argument("--cache-dir", default="output/cache/")
    ap.add_argument("--out", default="output/content_gap.json")
    args = ap.parse_args()

    competitors = [d.strip() for d in args.competitor_domains.split(",") if d.strip()]
    if not competitors:
        print("ERROR: provide at least one competitor domain", file=sys.stderr)
        sys.exit(2)

    # Pull website_details for our domain (to see what we already rank for) + each competitor
    print(f"Fetching website_details for our domain + {len(competitors)} competitors ...",
          file=sys.stderr)
    our = _website_details(args.our_domain, args.country, args.cache_dir) or {}
    our_keywords = {(kw.get("keyword") or "").lower()
                    for kw in (our.get("topKeywords") or [])
                    if isinstance(kw, dict) and kw.get("keyword")}

    by_keyword = defaultdict(lambda: {"competitors": [], "best_position": None,
                                       "max_volume": 0, "max_traffic": 0})
    for d in competitors:
        rec = _website_details(d, args.country, args.cache_dir) or {}
        for kw in (rec.get("topKeywords") or []):
            if not isinstance(kw, dict):
                continue
            term = (kw.get("keyword") or "").strip().lower()
            if not term:
                continue
            entry = by_keyword[term]
            entry["competitors"].append({
                "domain":   d,
                "position": kw.get("position"),
                "volume":   kw.get("volume"),
                "traffic":  kw.get("traffic"),
            })
            pos = kw.get("position")
            if isinstance(pos, (int, float)):
                if entry["best_position"] is None or pos < entry["best_position"]:
                    entry["best_position"] = pos
            entry["max_volume"]  = max(entry["max_volume"],  kw.get("volume") or 0)
            entry["max_traffic"] = max(entry["max_traffic"], kw.get("traffic") or 0)

    # Filter to gaps: keywords we don't rank for, where >=1 competitor is in their top list
    rows = []
    for term, entry in by_keyword.items():
        if term in our_keywords:
            continue
        rows.append({
            "keyword":             term,
            "best_competitor_position": entry["best_position"],
            "max_volume":          entry["max_volume"],
            "max_traffic":         entry["max_traffic"],
            "competitor_count":    len(entry["competitors"]),
            "competitor_details":  entry["competitors"][:5],
        })
    rows.sort(key=lambda r: -((r.get("max_volume") or 0)))

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(
        json.dumps({"items": rows, "_count": len(rows),
                    "_our_domain": args.our_domain,
                    "_competitors": competitors,
                    "_country": args.country},
                   indent=2, ensure_ascii=False),
        encoding="utf-8")
    print(f"Wrote {len(rows)} content-gap keywords -> {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
