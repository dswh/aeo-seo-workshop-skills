#!/usr/bin/env python3
"""Backlink gap - derived from `website_details.backlinkSummary` per competitor.

The actor's `backlinks_overview`, `backlinks_list`, `linkIntersect` endpoints
return empty data for most domains in practice. The `website_details` endpoint
does return a `backlinkSummary` + `linkingWebsites` count + a list of
competitor domains.

This skill collects per-competitor backlink summary data so the user can see
which competitor has the strongest link profile. Genuine "Link Intersect"
(referring domains linking to >=2 competitors but not us) is not currently
returnable by this actor; the script emits a `note` field explaining that.

Usage:
    python backlink_gap.py --our-domain yourbrand.com \\
        --competitor-domains "competitor1.com,competitor2.com" \\
        --out output/backlink_gap.json
"""

import argparse
import json
import sys
from pathlib import Path

THIS_DIR = Path(__file__).parent
sys.path.insert(0, str(THIS_DIR))
from apify_client import cached_run, ApifyError  # noqa: E402


def _details(domain, country, cache_dir):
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
    return raw[0] if isinstance(raw, list) and raw else (raw if isinstance(raw, dict) else None)


def _summary(record, domain):
    if not record:
        return {"domain": domain, "available": False}
    return {
        "domain":            domain,
        "available":         True,
        "domain_rating":     record.get("domainRating"),
        "linking_websites":  record.get("linkingWebsites"),
        "linking_websites_delta": record.get("linkingWebsitesDelta"),
        "backlink_summary":  record.get("backlinkSummary"),
        "backlink_period":   record.get("backlinkPeriod"),
        "competitors":       [c.get("domain") for c in (record.get("competitors") or [])
                              if isinstance(c, dict) and c.get("domain")][:10],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--our-domain", required=True)
    ap.add_argument("--competitor-domains", required=True,
                    help="comma-separated competitor domains")
    ap.add_argument("--country", default=None)
    ap.add_argument("--cache-dir", default="output/cache/")
    ap.add_argument("--out", default="output/backlink_gap.json")
    args = ap.parse_args()

    competitors = [d.strip() for d in args.competitor_domains.split(",") if d.strip()]
    if not competitors:
        print("ERROR: provide at least one competitor domain", file=sys.stderr)
        sys.exit(2)

    print(f"Fetching backlink summary for our domain + {len(competitors)} competitors ...",
          file=sys.stderr)
    our = _summary(_details(args.our_domain, args.country, args.cache_dir), args.our_domain)
    competitors_summary = [_summary(_details(d, args.country, args.cache_dir), d)
                            for d in competitors]

    # Rank competitors by linking_websites count where available
    ranked = sorted(
        [c for c in competitors_summary if c.get("available")],
        key=lambda c: -((c.get("linking_websites") or 0)))

    out = {
        "our_domain":    our,
        "competitors":   competitors_summary,
        "competitors_ranked_by_link_count": [c["domain"] for c in ranked],
        "_country":      args.country,
        "note": ("True 'link intersect' (referring domains linking to >=2 competitors "
                 "but not us) requires the actor's backlinks_list endpoint to return "
                 "populated data. In practice the public actor build returns an empty "
                 "list for most domains, so this report is limited to per-competitor "
                 "summary metrics. Use a paid Ahrefs subscription's Link Intersect tool "
                 "for the full referring-domain list."),
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote backlink summary for {len(competitors_summary)} competitors -> {args.out}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
