#!/usr/bin/env python3
"""
Extract existing JSON-LD blocks from a URL, diagnose missing required /
recommended fields, and (with --detect-signals) auto-detect candidate values
on the page so the generator can lift them instead of leaving REPLACE_ME tokens.

Usage:
    python extract_schema.py <url> [--out existing.json]
    python extract_schema.py <url> --diagnose [--out existing.json]
    python extract_schema.py <url> --diagnose --detect-signals [--out existing.json]
"""

import argparse
import json
import re
import sys

import requests
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (compatible; SchemaExtractor/1.0)"


# Required-vs-recommended fields per type (subset of Google's rich-results
# guidance - enough to flag the gaps that matter for richer SERP appearance).
# Keep in sync with references/schema-types.md.
REQUIRED_BY_TYPE = {
    "Article":       ["headline", "image", "datePublished", "author"],
    "BlogPosting":   ["headline", "image", "datePublished", "author"],
    "NewsArticle":   ["headline", "image", "datePublished", "author"],
    "Product":       ["name", "image", "offers"],
    "FAQPage":       ["mainEntity"],
    "HowTo":         ["name", "step"],
    "Recipe":        ["name", "image", "recipeIngredient", "recipeInstructions"],
    "VideoObject":   ["name", "description", "thumbnailUrl", "uploadDate"],
    "Event":         ["name", "startDate", "location"],
    "LocalBusiness": ["name", "address"],
    "Organization":  ["name", "url"],
    "WebSite":       ["name", "url"],
    "BreadcrumbList": ["itemListElement"],
}

RECOMMENDED_BY_TYPE = {
    "Article":       ["dateModified", "publisher"],
    "BlogPosting":   ["dateModified", "publisher"],
    "NewsArticle":   ["dateModified", "publisher"],
    # Product gaps surfaced as the #1 schema finding for Country Bean
    "Product":       ["aggregateRating", "review", "brand", "sku", "gtin"],
    "FAQPage":       [],
    "HowTo":         ["totalTime", "estimatedCost", "tool", "supply"],
    "Recipe":        ["nutrition", "totalTime", "recipeYield", "aggregateRating"],
    "VideoObject":   ["duration", "contentUrl"],
    "Event":         ["endDate", "offers", "performer"],
    "LocalBusiness": ["telephone", "openingHours", "geo", "priceRange"],
    "Organization":  ["logo", "sameAs", "contactPoint"],
    "WebSite":       ["potentialAction"],
    "BreadcrumbList": [],
    # Often-missed enrichment - flag wherever Product is present
    "Offer":         ["priceValidUntil", "availability", "priceCurrency"],
}


def _walk_items(blocks):
    """Yield each typed item across blocks, including @graph nesting."""
    for b in blocks:
        if not b.get("ok"):
            continue
        d = b["data"]
        items = d if isinstance(d, list) else [d]
        for item in items:
            if not isinstance(item, dict):
                continue
            if "@graph" in item and isinstance(item["@graph"], list):
                for sub in item["@graph"]:
                    if isinstance(sub, dict):
                        yield sub
            else:
                yield item


def _normalize_type(t):
    """`@type` can be a string or a list. Always return a list[str]."""
    if isinstance(t, list):
        return [x for x in t if isinstance(x, str)]
    if isinstance(t, str):
        return [t]
    return []


def _diagnose(blocks):
    """For each typed item, report missing required + recommended fields."""
    diagnostics = []
    for item in _walk_items(blocks):
        for tname in _normalize_type(item.get("@type")):
            req = REQUIRED_BY_TYPE.get(tname, [])
            rec = RECOMMENDED_BY_TYPE.get(tname, [])
            missing_required = [f for f in req if f not in item]
            missing_recommended = [f for f in rec if f not in item]
            if missing_required or missing_recommended:
                diagnostics.append({
                    "type": tname,
                    "id":   item.get("@id"),
                    "name": item.get("name") or item.get("headline"),
                    "missing_required":    missing_required,
                    "missing_recommended": missing_recommended,
                })
        # Special-case: a Product with offers should also have its Offer fields enriched
        if "Product" in _normalize_type(item.get("@type")):
            offers = item.get("offers")
            offer_items = offers if isinstance(offers, list) else ([offers] if isinstance(offers, dict) else [])
            for o in offer_items:
                if not isinstance(o, dict): continue
                missing = [f for f in RECOMMENDED_BY_TYPE.get("Offer", []) if f not in o]
                if missing:
                    diagnostics.append({
                        "type": "Offer",
                        "id":   o.get("@id"),
                        "parent_product": item.get("name"),
                        "missing_required":    [],
                        "missing_recommended": missing,
                    })
    return diagnostics


