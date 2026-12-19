#!/usr/bin/env python3
"""
Build a link graph from a crawl and identify orphans, weak hubs, and over-linked pages.

Usage:
    python link_graph.py crawl.json [--out graph.json]
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def normalize_url(u: str) -> str:
    return u.split("#")[0].rstrip("/")


# Path patterns that indicate a target is a global header/footer link, not a
# content link. Country Bean test flagged 3 "over-linked" pages (about, contact,
# homepage) - all nav. Excluding these from the over-linked alert removes the
# false positives so the user only sees content-link concentration.
_NAV_PATH_PATTERNS = (
    "/about", "/about-us", "/contact", "/contact-us", "/cart", "/checkout",
    "/login", "/account", "/register", "/signup", "/sign-in", "/sign-up",
    "/privacy", "/terms", "/legal", "/refund", "/shipping", "/policies",
    "/help", "/support", "/faq",
)


def _is_nav_target(url: str, root: str | None) -> bool:
    if not url:
        return False
    if root and url.rstrip("/") == (root or "").rstrip("/"):
        return True   # homepage = nav target by definition
    from urllib.parse import urlparse
    path = (urlparse(url).path or "").rstrip("/").lower()
    return any(path == pat or path.endswith(pat) for pat in _NAV_PATH_PATTERNS)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("crawl_json")
    p.add_argument("--out", default="graph.json")
    p.add_argument("--weak-hub-min-words", type=int, default=1500)
    p.add_argument("--weak-hub-max-outbound", type=int, default=2)
    args = p.parse_args()

    crawl = json.loads(open(args.crawl_json).read())
    pages = [p for p in crawl["pages"] if p.get("ok")]
    urls_in_crawl = {normalize_url(p["url"]) for p in pages}

    inbound = defaultdict(list)  # to_url -> [(from_url, anchor)]
    outbound = defaultdict(list)
    for page in pages:
        src = normalize_url(page["url"])
        for link in page.get("internal_links", []):
            tgt = normalize_url(link["to"])
            if tgt == src:
                continue
            outbound[src].append({"to": tgt, "anchor": link["anchor"]})
            inbound[tgt].append({"from": src, "anchor": link["anchor"]})

    # Identify root (homepage) - shortest URL among crawl
    root_candidates = [normalize_url(p["url"]) for p in pages]
    root = min(root_candidates, key=len) if root_candidates else None

    # Compute depth via BFS from root using internal links
    depth = {}
    if root:
        depth[root] = 0
        frontier = [root]
        while frontier:
            next_frontier = []
            for url in frontier:
                d = depth[url]
                for link in outbound.get(url, []):
                    t = link["to"]
                    if t in urls_in_crawl and t not in depth:
                        depth[t] = d + 1
                        next_frontier.append(t)
            frontier = next_frontier

    # Build node records
    nodes = []
    orphans = []
    weak_hubs = []
    over_linked = []
    over_linked_nav = []   # informational - nav links flagged separately so they're not treated as fixes

    for page in pages:
        url = normalize_url(page["url"])
        in_count = len(inbound.get(url, []))
        out_count = len(outbound.get(url, []))
        node = {
            "url": url,
            "title": page.get("title"),
            "word_count": page.get("word_count", 0),
            # Aliases for tools / inspectors that look for `inbound`/`outbound`.
            # `*_count` remains canonical; aliases are convenience.
            "inbound": in_count,
            "outbound": out_count,
            "inbound_count": in_count,
            "outbound_count": out_count,
            "is_nav_target": _is_nav_target(url, root),
            "depth": depth.get(url, None),
        }
        nodes.append(node)

        if url == root:
            continue

        if in_count == 0:
            orphans.append({"url": url, "title": page.get("title")})

        if (page.get("word_count", 0) >= args.weak_hub_min_words
            and out_count <= args.weak_hub_max_outbound):
            weak_hubs.append({
                "url": url,
                "word_count": page.get("word_count"),
                "outbound": out_count,
            })

    # Top-1% inbound - split into "real" over-linked content pages vs nav targets
    inbound_counts = sorted([(n["url"], n["inbound_count"]) for n in nodes], key=lambda x: -x[1])
    if inbound_counts:
        top_threshold = max(20, int(len(inbound_counts) * 0.05))
        avg = sum(x[1] for x in inbound_counts) / max(len(inbound_counts), 1)
        for url, c in inbound_counts[:top_threshold]:
            if c <= 0 or c < 5 * avg:
                continue
            entry = {"url": url, "inbound_count": c}
            if _is_nav_target(url, root):
                over_linked_nav.append(entry)   # expected nav-link concentration; not a fix target
            else:
                over_linked.append(entry)

    # Anchor distribution per target (find over-optimized exact-match)
    anchor_distribution = {}
    for tgt, links in inbound.items():
        anchors = [l["anchor"].lower() for l in links if l["anchor"]]
        if not anchors:
            continue
        counts = Counter(anchors)
        most_common, n = counts.most_common(1)[0]
        if n >= 3 and n / len(anchors) > 0.5:
            anchor_distribution[tgt] = {
                "dominant_anchor": most_common,
                "frequency": n,
                "total": len(anchors),
                "concentration_pct": round(100 * n / len(anchors), 1),
            }

    out = {
        "node_count": len(nodes),
        "orphan_count": len(orphans),
        "weak_hub_count": len(weak_hubs),
        "root": root,
        "nodes": nodes,
        "orphans": orphans,
        "weak_hubs": weak_hubs,
        "over_linked": over_linked,           # content pages with abnormal inbound concentration
        "over_linked_nav": over_linked_nav,   # nav targets - informational only, not a fix list
        "over_optimized_anchors": anchor_distribution,
    }
    Path(args.out).write_text(json.dumps(out, indent=2))
    print(f"Wrote {args.out}")
    print(f"  Nodes: {len(nodes)} | Orphans: {len(orphans)} | Weak hubs: {len(weak_hubs)} "
          f"| Over-linked (content): {len(over_linked)} | Over-linked (nav, ignored): {len(over_linked_nav)} "
          f"| Over-optimized targets: {len(anchor_distribution)}")


if __name__ == "__main__":
    main()
