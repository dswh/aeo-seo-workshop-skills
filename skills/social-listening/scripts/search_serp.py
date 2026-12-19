#!/usr/bin/env python3
"""
Phase 2 - Run every approved query through apidojo/google-search-scraper.

For each (topic x platform x query) in the discovery plan, fire one apidojo
SERP call (first page only, 10 results), tag each result with the source query
context, and append to output/serp_results.jsonl.

Usage:
    python search_serp.py --check                 # confirm APIFY_TOKEN is set
    python search_serp.py \
        --plan output/discovery_plan.json \
        --concurrency 4 \
        --out output/serp_results.jsonl
"""

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

THIS_DIR = Path(__file__).parent
sys.path.insert(0, str(THIS_DIR))
import providers as P  # noqa: E402


def check_provider():
    print("Provider:")
    ok = P.apidojo_serp.is_available()
    print(f"  [{'OK ' if ok else ' - '}]  apidojo/google-search-scraper{'' if ok else '  (APIFY_TOKEN not set)'}")
    if not ok:
        sys.exit(1)


def estimate_cost(n_queries):
    return round(0.008 * n_queries, 2)  # apidojo ~ $0.005-0.01 per query


def run_one(topic, query, country_code):
    qid = query["id"]
    sq = query["search_query"]
    platform = query["platform"]
    started = time.time()
    res = P.apidojo_serp.search(sq, country_code=country_code)
    elapsed = round(time.time() - started, 2)

    rows = []
    if not res.get("ok"):
        rows.append({
            "row_id": f"{qid}__error",
            "topic_id": topic["id"],
            "topic_title": topic["title"],
            "query_id": qid,
            "search_query": sq,
            "platform": platform,
            "fetched_at": datetime.utcnow().isoformat() + "Z",
            "elapsed_s": elapsed,
            "ok": False,
            "error": res.get("error"),
        })
        return rows

    if not res.get("results"):
        rows.append({
            "row_id": f"{qid}__empty",
            "topic_id": topic["id"],
            "topic_title": topic["title"],
            "query_id": qid,
            "search_query": sq,
            "platform": platform,
            "fetched_at": datetime.utcnow().isoformat() + "Z",
            "elapsed_s": elapsed,
            "ok": True,
            "error": None,
            "position": None,
            "title": None,
            "url": None,
            "snippet": None,
        })
        return rows

    for r in res["results"]:
        rows.append({
            "row_id": f"{qid}__pos{r['position']}",
            "topic_id": topic["id"],
            "topic_title": topic["title"],
            "query_id": qid,
            "search_query": sq,
            "platform": platform,
            "fetched_at": datetime.utcnow().isoformat() + "Z",
            "elapsed_s": elapsed,
            "ok": True,
            "error": None,
            "position": r["position"],
            "title": r.get("title"),
            "url": r.get("url"),
            "snippet": r.get("description"),
            "displayed_url": r.get("displayed_url"),
        })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", help="path to discovery_plan.json")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--out", help="path to write JSONL")
    ap.add_argument("--check", action="store_true", help="check provider availability and exit")
    ap.add_argument("--country-code", default=None,
                    help="apidojo countryCode override; if --brand-profile is supplied, defaults "
                         "to its market_focus.geo[0]; otherwise 'us'")
    ap.add_argument("--brand-profile", default=None,
                    help="optional path to brand_profile.json - used to derive --country-code "
                         "from market_focus.geo[0] when --country-code is not given")
    ap.add_argument("--yes", action="store_true", help="skip the cost-confirmation prompt")
    ap.add_argument("--append", action="store_true", help="append to --out instead of overwriting")
    args = ap.parse_args()

    if args.check:
        check_provider(); return

    if not args.plan or not args.out:
        print("ERROR: --plan and --out are required", file=sys.stderr); sys.exit(2)

    if not P.apidojo_serp.is_available():
        print("ERROR: APIFY_TOKEN not set.", file=sys.stderr); sys.exit(1)

    with open(args.plan, encoding="utf-8") as f:
        plan = json.load(f)

    work = []
    for t in plan.get("topics") or []:
        for q in t.get("queries") or []:
            work.append((t, q))

    if not work:
        print("ERROR: plan has no queries.", file=sys.stderr); sys.exit(1)

    # Map common brand-profile geo strings to ISO 3166-1 alpha-2 codes (mirrors
    # Brand Visibility's apify_client geo map). The naive `.lower()[:2]` fails on phrases
    # like "Tier-1 metros (Mumbai/Delhi)" -> "ti" or "United States" -> "un".
    _GEO_MAP = {
        "india": "in", "in": "in",
        "united states": "us", "us": "us", "usa": "us",
        "united kingdom": "uk", "uk": "uk", "gb": "uk",
        "canada": "ca", "australia": "au", "germany": "de",
        "france": "fr", "japan": "jp", "singapore": "sg", "uae": "ae",
    }

    def _normalize_geo(raw):
        if not isinstance(raw, str): return None
        s = raw.strip().lower()
        if s in _GEO_MAP: return _GEO_MAP[s]
        first = s.split()[0] if s else ""
        if first in _GEO_MAP: return _GEO_MAP[first]
        return first[:2] if len(first) >= 2 else None

    # Auto-detect brand_profile.json sibling of --plan when --brand-profile not passed,
    # so chained Brand Visibility -> Social Listening flow works without an explicit flag.
    bp_path = args.brand_profile
    if not bp_path:
        sibling = Path(args.plan).parent / "brand_profile.json"
        if sibling.exists():
            bp_path = str(sibling)
            print(f"Auto-detected brand_profile.json at {sibling} (use --brand-profile to override).",
                  file=sys.stderr)

    cc = args.country_code
    cc_source = "--country-code"
    if not cc and bp_path and Path(bp_path).exists():
        with open(bp_path, encoding="utf-8") as f:
            bp = json.load(f)
        for geo_raw in ((bp.get("market_focus") or {}).get("geo") or []):
            mapped = _normalize_geo(geo_raw)
            if mapped:
                cc = mapped
                cc_source = f"brand_profile.market_focus.geo[0]={geo_raw!r}"
                break
    if not cc:
        cc = "us"; cc_source = "default"
    print(f"Country code: {cc}  (from {cc_source})", file=sys.stderr)

    print(f"Plan: {len(plan.get('topics') or [])} topics x queries = {len(work)} apidojo SERP calls",
          file=sys.stderr)
    print(f"Estimated cost: ~${estimate_cost(len(work)):.2f}", file=sys.stderr)
    if not args.yes:
        if not sys.stdin.isatty():
            print("ERROR: stdin is not a TTY and --yes was not passed; aborting.\n"
                  "Re-run with --yes to skip the cost-confirmation prompt.",
                  file=sys.stderr)
            sys.exit(1)
        # Flush before input so the prompt appears under buffered logging.
        print("Proceed? (y/n) ", end="", flush=True)
        try:
            ans = input().strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nNo confirmation received. Re-run with --yes.", file=sys.stderr); sys.exit(1)
        if ans != "y":
            print("Aborted.", file=sys.stderr); sys.exit(0)

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out_f = open(args.out, "a" if args.append else "w", encoding="utf-8")

    succeeded = failed = 0
    yields_per_platform = {}

    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futs = [pool.submit(run_one, t, q, cc) for t, q in work]
        for i, fut in enumerate(as_completed(futs), start=1):
            rows = fut.result()
            for row in rows:
                out_f.write(json.dumps(row, ensure_ascii=False) + "\n")
                pl = row.get("platform")
                if row.get("ok") and row.get("url"):
                    yields_per_platform[pl] = yields_per_platform.get(pl, 0) + 1
            out_f.flush()
            if any(not r.get("ok") for r in rows):
                failed += 1
            else:
                succeeded += 1
            if i % 10 == 0:
                print(f"  ... {i}/{len(work)}  ok={succeeded} fail={failed}  "
                      f"per_platform_yield={yields_per_platform}", file=sys.stderr)

    out_f.close()
    print(f"\nDone. {succeeded + failed} queries fired. ok={succeeded} fail={failed}.", file=sys.stderr)
    print(f"Per-platform raw result count: {yields_per_platform}", file=sys.stderr)
    print(f"Output -> {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