def detect_page_signals(soup):
    """Best-effort auto-detection of values the generator would otherwise leave
    as REPLACE_ME. Returns a dict the recommender / generator merges in.

    Detected:
      - aggregateRating: microdata `itemprop="ratingValue"` / `reviewCount`,
        plus regex over visible text near review widgets ("4.5 out of 5",
        "324 reviews").
      - video: <video src> or first iframe matching youtube/vimeo/wistia.
      - faq_qa_candidates: question-shaped <h2|h3|button|summary> immediately
        followed by a paragraph or div answer.
    """
    out = {}

    # aggregateRating
    rating_value = None
    review_count = None
    el = soup.find(attrs={"itemprop": "ratingValue"})
    if el:
        rating_value = (el.get("content") or el.get_text(strip=True)) or None
    el = soup.find(attrs={"itemprop": "reviewCount"})
    if el:
        review_count = (el.get("content") or el.get_text(strip=True)) or None
    if not rating_value:
        text = soup.get_text(" ", strip=True)
        m = re.search(r"(\d(?:\.\d)?)\s*(?:out of|/)\s*5", text, flags=re.IGNORECASE)
        if m:
            rating_value = m.group(1)
    if not review_count:
        text = soup.get_text(" ", strip=True)
        m = re.search(r"(\d{1,6})\s+(?:reviews?|ratings?)", text, flags=re.IGNORECASE)
        if m:
            review_count = m.group(1)
    if rating_value or review_count:
        out["aggregateRating"] = {
            "ratingValue": rating_value,
            "reviewCount": review_count,
            "bestRating": "5",
            "worstRating": "1",
        }

    # video
    video_url = None
    v = soup.find("video")
    if v and v.get("src"):
        video_url = v["src"]
    if not video_url:
        for ifr in soup.find_all("iframe"):
            src = ifr.get("src") or ""
            if any(host in src for host in ("youtube.com/embed", "youtu.be",
                                             "player.vimeo.com", "fast.wistia.")):
                video_url = src
                break
    if video_url:
        out["video"] = {"contentUrl_or_embedUrl": video_url}

    # FAQ Q/A candidates
    qa_pairs = []
    for h in soup.find_all(["h2", "h3", "summary", "button"]):
        q = h.get_text(strip=True)
        if not q.endswith("?") or len(q) < 8:
            continue
        sib = h.find_next(["p", "div"])
        if not sib:
            continue
        a = sib.get_text(" ", strip=True)
        if 20 <= len(a) <= 800:
            qa_pairs.append({"q": q, "a": a[:800]})
    if qa_pairs:
        out["faq_qa_candidates"] = qa_pairs[:25]
        out["faq_eligible"] = len({p["q"].strip().lower() for p in qa_pairs}) >= 3

    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("url")
    p.add_argument("--out", default="existing.json")
    p.add_argument("--diagnose", action="store_true",
                   help="Flag missing required / recommended fields per type")
    p.add_argument("--detect-signals", action="store_true",
                   help="auto-detect aggregateRating, video embeds, and FAQ Q/A "
                        "candidates from the page so the generator does not leave "
                        "them as REPLACE_ME")
    args = p.parse_args()

    r = requests.get(args.url, headers={"User-Agent": UA}, timeout=20, allow_redirects=True)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")

    blocks = []
    for s in soup.find_all("script", type="application/ld+json"):
        raw = s.string or ""
        try:
            data = json.loads(raw)
            blocks.append({"ok": True, "data": data, "raw_length": len(raw)})
        except json.JSONDecodeError as e:
            blocks.append({"ok": False, "error": str(e), "raw_preview": raw[:300]})

    types = []
    for b in blocks:
        if not b.get("ok"):
            continue
        d = b["data"]
        items = d if isinstance(d, list) else [d]
        for item in items:
            if isinstance(item, dict):
                if "@graph" in item:
                    for sub in item["@graph"]:
                        if isinstance(sub, dict) and "@type" in sub:
                            types.extend(_normalize_type(sub["@type"]))
                elif "@type" in item:
                    types.extend(_normalize_type(item["@type"]))

    out = {
        "url": args.url,
        "final_url": r.url,
        "json_ld_blocks": blocks,
        "types_found": types,
        "block_count": len(blocks),
        "parse_errors": [b for b in blocks if not b.get("ok")],
    }
    # SPA detection: schema validators silently mis-flag JS-rendered shell
    # pages (every page reports duplicate canonical = brand homepage). Surface
    # this as a P0 finding so downstream noise doesn't dominate.
    try:
        from pathlib import Path as _P
        import sys as _sys
        _sys.path.insert(0, str(_P(__file__).resolve().parents[2]))
        from _shared.spa_detector import detect as _spa_detect
        out["spa"] = _spa_detect(r.text, args.url)
    except Exception:
        out["spa"] = {"is_spa": False}

    if args.diagnose:
        out["diagnostics"] = _diagnose(blocks)
    if args.detect_signals:
        out["page_signals"] = detect_page_signals(soup)

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    msg = f"Wrote {args.out} - types: {types or 'none'}"
    if args.diagnose:
        n_issues = len(out["diagnostics"])
        msg += f"; diagnostics: {n_issues} item(s) with missing fields"
    if args.detect_signals:
        sigs = out.get("page_signals") or {}
        sig_summary = ", ".join(k for k in ("aggregateRating", "video", "faq_qa_candidates") if k in sigs) or "none"
        msg += f"; auto-detected signals: {sig_summary}"
    print(msg, file=sys.stderr)


if __name__ == "__main__":
    main()
