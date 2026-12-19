#!/usr/bin/env python3
"""Web image fallback when local company assets don't cover a topic.

Provider order (auto-pick by env var):
    PEXELS_API_KEY        -> pexels.com (free tier, 200 req/hr)
    UNSPLASH_ACCESS_KEY   -> unsplash.com (free tier, 50 req/hr)
    (none)                -> graceful no-op: emits manual-browse URLs the
                              editor can open directly.

Usage:
    python find_images.py --queries "filter coffee, hario v60, pour over" \
        --per-query 2 --out output/web_images.json
"""

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import quote_plus

import requests


def _provider():
    if os.environ.get("PEXELS_API_KEY"):
        return "pexels"
    if os.environ.get("UNSPLASH_ACCESS_KEY"):
        return "unsplash"
    return None


def _fetch_pexels(query, per_query):
    r = requests.get(
        "https://api.pexels.com/v1/search",
        params={"query": query, "per_page": per_query, "orientation": "landscape"},
        headers={"Authorization": os.environ["PEXELS_API_KEY"]},
        timeout=30,
    )
    if r.status_code != 200:
        return []
    items = r.json().get("photos") or []
    return [{
        "url":         (it.get("src") or {}).get("large") or (it.get("src") or {}).get("original"),
        "preview_url": (it.get("src") or {}).get("medium"),
        "alt":         it.get("alt") or query,
        "width":       it.get("width"),
        "height":      it.get("height"),
        "credit":      it.get("photographer"),
        "credit_url":  it.get("photographer_url"),
        "source":      "pexels",
        "license":     "Pexels (free, attribution appreciated)",
    } for it in items]


def _fetch_unsplash(query, per_query):
    r = requests.get(
        "https://api.unsplash.com/search/photos",
        params={"query": query, "per_page": per_query, "orientation": "landscape"},
        headers={"Authorization": f"Client-ID {os.environ['UNSPLASH_ACCESS_KEY']}"},
        timeout=30,
    )
    if r.status_code != 200:
        return []
    items = r.json().get("results") or []
    return [{
        "url":         (it.get("urls") or {}).get("regular"),
        "preview_url": (it.get("urls") or {}).get("small"),
        "alt":         it.get("alt_description") or query,
        "width":       it.get("width"),
        "height":      it.get("height"),
        "credit":      ((it.get("user") or {}).get("name")),
        "credit_url":  ((it.get("user") or {}).get("links") or {}).get("html"),
        "source":      "unsplash",
        "license":     "Unsplash (free; attribution required)",
    } for it in items]


def _fallback_search_urls(queries):
    """Same shape as the API providers (`results` list of dicts) so write_article.py
    sees these as ordinary candidates with `source: manual_browse_only` and skips
    embedding them as images."""
    out = {}
    for q in queries:
        out[q] = {
            "results": [{
                "url":         f"https://www.pexels.com/search/{quote_plus(q)}/",
                "preview_url": None,
                "alt":         q,
                "credit":      "(manual browse)",
                "credit_url":  None,
                "source":      "manual_browse_only",
                "license":     "no API key - editor selects manually",
                "note":        "no image-API key set; the writer should NOT embed this URL as an image.",
            }]
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queries", required=True,
                    help="comma-separated image search queries")
    ap.add_argument("--per-query", type=int, default=2)
    ap.add_argument("--out", default="output/web_images.json")
    args = ap.parse_args()

    queries = [q.strip() for q in args.queries.split(",") if q.strip()]
    provider = _provider()

    by_query = {}
    if not provider:
        print("note: no image-API key set (PEXELS_API_KEY / UNSPLASH_ACCESS_KEY); "
              "emitting manual-browse URLs only.", file=sys.stderr)
        by_query = _fallback_search_urls(queries)
    else:
        for q in queries:
            try:
                if provider == "pexels":
                    items = _fetch_pexels(q, args.per_query)
                else:
                    items = _fetch_unsplash(q, args.per_query)
                by_query[q] = {"results": items}
            except requests.RequestException as e:
                by_query[q] = {"error": str(e)[:300]}

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(
        json.dumps({"provider": provider or "none", "by_query": by_query},
                   indent=2, ensure_ascii=False),
        encoding="utf-8")
    print(f"Wrote image candidates for {len(queries)} queries -> {args.out} (provider: {provider or 'none'})",
          file=sys.stderr)


if __name__ == "__main__":
    main()
