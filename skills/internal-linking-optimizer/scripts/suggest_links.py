#!/usr/bin/env python3
"""
Suggest contextual internal links based on TF-IDF similarity between pages,
with anchor-template detection and nav-target filtering to suppress the
noise that defeated the term-overlap-only first version.

Usage:
    python suggest_links.py crawl.json [--pairs 50] [--out suggestions.json]
    python suggest_links.py crawl.json --no-template-anchors    # drop templated anchors
"""

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

STOPWORDS = {
    "a", "an", "and", "or", "the", "of", "for", "to", "in", "on", "at", "by",
    "is", "are", "was", "were", "be", "been", "with", "from", "your", "you",
    "i", "we", "us", "it", "this", "that", "do", "how", "what", "why", "as",
    "but", "not", "no", "so", "if", "than", "then", "into", "out", "about",
    "have", "has", "had", "they", "them", "their", "our", "its", "his", "her",
    "can", "will", "would", "should", "may", "more", "most", "some", "any",
    "all", "each", "every", "one", "two", "also", "only", "just", "very",
}

# Templated-anchor patterns: ecommerce PDP titles ("Buy X Online | Brand"),
# default Shopify wording ("Add to cart"), nav strings, etc. The Country Bean
# test produced 30 suggestions of which most were "Buy [X] Online | Country Bean"
# pasted between unrelated drinkware PDPs.
_ANCHOR_TEMPLATE_PATTERNS = [
    re.compile(r"^buy\b.*\bonline\b", re.I),
    re.compile(r"\bonline\s*\|\s*", re.I),
    re.compile(r"\b(add to cart|add to bag|buy now|shop now|view details)\b", re.I),
    re.compile(r"^(home|shop|cart|checkout|menu|contact)\b", re.I),
]

# Path patterns that indicate the *target* is a global nav target - never
# recommend a contextual link to these (they already appear in the nav).
_NAV_PATH_PATTERNS = (
    "/about", "/about-us", "/contact", "/contact-us", "/cart", "/checkout",
    "/login", "/account", "/register", "/signup", "/sign-in", "/sign-up",
    "/privacy", "/terms", "/legal", "/refund", "/shipping", "/policies",
    "/help", "/support", "/faq",
)


def is_template_anchor(anchor: str) -> bool:
    a = (anchor or "").strip()
    if not a:
        return True
    return any(p.search(a) for p in _ANCHOR_TEMPLATE_PATTERNS)


def is_nav_target(url: str) -> bool:
    path = (urlparse(url).path or "").rstrip("/").lower()
    return any(path == pat or path.endswith(pat) for pat in _NAV_PATH_PATTERNS)


def tokens(text: str) -> Counter:
    raw = re.findall(r"[a-z][a-z0-9]+", text.lower())
    return Counter(t for t in raw if t not in STOPWORDS and len(t) > 3)


def build_tfidf(page_tokens: dict) -> tuple[dict, dict]:
    """Compute IDF across the corpus + per-page TF-IDF vector.

    Term-overlap (the original cosine_like) gives every shared token equal
    weight. TF-IDF down-weights tokens that appear on every page (Shopify
    boilerplate, nav strings, brand name) and up-weights distinctive tokens.
    Result: PDPs with templated descriptions stop scoring 1.0 against
    everything; the suggestions become useful.
    """
    n = max(len(page_tokens), 1)
    df = Counter()
    for toks in page_tokens.values():
        for t in toks:
            df[t] += 1
    idf = {t: math.log((1 + n) / (1 + dfi)) + 1.0 for t, dfi in df.items()}
    vectors = {}
    for url, toks in page_tokens.items():
        if not toks:
            vectors[url] = {}
            continue
        max_tf = max(toks.values())
        vectors[url] = {t: (cnt / max_tf) * idf.get(t, 1.0) for t, cnt in toks.items()}
    return vectors, idf


def cosine(a: dict, b: dict) -> float:
    if not a or not b:
        return 0.0
    common = set(a.keys()) & set(b.keys())
    if not common:
        return 0.0
    dot = sum(a[t] * b[t] for t in common)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


# GA4 reading from the shared adapter
from pathlib import Path as _PPath
import sys
_THIS = _PPath(__file__).resolve()
sys.path.insert(0, str(_THIS.parents[2]))   # skills/
from _shared.gsc_ga4 import read_ga4_csv, normalize_path  # noqa: E402


def load_ga4_weights(ga4_csv_path):
    """Thin wrapper over `_shared.gsc_ga4.read_ga4_csv`."""
    if not ga4_csv_path:
        return {}
    return read_ga4_csv(ga4_csv_path)


