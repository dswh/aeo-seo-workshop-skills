#!/usr/bin/env python3
"""Self-contained SERP fetch + outline extractor for the on-page optimizer.

Single keyword input. Fetches top-N organic results, extracts H2 themes,
common entities, average word count, and PAA. Writes the outlines.json shape
that compare.py reads.

Usage:
    python fetch_serp_outlines.py "filter coffee guide" --top 8 --out outlines.json
"""

import argparse
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import quote_plus, urlparse

import requests
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_5) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"

_THIS = Path(__file__).resolve()
sys.path.insert(0, str(_THIS.parents[2]))   # skills/
try:
    from _shared import apify_serp           # noqa: E402
    _APIFY_OK = True
except ImportError:
    _APIFY_OK = False

ENTITY_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "for", "to", "in", "on", "at", "by",
    "is", "are", "was", "were", "with", "from", "your", "you", "what", "how",
    "why", "when", "where", "best", "top", "guide", "review",
}


def _fetch_apify(keyword, top, country):
    res = apify_serp.search(keyword, country_code=country, limit=top)
    if not res.get("ok"):
        return [], []
    organic = [{"title": r.get("title"), "url": r.get("url"),
                "domain": urlparse(r.get("url", "")).netloc}
               for r in (res.get("results") or [])[:top]]
    return organic, res.get("people_also_ask") or []


def _fetch_serpapi(keyword, top, key):
    try:
        r = requests.get("https://serpapi.com/search.json",
                         params={"q": keyword, "engine": "google", "num": top, "api_key": key},
                         timeout=20)
        if r.status_code != 200:
            return [], []
        data = r.json()
        organic = [{"title": it.get("title"), "url": it.get("link"),
                    "domain": urlparse(it.get("link", "")).netloc}
                   for it in (data.get("organic_results") or [])[:top]]
        paa = [q.get("question") for q in (data.get("related_questions") or [])
               if q.get("question")]
        return organic, paa
    except requests.RequestException:
        return [], []


def _fetch_ddg(keyword, top):
    try:
        r = requests.get(f"https://html.duckduckgo.com/html/?q={quote_plus(keyword)}",
                         headers={"User-Agent": UA}, timeout=15)
        if r.status_code != 200:
            return [], []
        soup = BeautifulSoup(r.text, "lxml")
        organic = []
        for a in soup.select("a.result__a, h2 a")[:top]:
            href = a.get("href") or ""
            if href:
                organic.append({"title": a.get_text(strip=True),
                                "url": href,
                                "domain": urlparse(href).netloc})
        return organic, []
    except requests.RequestException:
        return [], []


_NAV_HEADING_BLOCKLIST = {
    "menu", "navigation", "nav", "footer", "header", "main menu", "primary menu",
    "products", "company", "resources", "support", "contact", "about us", "about",
    "categories", "explore", "follow us", "social", "newsletter", "subscribe",
    "search", "login", "log in", "sign up", "sign in", "get started",
    "popular posts", "recent posts", "trending", "featured", "you may also like",
    "related articles", "related", "tags", "topics", "share",
}


def _is_nav_heading(text):
    """Filter heuristic for H2/H3 elements that look like nav-bar / sidebar
    labels rather than article section titles."""
    if not text:
        return True
    lower = text.lower().strip().rstrip(":")
    if lower in _NAV_HEADING_BLOCKLIST:
        return True
    word_count = len(lower.split())
    # Single-word "Products" / "Company" / "Resources" - almost always nav.
    if word_count == 1 and len(lower) <= 12:
        return True
    return False


