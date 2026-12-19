#!/usr/bin/env python3
"""
Crawl a sitemap (or list of URLs) and extract per-page data needed for link analysis.

Usage:
    python crawl_sitemap.py https://example.com/sitemap.xml [--limit 100] [--out crawl.json]
    python crawl_sitemap.py --urls urls.txt [--out crawl.json]
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (compatible; InternalLinkBot/1.0)"
TIMEOUT = 20


def parse_sitemap(url: str, depth: int = 0, max_depth: int = 3, seen: set | None = None) -> list[str]:
    """Recursively expand a sitemap (handles sitemap indexes). Capped at max_depth."""
    if seen is None:
        seen = set()
    if url in seen or depth > max_depth:
        return []
    seen.add(url)
    r = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml-xml")
    urls = []

    # Sitemap index?
    for sm in soup.find_all("sitemap"):
        loc = sm.find("loc")
        if loc and loc.text:
            try:
                urls.extend(parse_sitemap(loc.text.strip(), depth + 1, max_depth, seen))
            except requests.RequestException:
                continue
    # URL set
    for u in soup.find_all("url"):
        loc = u.find("loc")
        if loc and loc.text:
            urls.append(loc.text.strip())
    return urls


def fetch_page(url: str) -> dict | None:
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT, allow_redirects=True)
    except requests.RequestException as e:
        return {"url": url, "ok": False, "error": str(e)}

    # Capture redirect chain and HTTP status whether the final response is 200 or
    # 4xx/5xx - site_health.py needs these for redirect-chain and broken-link detection.
    redirects = [h.url for h in r.history]
    base = r.url

    if r.status_code != 200 or "html" not in r.headers.get("content-type", "").lower():
        return {
            "url": url, "final_url": base, "ok": False,
            "status": r.status_code, "redirects": redirects,
        }

    # Full-document soup for canonical / robots / og:url; "content soup" with
    # nav/footer stripped for word_count + body_preview.
    full_soup = BeautifulSoup(r.text, "lxml")
    soup = BeautifulSoup(r.text, "lxml")
    for s in soup(["script", "style", "noscript", "header", "footer", "nav", "aside"]):
        s.decompose()

    title = full_soup.find("title")
    h1 = soup.find("h1")
    text = soup.get_text(separator=" ", strip=True)

    # Canonical / OG-URL / robots - read from the full document so we don't miss
    # tags that live inside <header> (which the content-soup strips above).
    canon_tag = full_soup.find("link", rel="canonical")
    canon_href = canon_tag.get("href") if canon_tag else None
    canonical = urljoin(base, canon_href) if canon_href else None

    og_url_tag = full_soup.find("meta", property="og:url")
    og_url = og_url_tag.get("content") if og_url_tag else None
    og_url_abs = urljoin(base, og_url) if og_url else None

    robots_tag = full_soup.find("meta", attrs={"name": "robots"})
    meta_robots = (robots_tag.get("content") or "").lower().strip() if robots_tag else None

    parsed_base = urlparse(base)
    internal_links = []
    for a in full_soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        full = urljoin(base, href).split("#")[0].rstrip("/")
        if not full or urlparse(full).netloc != parsed_base.netloc:
            continue
        anchor = a.get_text(strip=True)
        internal_links.append({"to": full, "anchor": anchor or "[no anchor]"})

    # SPA detection - TF-IDF / link-graph results are nonsense on JS-rendered
    # shell pages because every page shares the same shell HTML. Tag here so
    # downstream suggest_links.py can skip / down-rank SPA pages.
    spa = {"is_spa": False}
    try:
        from pathlib import Path as _P
        import sys as _sys
        _sys.path.insert(0, str(_P(__file__).resolve().parents[2]))
        from _shared.spa_detector import detect as _spa_detect
        spa = _spa_detect(r.text, base)
    except Exception:
        pass

    return {
        "url": base,
        "requested_url":  url if url != base else None,
        "final_url":      base,
        "ok": True,
        "status": r.status_code,
        "redirects":      redirects,
        "title": title.get_text(strip=True) if title else None,
        "h1": h1.get_text(strip=True) if h1 else None,
        "canonical":      canonical,
        "og_url":         og_url_abs,
        "meta_robots":    meta_robots,
        "word_count": len(text.split()),
        "body_preview": text[:5000],
        "internal_links": internal_links,
        "spa": spa,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("sitemap", nargs="?", help="Sitemap URL")
    p.add_argument("--urls", help="Path to urls.txt with one URL per line")
    p.add_argument("--limit", type=int, default=100)
    p.add_argument("--out", default="crawl.json")
    p.add_argument("--delay", type=float, default=0.5)
    args = p.parse_args()

    if args.urls:
        targets = [line.strip() for line in Path(args.urls).read_text().splitlines() if line.strip() and not line.startswith("#")]
    elif args.sitemap:
        print(f"Parsing sitemap {args.sitemap} ...", file=sys.stderr)
        targets = parse_sitemap(args.sitemap)
    else:
        p.error("Provide a sitemap URL or --urls FILE")

    targets = targets[: args.limit]
    print(f"Crawling {len(targets)} pages ...", file=sys.stderr)

    pages = []
    for i, u in enumerate(targets, 1):
        page = fetch_page(u)
        if page:
            pages.append(page)
        if i % 10 == 0:
            print(f"  {i}/{len(targets)}", file=sys.stderr)
        time.sleep(args.delay)

    out = {
        "crawled_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "url_count": len(pages),
        "pages": pages,
    }
    Path(args.out).write_text(json.dumps(out, indent=2))
    print(f"Wrote {len(pages)} pages to {args.out}")


if __name__ == "__main__":
    main()
