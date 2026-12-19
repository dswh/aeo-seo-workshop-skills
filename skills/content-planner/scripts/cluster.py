#!/usr/bin/env python3
"""
Cluster keywords by token overlap. A starter clustering - the model should refine
by reading SERP signals (same intent, same dominant page type).

Usage:
    python cluster.py probed.json [--threshold 0.6] [--out clusters.json]
    python cluster.py candidates.json [--threshold 0.6]   # also works without SERP probing
"""

import argparse
import json
import re
import sys
from collections import Counter

STOPWORDS = {
    "a", "an", "and", "or", "the", "of", "for", "to", "in", "on", "at", "by",
    "is", "are", "was", "were", "be", "been", "vs", "with", "from", "your", "you", "my",
    "i", "we", "us", "it", "this", "that", "do", "how", "what", "why", "best", "top",
}


def stem(token: str) -> str:
    """Crude stemmer - drops common suffixes."""
    if len(token) > 4:
        for suf in ("ies", "ing", "ers", "ions", "tion", "ment", "ness", "ize", "ise", "ly", "ed", "es", "s"):
            if token.endswith(suf):
                return token[: -len(suf)]
    return token


def tokens(s: str) -> set[str]:
    raw = re.findall(r"[a-z0-9]+", s.lower())
    return {stem(t) for t in raw if t not in STOPWORDS and len(t) > 2}


def jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def cluster(keywords: list[str], threshold: float) -> list[dict]:
    """Iterative expansion: a keyword joins a cluster if it has similarity ≥ threshold
    to ANY current cluster member. Repeats until stable, so transitive matches
    (A↔B↔C with weak A↔C link) end up in the same cluster.
    """
    items = [(kw, tokens(kw)) for kw in keywords]
    n = len(items)
    cluster_of = [-1] * n  # index → cluster id

    next_id = 0
    for i in range(n):
        if cluster_of[i] != -1:
            continue
        cluster_of[i] = next_id
        # Iteratively pull in any unassigned keyword that matches any current member
        changed = True
        while changed:
            changed = False
            for j in range(n):
                if cluster_of[j] != -1:
                    continue
                for k in range(n):
                    if cluster_of[k] != next_id:
                        continue
                    if jaccard(items[j][1], items[k][1]) >= threshold:
                        cluster_of[j] = next_id
                        changed = True
                        break
        next_id += 1

    # Group
    by_cluster: dict[int, list[str]] = {}
    by_cluster_tokens: dict[int, set] = {}
    for idx, cid in enumerate(cluster_of):
        by_cluster.setdefault(cid, []).append(items[idx][0])
        by_cluster_tokens.setdefault(cid, set()).update(items[idx][1])

    clusters = []
    for cid, members in by_cluster.items():
        head = min(members, key=lambda m: (len(m.split()), len(m)))
        clusters.append({
            "head_term": head,
            "members": sorted(members, key=lambda m: (len(m.split()), len(m))),
            "size": len(members),
            "shared_tokens": sorted(by_cluster_tokens[cid]),
        })

    clusters.sort(key=lambda c: (-c["size"], c["head_term"]))
    return clusters


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input_json")
    p.add_argument("--threshold", type=float, default=0.55,
                   help="Jaccard similarity threshold (auto-tuned downwards for "
                        "small corpora unless this flag is passed explicitly)")
    p.add_argument("--out", default="clusters.json")
    p.add_argument("--min-keywords", type=int, default=10,
                   help="Refuse to cluster fewer than N inputs (clustering 2 keywords "
                        "into 2 clusters of 1 each is meaningless - Country Bean test "
                        "hit this when probe_serps was rate-limited). Set 0 to disable.")
    args = p.parse_args()
    # Detect whether --threshold was passed explicitly so auto-tune doesn't override it.
    import sys as _sys
    args.threshold_explicit = any(a.startswith("--threshold") for a in _sys.argv[1:])

    data = json.loads(open(args.input_json).read())
    # Accept either candidates.json or probed.json
    if "candidates" in data:
        keywords = data["candidates"]
    elif "probed" in data:
        keywords = [item["keyword"] for item in data["probed"]]
    elif isinstance(data, list):
        keywords = data
    else:
        print("Could not find a keyword list in input.", file=sys.stderr)
        sys.exit(2)

    if args.min_keywords > 0 and len(keywords) < args.min_keywords:
        print(f"ERROR: input has only {len(keywords)} keywords (< --min-keywords "
              f"{args.min_keywords}). Re-run probe_serps.py with Apify backend "
              f"(--source apify) for fuller data, or pass --min-keywords 0 to force.",
              file=sys.stderr)
        sys.exit(1)

    # Auto-tune the threshold for small inputs. The default 0.55 is calibrated
    # for 50+ keywords; smaller corpora need a looser threshold or every keyword
    # ends up in its own singleton cluster (real failure mode observed in the
    # glued.me run: 30 keywords -> 30 clusters at 0.55).
    threshold = args.threshold
    if not args.threshold_explicit:
        if len(keywords) < 30:
            threshold = 0.30
        elif len(keywords) < 60:
            threshold = 0.40
        if threshold != args.threshold:
            print(f"auto-tuned threshold to {threshold} for {len(keywords)} keywords "
                  f"(default 0.55 is calibrated for 60+ keywords)", file=sys.stderr)

    clusters = cluster(keywords, threshold)

    out = {
        "threshold": threshold,
        "threshold_was_auto_tuned": (threshold != args.threshold),
        "total_keywords": len(keywords),
        "cluster_count": len(clusters),
        "clusters": clusters,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(f"Wrote {len(clusters)} clusters from {len(keywords)} keywords to {args.out}")


if __name__ == "__main__":
    main()