def _ga4_lookup(weights, full_url):
    if not weights:
        return None
    return weights.get(normalize_path(full_url))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("crawl_json")
    p.add_argument("--pairs", type=int, default=50)
    p.add_argument("--min-similarity", type=float, default=0.18)
    p.add_argument("--out", default="suggestions.json")
    p.add_argument("--no-template-anchors", action="store_true",
                   help="drop suggestions whose target title is a templated PDP anchor")
    p.add_argument("--include-nav-targets", action="store_true",
                   help="include nav targets (/about, /contact, etc.) (off by default)")
    p.add_argument("--ga4-csv", default=None,
                   help="optional GA4 page-level export CSV (sessions/conversions/revenue per "
                        "page). When provided, suggestions are re-ranked so high-converting "
                        "targets float up.")
    p.add_argument("--ga4-weight", type=float, default=0.5,
                   help="blend factor against TF-IDF similarity (0=pure TF-IDF, 1=pure GA4). Default 0.5.")
    args = p.parse_args()

    ga4_weights = load_ga4_weights(args.ga4_csv)
    if ga4_weights:
        max_conv = max((w["conversions"] for w in ga4_weights.values()), default=0) or 1
        max_rev  = max((w["revenue"]     for w in ga4_weights.values()), default=0) or 1
        max_sess = max((w["sessions"]    for w in ga4_weights.values()), default=0) or 1
        for v in ga4_weights.values():
            v["score"] = round(
                0.6 * (v["conversions"] / max_conv)
                + 0.3 * (v["revenue"] / max_rev)
                + 0.1 * (v["sessions"] / max_sess), 4)

    crawl = json.loads(open(args.crawl_json, encoding="utf-8").read())
    # Drop SPA-shell pages - every page has the same shell text, which produces
    # spurious sim=1.0 suggestions that contaminate the top of the list.
    spa_pages = [p for p in crawl.get("pages", [])
                 if (p.get("spa") or {}).get("is_spa")]
    if spa_pages:
        print(f"warn: dropping {len(spa_pages)} SPA-shell pages from link suggestions "
              f"(would produce sim=1.0 noise). Deploy SSR/SSG before re-running.",
              file=sys.stderr)
    pages = [p for p in crawl["pages"]
             if p.get("ok") and p.get("body_preview") and not (p.get("spa") or {}).get("is_spa")]

    # Tokenize once per page, then build TF-IDF vectors
    page_tokens = {p["url"]: tokens(p["body_preview"]) for p in pages}
    vectors, _ = build_tfidf(page_tokens)

    # Build set of (source, target) already linked
    already_linked = set()
    for page in pages:
        src = page["url"]
        for link in page.get("internal_links", []):
            already_linked.add((src.split("#")[0].rstrip("/"), link["to"].split("#")[0].rstrip("/")))

    suggestions = []
    suppressed_template = 0
    suppressed_nav = 0
    for src_page in pages:
        src_url = src_page["url"]
        src_vec = vectors.get(src_url) or {}
        if not src_vec:
            continue
        for tgt_page in pages:
            tgt_url = tgt_page["url"]
            if tgt_url == src_url:
                continue
            if (src_url.split("#")[0].rstrip("/"), tgt_url.split("#")[0].rstrip("/")) in already_linked:
                continue
            if not args.include_nav_targets and is_nav_target(tgt_url):
                suppressed_nav += 1
                continue
            sim = cosine(src_vec, vectors.get(tgt_url) or {})
            if sim < args.min_similarity:
                continue

            # Suggest anchor from target's title, lowercased and trimmed.
            # Truncate on word boundaries so we never cut mid-word.
            title = (tgt_page.get("title") or tgt_page.get("h1") or "").strip()
            anchor = title.split("|")[0].split("-")[0].split(" - ")[0].strip()
            if len(anchor) > 60:
                # Trim back to the last whitespace before char 57 so the cut
                # never lands inside a word.
                cut = anchor[:57].rsplit(" ", 1)[0]
                if not cut:
                    cut = anchor[:57]
                anchor = cut + "..."

            template = is_template_anchor(anchor)
            if template and args.no_template_anchors:
                suppressed_template += 1
                continue

            # Evidence: shared top tokens (by raw frequency, not TF-IDF - easier
            # for a human reviewer to skim)
            shared = sorted(set(page_tokens[src_url]) & set(page_tokens[tgt_url]),
                            key=lambda t: -(page_tokens[src_url][t] + page_tokens[tgt_url][t]))[:5]

            # GA4 join: when --ga4-csv was provided, blend the target's GA4
            # value-score (sessions+conversions+revenue, normalized to [0,1])
            # against the TF-IDF similarity. With no GA4 data, blended_score
            # collapses to similarity (preserves prior behaviour).
            tgt_ga4 = _ga4_lookup(ga4_weights, tgt_url) if ga4_weights else None
            ga4_score = (tgt_ga4 or {}).get("score") if tgt_ga4 else None
            blended = sim if ga4_score is None else (
                (1 - args.ga4_weight) * sim + args.ga4_weight * ga4_score
            )

            suggestions.append({
                "source": src_url,
                "target": tgt_url,
                "similarity": round(sim, 3),
                "ga4_score": ga4_score,
                "ga4_raw":   ({"sessions":    tgt_ga4["sessions"],
                               "conversions": tgt_ga4["conversions"],
                               "revenue":     tgt_ga4["revenue"]} if tgt_ga4 else None),
                "blended_score": round(blended, 3),
                "suggested_anchor": anchor or tgt_url,
                "is_template_anchor": template,
                "evidence_shared_terms": shared,
            })

    # Sort: non-template anchors first, then by blended score desc.
    # When no GA4 data was supplied, blended_score == similarity, so this
    # falls back to the prior TF-IDF-only ranking.
    suggestions.sort(key=lambda s: (s["is_template_anchor"], -s["blended_score"]))
    suggestions = suggestions[: args.pairs]

    out = {
        "count": len(suggestions),
        "suggestions": suggestions,
        "_meta": {
            "scoring": ("tf-idf cosine + GA4 traffic/conversion blend "
                        f"(weight={args.ga4_weight})") if ga4_weights else "tf-idf cosine",
            "ga4_pages_matched": len(ga4_weights) if ga4_weights else 0,
            "suppressed_template": suppressed_template,
            "suppressed_nav_targets": suppressed_nav,
        },
    }
    Path(args.out).write_text(json.dumps(out, indent=2))
    print(f"Wrote {len(suggestions)} suggestions to {args.out} "
          f"(suppressed {suppressed_template} template-anchor, "
          f"{suppressed_nav} nav-target)")


if __name__ == "__main__":
    main()
