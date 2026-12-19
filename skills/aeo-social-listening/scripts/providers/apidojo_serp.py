"""Apify Google SERP adapter for the social-listening skill.

Originally targeted apidojo/google-search-scraper, but that actor is paid /
rental-only and returns demo data on free Apify plans. Switched to
apify/google-search-scraper (free) with the correct field names.

Module name kept as `apidojo_serp` so callers don't need to change.
"""

import os
import time

import requests

PROVIDER_NAME = "Apify (apify/google-search-scraper)"
ACTOR_ID = "apify~google-search-scraper"
ENDPOINT = f"https://api.apify.com/v2/acts/{ACTOR_ID}/run-sync-get-dataset-items"
TIMEOUT = 240


def is_available():
    return bool(os.environ.get("APIFY_TOKEN"))


def search(query, country_code=None, language_code="en"):
    """Run a single Google search via apify/google-search-scraper.

    Returns:
        { "ok": bool, "error": str | None, "results": [ {position, title, url,
          description, displayedUrl, ...} ], "raw": [...] }
    """
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        return {"ok": False, "error": "APIFY_TOKEN not set", "results": [], "raw": []}

    body = {
        "queries":          query,
        "maxPagesPerQuery": 1,
        "resultsPerPage":   10,
        "countryCode":      country_code,
        "languageCode":     language_code,
    }

    for attempt in range(3):
        try:
            r = requests.post(f"{ENDPOINT}?token={token}", json=body, timeout=TIMEOUT)
            if r.status_code == 429:
                wait = int(r.headers.get("Retry-After", 4 ** attempt))
                time.sleep(wait); continue
            r.raise_for_status()
            data = r.json()
            return _normalize(data)
        except requests.HTTPError as e:
            txt = r.text[:300] if r is not None else str(e)
            if r is not None and r.status_code >= 500 and attempt < 2:
                time.sleep(4 ** attempt); continue
            return {"ok": False, "error": f"HTTP {r.status_code}: {txt}", "results": [], "raw": []}
        except (requests.RequestException, ValueError) as e:
            if attempt < 2:
                time.sleep(4 ** attempt); continue
            return {"ok": False, "error": f"{type(e).__name__}: {e}", "results": [], "raw": []}
    return {"ok": False, "error": "exhausted retries", "results": [], "raw": []}


def _fix_mojibake(s):
    """Recover from cp1252 -> UTF-8 double-encoding ("Ã©" -> "é", "â–º" -> "►",
    etc.) that occasionally leaks through the apidojo actor's `displayedUrl`
    and similar string fields. We try the latin-1 -> utf-8 round-trip; if it
    fails or doesn't change the string, we keep the original.
    """
    if not isinstance(s, str) or not s:
        return s
    # Cheap signal: presence of a typical mojibake byte pair
    if not any(c in s for c in ("Ã", "â\x80", "â\x81", "Â", "ï¿½")):
        return s
    try:
        recovered = s.encode("latin-1", errors="strict").decode("utf-8", errors="strict")
        return recovered if recovered and recovered != s else s
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


def _normalize(items):
    """apify/google-search-scraper returns one item per result page; the
    organic results live nested in `organicResults`. Flatten to the same
    shape callers expect (position/title/url/description/displayed_url).
    """
    if not isinstance(items, list) or not items:
        return {"ok": False, "error": "empty response", "results": [], "raw": items}

    page = items[0]
    organic = page.get("organicResults") or []

    results = []
    for i, item in enumerate(organic[:10], start=1):
        if not item.get("url"):
            continue
        results.append({
            "position":      item.get("position") or i,
            "title":         _fix_mojibake(item.get("title")),
            "url":           item.get("url"),
            "description":   _fix_mojibake(item.get("description") or item.get("snippet")),
            "displayed_url": _fix_mojibake(item.get("displayedUrl")),
        })
    return {"ok": True, "error": None, "results": results, "raw": page}
