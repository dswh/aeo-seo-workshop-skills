#!/usr/bin/env python3
"""Top competitor pages report - derived from `website_details`.

The actor's `top_pages` and `traffic_overview` search types return empty for
most domains in practice. The `website_details` endpoint does return the
`topKeywords` list (with traffic estimates), which we use as the proxy for
"top pages this competitor wins on."

Usage:
    python top_pages.py --domains "competitor1.com,competitor2.com" \\
        --top 20 --out output/top_competitor_pages.json
"""

import argparse
import json
import sys
from pathlib import Path

THIS_DIR = Path(__file__).parent
sys.path.insert(0, str(THIS_DIR))
from apify_client import cached_run, ApifyError  # noqa: E402


def _normalize_keyword(kw):
    """Map a topKeywords entry into a per-URL-style record (keyword as proxy
    for the page that ranks for it; the actor doesn't directly return URLs)."""
    return {
        "keyword":              kw.get("keyword"),
        "position":             kw.get("position"),
        "estimated_traffic":    kw.get("traffic"),
        "search_volume":        kw.get("volume"),
        "position_change":      kw.get("positionChange"),
        "traffic_delta":        kw.get("trafficDelta"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domains", required=True,
                    help="comma-separated competitor domains")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--country", default=None,
                    help="optional ISO country code; if omitted the search is global")
    ap.add_argument("--cache-dir", default="output/cache/")
    ap.add_argument("--out", default="output/top_competitor_pages.json")
    args = ap.parse_args()

    by_domain = {}
    for d in [x.strip() for x in args.domains.split(",") if x.strip()]:
        payload = {"searchType": "website_details", "domain": d}
        if args.country:
            payload["country"] = args.country
        cache_key = d.replace("/", "_").replace(":", "_")[:80]
        cache_path = Path(args.cache_dir) / f"website_details__{cache_key}.json"
        try:
            raw = cached_run(payload, cache_path=cache_path)
        except ApifyError as e:
            by_domain[d] = {"error": str(e)[:300]}
            continue
        record = raw[0] if isinstance(raw, list) and raw else (raw if isinstance(raw, dict) else None)
        if not record:
            by_domain[d] = {"error": "actor returned no data"}
            continue

        rows = [_normalize_keyword(kw) for kw in (record.get("topKeywords") or [])
                if isinstance(kw, dict)][: args.top]
        by_domain[d] = {
            "rows":                  rows,
            "domain_rating":         record.get("domainRating"),
            "search_traffic":        record.get("searchTraffic"),
            "search_traffic_delta":  record.get("searchTrafficDelta"),
            "traffic_value_usd":     record.get("trafficValueUsd"),
            "keywords_count":        record.get("keywordsCount"),
            "competitors":           record.get("competitors") or [],
        }
        print(f"{d}: {len(rows)} top keywords (DR {record.get('domainRating')}, "
              f"traffic {record.get('searchTraffic')})", file=sys.stderr)

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(
        json.dumps({"by_domain": by_domain,
                    "_country": args.country,
                    "_top":     args.top},
                   indent=2, ensure_ascii=False),
        encoding="utf-8")
    total = sum(len(v.get("rows") or []) for v in by_domain.values() if isinstance(v, dict))
    print(f"Wrote {total} rows across {len(by_domain)} domains -> {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
