#!/usr/bin/env python3
"""SERP probe that captures everything the planner needs.

For each candidate keyword:
  1. Run a SERP fetch (Apify preferred, then SerpApi, then DDG fallback) and
     keep top_results, top_domains, and people_also_ask.
  2. With --enrich-pages, also fetch the first 3 result URLs to collect
     common_h2, avg_word_count, and last_modified for freshness signal.

Usage:
    python probe_serps.py output/candidates.json \
        --top 5 --max 60 --enrich-pages --out output/probed.json
"""

import argparse
import json
import os
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlparse, quote_plus

import requests
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_5) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"

_THIS = Path(__file__).resolve()
sys.path.insert(0, str(_THIS.parents[2]))
try:
    from _shared import apify_serp           # noqa: E402
    _APIFY_OK = True
except ImportError:
    _APIFY_OK = False


def _serpapi_top(keyword, top, key):
    params = {"q": keyword, "engine": "google", "num": top, "api_key": key}
    try:
        r = requests.get("https://serpapi.com/search.json", params=params, timeout=20)
        if r.status_code != 200:
            return {"results": [], "people_also_ask": []}
        data = r.json()
        results = [{"title": it.get("title"), "url": it.get("link"),
                    "domain": urlparse(it.get("link", "")).netloc}
                   for it in (data.get("organic_results") or [])[:top]]
        paa = [q.get("question") for q in (data.get("related_questions") or [])
               if q.get("question")]
        return {"results": results, "people_also_ask": paa}
    except requests.RequestException:
        return {"results": [], "people_also_ask": []}


def _ddg_top(keyword, top):
    """Last-resort fallback. Returns no PAA - DDG HTML doesn't surface it."""
    try:
        r = requests.get(f"https://html.duckduckgo.com/html/?q={quote_plus(keyword)}",
                         headers={"User-Agent": UA}, timeout=15)
        if r.status_code != 200:
            return {"results": [], "people_also_ask": []}
        soup = BeautifulSoup(r.text, "lxml")
        results = []
        for a in soup.select("a.result__a, h2 a")[:top]:
            href = a.get("href") or ""
            if not href:
                continue
            results.append({"title": a.get_text(strip=True),
                            "url": href,
                            "domain": urlparse(href).netloc})
        return {"results": results, "people_also_ask": []}
    except requests.RequestException:
        return {"results": [], "people_also_ask": []}


def _apify_top(keyword, top, country):
    res = apify_serp.search(keyword, country_code=country, limit=top)
    if not res.get("ok"):
        return {"results": [], "people_also_ask": []}
    results = [{"title": r.get("title"), "url": r.get("url"),
                "domain": urlparse(r.get("url", "")).netloc}
               for r in (res.get("results") or [])[:top]]
    return {"results": results, "people_also_ask": res.get("people_also_ask") or []}


