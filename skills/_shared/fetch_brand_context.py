#!/usr/bin/env python3
"""
Fetch a fresh brand-context snapshot from a website.

Crawls the homepage and a small set of nav-linked pages (about, products, pricing,
customers, etc., discovered via heuristics - no hardcoded paths). Extracts brand
signals any downstream skill can use: name, tagline, value prop, products, voice
samples, logo URL, social profiles.

Usage:
    python fetch_brand_context.py https://example.com [--max-pages 8] [--out brand.json]

Dependencies:
    pip install requests beautifulsoup4 lxml
"""

import argparse
import json
import re
import sys
import time
from collections import OrderedDict
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (compatible; BrandContextBot/1.0)"
TIMEOUT = 15

# Heuristic anchor-text patterns that signal high-context pages.
# Used to score candidate nav links found on the homepage - never hardcoded paths.
NAV_HINTS = OrderedDict([
    ("about",        ["about", "about us", "our story", "who we are", "company"]),
    ("product",      ["product", "products", "platform", "features", "solutions", "what we do"]),
    ("pricing",      ["pricing", "plans", "buy", "subscribe"]),
    ("customers",    ["customers", "case studies", "stories", "case study"]),
    ("contact",      ["contact", "support", "help", "locations"]),
    ("team",         ["team", "leadership", "people"]),
])

SOCIAL_HOSTS = ["linkedin.com", "twitter.com", "x.com", "facebook.com", "instagram.com",
                "youtube.com", "github.com", "tiktok.com", "pinterest.com", "crunchbase.com"]


def fetch(url: str) -> dict | None:
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT, allow_redirects=True)
        if r.status_code != 200 or "html" not in r.headers.get("content-type", "").lower():
            return None
        return {"final_url": r.url, "html": r.text}
    except requests.RequestException:
        return None


def extract_page(html: str, base_url: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    for s in soup(["script", "style", "noscript"]):
        s.decompose()

    title = soup.find("title")
    h1 = soup.find("h1")
    md = soup.find("meta", attrs={"name": "description"})
    og_title = soup.find("meta", property="og:title")
    og_desc = soup.find("meta", property="og:description")
    og_image = soup.find("meta", property="og:image")
    og_site = soup.find("meta", property="og:site_name")
    icon = soup.find("link", rel=lambda v: v and "icon" in v.lower())

    body_soup = BeautifulSoup(html, "lxml")
    for s in body_soup(["script", "style", "noscript", "header", "footer", "nav", "aside"]):
        s.decompose()
    body_text = body_soup.get_text(separator=" ", strip=True)

    return {
        "url": base_url,
        "title": title.get_text(strip=True) if title else None,
        "h1": h1.get_text(strip=True) if h1 else None,
        "meta_description": md.get("content", "").strip() if md else None,
        "og_title": og_title.get("content") if og_title else None,
        "og_description": og_desc.get("content") if og_desc else None,
        "og_image": urljoin(base_url, og_image.get("content")) if og_image else None,
        "og_site_name": og_site.get("content") if og_site else None,
        "favicon": urljoin(base_url, icon.get("href")) if icon and icon.get("href") else None,
        "body_preview": body_text[:1500],
    }


def find_nav_links(html: str, base_url: str) -> list[dict]:
    """Score outbound links by anchor text against NAV_HINTS. Returns ranked candidates."""
    soup = BeautifulSoup(html, "lxml")
    base_netloc = urlparse(base_url).netloc

    candidates: dict[str, dict] = {}
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        full = urljoin(base_url, href).split("#")[0].rstrip("/")
        if not full or urlparse(full).netloc != base_netloc:
            continue

        anchor = a.get_text(strip=True)
        if not anchor or len(anchor) > 80:
            continue

        anchor_lower = anchor.lower()
        for category, hints in NAV_HINTS.items():
            for hint in hints:
                # Word-boundary match so "abouting" doesn't match "about"
                if re.search(rf"\b{re.escape(hint)}\b", anchor_lower):
                    rec = candidates.get(full)
                    if rec is None or category not in rec["categories"]:
                        candidates.setdefault(full, {
                            "url": full, "anchor": anchor, "categories": []
                        })
                        candidates[full]["categories"].append(category)
                    break

    ranked = sorted(candidates.values(),
                    key=lambda c: -len(c["categories"]))
    return ranked


def find_social_links(html: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    links = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        for host in SOCIAL_HOSTS:
            if host in href:
                links.add(href.split("?")[0])
                break
    return sorted(links)


def synthesize_brand_facts(home: dict, others: list[dict]) -> dict:
    """Best-effort guesses for brand name, tagline, description from crawled data."""
    name = home.get("og_site_name") or (home.get("title") or "").split("|")[0].split("-")[0].split("·")[0].strip()
    tagline = home.get("h1") or home.get("og_description") or home.get("meta_description")
    description = home.get("meta_description") or home.get("og_description")

    voice_samples = [s for s in [home.get("body_preview")] + [p.get("body_preview") for p in others if p.get("url", "").endswith(("/about", "/about-us")) or "about" in (p.get("title") or "").lower()] if s]

    return {
        "brand_name": name or None,
        "tagline": tagline,
        "description": description,
        "logo_url": home.get("og_image") or home.get("favicon"),
        "voice_samples": voice_samples[:2],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("homepage")
    p.add_argument("--max-pages", type=int, default=8,
                   help="Max nav-linked pages to crawl in addition to homepage (default 8)")
    p.add_argument("--delay", type=float, default=0.4,
                   help="Polite delay between fetches (seconds)")
    p.add_argument("--out", default="brand.json")
    args = p.parse_args()

    print(f"Fetching homepage: {args.homepage}", file=sys.stderr)
    home_fetch = fetch(args.homepage)
    if not home_fetch:
        print(f"ERROR: could not fetch {args.homepage}", file=sys.stderr)
        sys.exit(1)

    home = extract_page(home_fetch["html"], home_fetch["final_url"])
    nav_candidates = find_nav_links(home_fetch["html"], home_fetch["final_url"])
    social = find_social_links(home_fetch["html"])

    other_pages = []
    seen_categories = set()
    explored = []
    for cand in nav_candidates:
        # Stop when we've sampled enough or hit the page cap
        if len(other_pages) >= args.max_pages:
            break
        # Try to diversify by category - at most 2 pages per category
        new_cats = [c for c in cand["categories"] if list(seen_categories).count(c) < 2]
        if not new_cats and seen_categories:
            continue
        time.sleep(args.delay)
        page_fetch = fetch(cand["url"])
        if not page_fetch:
            continue
        page = extract_page(page_fetch["html"], page_fetch["final_url"])
        page["nav_anchor"] = cand["anchor"]
        page["nav_categories"] = cand["categories"]
        other_pages.append(page)
        explored.append(cand["url"])
        for c in cand["categories"]:
            seen_categories.add(c)

    facts = synthesize_brand_facts(home, other_pages)

    out = {
        "homepage": home_fetch["final_url"],
        "fetched_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "brand_facts": facts,
        "social_profiles": social,
        "homepage_data": home,
        "supporting_pages": other_pages,
        "categories_covered": sorted(seen_categories),
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(f"Wrote {args.out}", file=sys.stderr)
    print(f"  Brand: {facts['brand_name']}", file=sys.stderr)
    print(f"  Pages explored: {len(other_pages)} ({sorted(seen_categories)})", file=sys.stderr)


if __name__ == "__main__":
    main()