def _outline_from_url(url):
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=12, allow_redirects=True)
        if r.status_code != 200 or "html" not in r.headers.get("content-type", "").lower():
            return None
        soup = BeautifulSoup(r.text, "lxml")
        # Strip semantic chrome
        for s in soup(["script", "style", "noscript", "nav", "header", "footer", "aside"]):
            s.decompose()
        # Strip common chrome <div>s identified by class/id keywords.
        # Iterate over a list snapshot - decomposing a parent leaves its
        # children with attrs=None, which makes `tag.get(...)` crash on the
        # next iteration if we walk a live list.
        for tag in list(soup.find_all(True, class_=True)):
            try:
                classes = " ".join(tag.get("class") or []).lower()
            except AttributeError:
                continue  # tag was decomposed via a parent; skip silently
            if any(k in classes for k in ("sidebar", "menu", "nav", "footer",
                                            "header", "breadcrumb", "site-",
                                            "social", "subscribe")):
                try:
                    tag.decompose()
                except (AttributeError, ValueError):
                    pass
        h1 = [h.get_text(strip=True) for h in soup.find_all("h1")]
        # Drop nav-shaped H2/H3
        h2 = [h.get_text(strip=True) for h in soup.find_all("h2")
              if h.get_text(strip=True) and not _is_nav_heading(h.get_text(strip=True))]
        h3 = [h.get_text(strip=True) for h in soup.find_all("h3")
              if h.get_text(strip=True) and not _is_nav_heading(h.get_text(strip=True))]
        text = soup.get_text(" ", strip=True)
        words = text.split()
        candidates = re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,3}\b", text)
        counts = Counter(candidates)
        entities = []
        for w, c in counts.most_common(40):
            if c < 2 or len(w) <= 3 or w.lower() in ENTITY_STOPWORDS:
                continue
            entities.append(w)
            if len(entities) >= 20:
                break
        title_tag = soup.find("title")
        return {
            "url":        url,
            "title":      title_tag.get_text(strip=True) if title_tag else None,
            "headings":   {"h1": h1, "h2": h2, "h3": h3},
            "word_count": len(words),
            "entities":   entities,
        }
    except requests.RequestException:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("keyword")
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--country", default=None,
                    help="optional ISO country code; if omitted the search is global")
    ap.add_argument("--source", choices=["auto", "apify", "serpapi", "duckduckgo"], default="auto")
    ap.add_argument("--out", default="outlines.json")
    args = ap.parse_args()

    apify_available = _APIFY_OK and apify_serp.is_available()
    serpapi_key = os.environ.get("SERPAPI_KEY")
    source = args.source
    if source == "auto":
        source = "apify" if apify_available else ("serpapi" if serpapi_key else "duckduckgo")

    print(f"Fetching SERP for '{args.keyword}' via {source}", file=sys.stderr)
    if source == "apify":
        if not apify_available:
            print("ERROR: --source apify but APIFY_TOKEN not set.", file=sys.stderr)
            sys.exit(1)
        organic, paa = _fetch_apify(args.keyword, args.top, args.country)
    elif source == "serpapi":
        if not serpapi_key:
            print("ERROR: --source serpapi but SERPAPI_KEY not set.", file=sys.stderr)
            sys.exit(1)
        organic, paa = _fetch_serpapi(args.keyword, args.top, serpapi_key)
    else:
        organic, paa = _fetch_ddg(args.keyword, args.top)

    if not organic:
        print("ERROR: SERP fetch returned 0 results.", file=sys.stderr)
        sys.exit(2)

    outlines = []
    for r in organic:
        ol = _outline_from_url(r["url"])
        if ol:
            outlines.append(ol)
            time.sleep(0.4)

    if outlines:
        all_h2 = [h for o in outlines for h in (o["headings"].get("h2") or [])]
        common_h2 = [h for h, c in Counter(all_h2).most_common(20) if c >= 2]
        all_entities = [e for o in outlines for e in (o["entities"] or [])]
        common_entities = [e for e, c in Counter(all_entities).most_common(20) if c >= 2]
        avg_words = int(sum(o["word_count"] for o in outlines) / len(outlines))
    else:
        common_h2, common_entities, avg_words = [], [], 0

    out = {
        "keyword":         args.keyword,
        "source":          source,
        "top_organic":     organic,
        "outlines":        outlines,
        "people_also_ask": paa,
        "aggregate": {
            "common_h2_themes": common_h2,
            "common_entities":  common_entities,
            "avg_word_count":   avg_words,
        },
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote outlines for {len(outlines)}/{len(organic)} top results -> {args.out}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