def _enrich_pages(results, max_pages=3):
    """Fetch the first N result URLs and pull H2 list + word count + last-modified.
    Best-effort, single-threaded."""
    h2s_by_page = []
    word_counts = []
    last_mods = []
    for r in results[:max_pages]:
        url = r.get("url")
        if not url:
            continue
        try:
            resp = requests.get(url, headers={"User-Agent": UA}, timeout=10, allow_redirects=True)
            if resp.status_code != 200 or "html" not in resp.headers.get("content-type", "").lower():
                continue
            soup = BeautifulSoup(resp.text, "lxml")
            for s in soup(["script", "style", "noscript", "nav", "footer", "header", "aside"]):
                s.decompose()
            h2s = [h.get_text(strip=True) for h in soup.find_all("h2") if h.get_text(strip=True)]
            h2s_by_page.append(h2s)
            text = soup.get_text(" ", strip=True)
            word_counts.append(len(text.split()))
            mod = resp.headers.get("Last-Modified")
            mod_meta = soup.find("meta", attrs={"property": "article:modified_time"})
            if not mod and mod_meta and mod_meta.get("content"):
                mod = mod_meta.get("content")
            if mod:
                try:
                    if "GMT" in mod:
                        dt = parsedate_to_datetime(mod)
                    else:
                        dt = datetime.fromisoformat(mod.replace("Z", "+00:00"))
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    last_mods.append(dt)
                except (TypeError, ValueError):
                    pass
        except requests.RequestException:
            continue

    common_h2 = []
    if h2s_by_page:
        flat = [h for page in h2s_by_page for h in page]
        common_h2 = [h for h, c in Counter(flat).most_common(10) if c >= 2]
    avg_words = int(sum(word_counts) / len(word_counts)) if word_counts else None
    oldest = min(last_mods) if last_mods else None
    age_days = (datetime.now(timezone.utc) - oldest).days if oldest else None
    return {
        "common_h2":           common_h2,
        "avg_word_count":      avg_words,
        "oldest_top_age_days": age_days,
        "stale_top_count":     sum(1 for d in last_mods
                                    if (datetime.now(timezone.utc) - d).days > 365),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("candidates_json")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--max", type=int, default=60,
                    help="cap candidates probed (cost control); default 60")
    ap.add_argument("--out", default="output/probed.json")
    ap.add_argument("--source", choices=["auto", "apify", "serpapi", "duckduckgo"], default="auto")
    ap.add_argument("--country", default="us",
                    help="ISO country code passed to the SERP source (default 'us'). "
                         "Apify's actor returns 0 results when country_code is null, "
                         "so we default to 'us' rather than 'global'.")
    ap.add_argument("--enrich-pages", action="store_true",
                    help="also fetch the first 3 result URLs to extract H2 themes, "
                         "average word count, and freshness signals")
    args = ap.parse_args()

    cands = json.loads(Path(args.candidates_json).read_text(encoding="utf-8"))
    keywords = (cands.get("candidates") or [])[: args.max]
    serpapi_key = os.environ.get("SERPAPI_KEY")
    apify_available = _APIFY_OK and apify_serp.is_available()

    source = args.source
    if source == "auto":
        source = "apify" if apify_available else ("serpapi" if serpapi_key else "duckduckgo")
    if source == "apify" and not apify_available:
        print("ERROR: --source apify but APIFY_TOKEN not set.", file=sys.stderr)
        sys.exit(1)
    if source == "serpapi" and not serpapi_key:
        print("ERROR: --source serpapi but SERPAPI_KEY not set.", file=sys.stderr)
        sys.exit(1)
    if source == "duckduckgo":
        print("WARN: DDG fallback returns no PAA. Set APIFY_TOKEN or SERPAPI_KEY for richer briefs.",
              file=sys.stderr)

    print(f"Probing {len(keywords)} keywords via {source} (enrich-pages={args.enrich_pages}) ...",
          file=sys.stderr)

    probed = []
    for i, kw in enumerate(keywords, 1):
        if source == "apify":
            res = _apify_top(kw, args.top, args.country)
            time.sleep(0.05)
        elif source == "serpapi":
            res = _serpapi_top(kw, args.top, serpapi_key)
            time.sleep(0.05)
        else:
            res = _ddg_top(kw, args.top)
            time.sleep(0.4)

        if not res["results"]:
            continue

        record = {
            "keyword":         kw,
            "top_results":     res["results"],
            "top_domains":     list(dict.fromkeys(r["domain"] for r in res["results"] if r.get("domain"))),
            "people_also_ask": res["people_also_ask"],
            "result_count":    len(res["results"]),
        }
        if args.enrich_pages:
            record.update(_enrich_pages(res["results"], max_pages=3))

        probed.append(record)
        # Log every 5 keywords so small inputs don't look hung.
        if i % 5 == 0 or i == len(keywords):
            print(f"  {i}/{len(keywords)} probed", file=sys.stderr)

    out = {
        "source":        source,
        "probed_count":  len(probed),
        "skipped_count": len(keywords) - len(probed),
        "probed":        probed,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(probed)} probed keywords to {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
