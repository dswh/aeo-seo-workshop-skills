#!/usr/bin/env python3
"""Shared Apify Google SERP helper.

Single Apify actor used across the entire AEO + SEO skill set:
  - apify/google-search-scraper (free, $5/mo Apify credit covers ~500 queries)

Why one actor: deduplicates the patch surface across Article Writer (serp_fetcher),
Page Editor (uses serp_fetcher), Content Planner (probe_serps), and the AEO skills. Country
Bean test run showed DuckDuckGo HTML rate-limiting at ~5-10 queries - Apify
doesn't have that problem on the free tier for the volumes these skills run.

Usage:
    from _shared.apify_serp import is_available, search

    if is_available():
        result = search("best instant coffee India", country_code="in")
        # result["ok"], result["results"] = [{position, title, url, description}]

Environment:
    APIFY_TOKEN - required for is_available() to return True

Result shape (matches the SerpApi normalization in serp_fetcher.py so callers
can swap backends without changing downstream code):

    {
      "ok": True,
      "error": None,
      "source": "apify",
      "results": [
        {"position": 1, "title": "...", "url": "...", "snippet": "...",
         "displayed_url": "..."}
      ],
      "people_also_ask": ["...", "..."],
      "raw": <full first-item dict from apidojo response>
    }
"""

import os
import time

import requests

ACTOR_ID = "apify~google-search-scraper"
ENDPOINT = f"https://api.apify.com/v2/acts/{ACTOR_ID}/run-sync-get-dataset-items"
TIMEOUT = 240


def is_available() -> bool:
    return bool(os.environ.get("APIFY_TOKEN"))


def search(query: str, country_code: str = "us", language_code: str = "en",
           limit: int = 10) -> dict:
    """Run a single Google search through apify/google-search-scraper.

    Returns the unified result shape documented in this module's docstring.
    On error, returns {"ok": False, "error": "...", "results": [], "raw": None}.
    """
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        return {"ok": False, "error": "APIFY_TOKEN not set", "results": [],
                "people_also_ask": [], "raw": None, "source": "apify"}

    body = {
        "queries":          query,
        "maxPagesPerQuery": 1,
        "resultsPerPage":   limit,
        "countryCode":      country_code,
        "languageCode":     language_code,
    }

    last_err = None
    for attempt in range(3):
        try:
            r = requests.post(f"{ENDPOINT}?token={token}", json=body, timeout=TIMEOUT)
            if r.status_code == 429:
                time.sleep(4 ** attempt); continue
            r.raise_for_status()
            data = r.json()
            return _normalize(data, limit)
        except requests.HTTPError:
            last_err = f"HTTP {r.status_code}: {r.text[:240] if r is not None else ''}"
            if r is not None and r.status_code >= 500 and attempt < 2:
                time.sleep(4 ** attempt); continue
            break
        except (requests.RequestException, ValueError) as e:
            last_err = f"{type(e).__name__}: {e}"
            if attempt < 2:
                time.sleep(4 ** attempt); continue
            break
    return {"ok": False, "error": last_err or "exhausted retries", "results": [],
            "people_also_ask": [], "raw": None, "source": "apify"}


def _normalize(items, limit):
    """apify/google-search-scraper returns one item per Google results page.
    Each item carries top-level keys: searchQuery, url, organicResults,
    peopleAlsoAsk, etc. Flatten organicResults to the shape SerpApi callers expect.
    """
    if not items or not isinstance(items, list):
        return {"ok": False, "error": "empty apify response", "results": [],
                "people_also_ask": [], "raw": None, "source": "apify"}

    page = items[0]
    organic = page.get("organicResults") or []

    results = []
    for i, item in enumerate(organic[:limit], start=1):
        url = item.get("url")
        if not url:
            continue
        results.append({
            "position":      item.get("position") or i,
            "title":         item.get("title") or "",
            "url":           url,
            "snippet":       item.get("description") or item.get("snippet") or "",
            "displayed_url": item.get("displayedUrl") or "",
        })

    paa = [q.get("question") for q in (page.get("peopleAlsoAsk") or []) if q.get("question")]

    return {
        "ok": True,
        "error": None,
        "source": "apify",
        "results": results,
        "people_also_ask": paa,
        "raw": page,
    }
