#!/usr/bin/env python3
"""
Fetch a single page and extract everything an on-page optimizer needs.

Usage:
    python fetch_page.py <url> [--out current.json]
"""

import argparse
import json
import re
import sys
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

UA = (
    "Mozilla/5.0 (compatible; SEOOptimizerBot/1.0; "
    "+https://example.com/bot)"
)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("url")
    p.add_argument("--out", default="current.json")
    args = p.parse_args()

    r = requests.get(args.url, headers={"User-Agent": UA}, timeout=20, allow_redirects=True)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    base = r.url

    # Strip non-content elements for body analysis
    body_soup = BeautifulSoup(r.text, "lxml")
    for s in body_soup(["script", "style", "noscript", "header", "footer", "nav", "aside"]):
        s.decompose()
    body_text = body_soup.get_text(separator=" ", strip=True)

    title = soup.find("title")
    md = soup.find("meta", attrs={"name": "description"})

    headings = {f"h{i}": [h.get_text(strip=True) for h in soup.find_all(f"h{i}")] for i in range(1, 5)}

    # Internal vs external links
    parsed = urlparse(base)
    internal, external = [], []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith(("#", "mailto:", "tel:")):
            continue
        full = urljoin(base, href)
        anchor = a.get_text(strip=True) or "[no anchor]"
        rec = {"url": full, "anchor": anchor}
        if urlparse(full).netloc == parsed.netloc:
            internal.append(rec)
        else:
            external.append(rec)

    # Schema
    schema_types = []
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(s.string or "")
            items = data if isinstance(data, list) else [data]
            for item in items:
                if isinstance(item, dict):
                    if "@graph" in item:
                        for sub in item["@graph"]:
                            if isinstance(sub, dict) and "@type" in sub:
                                schema_types.append(sub["@type"])
                    elif "@type" in item:
                        schema_types.append(item["@type"])
        except json.JSONDecodeError:
            pass

    # Naive entity extraction
    candidates = re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,3}\b", body_text)
    from collections import Counter
    counts = Counter(candidates)
    entities = [w for w, c in counts.most_common(40) if c >= 2 and len(w) > 3]

    out = {
        "url": base,
        "status": r.status_code,
        "title": {
            "text": title.get_text(strip=True) if title else None,
            "length": len(title.get_text(strip=True)) if title else 0,
        },
        "meta_description": {
            "text": md.get("content", "").strip() if md else None,
            "length": len(md.get("content", "").strip()) if md else 0,
        },
        "headings": headings,
        "word_count": len(body_text.split()),
        "internal_links": internal,
        "external_links": external,
        "schema_types": schema_types,
        "entities": entities,
        "body_preview": body_text[:1500],
    }

    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"Wrote {args.out} (word count: {out['word_count']}, internal links: {len(internal)})", file=sys.stderr)


if __name__ == "__main__":
    main()
