#!/usr/bin/env python3
"""Find local company assets that match a topic.

Walks --assets-dir (e.g. company assets/) and returns a ranked list of
images / screenshots / logos whose filename or sibling-captions match the
topic's keywords. Output JSON is consumed by write_article.py.

Matching priority:
    1. Exact filename keyword match
    2. Match against captions.json (optional sidecar in the assets dir)
    3. Top-level "logo*", "favicon*" files always returned in a separate
       brand_assets bucket.

Usage:
    python discover_assets.py --topic "filter coffee guide" \
        --keywords "filter coffee, brewing, ratio" \
        --assets-dir "../../company assets/" \
        --out output/assets.json
"""

import argparse
import json
import re
import sys
from pathlib import Path

IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg", ".avif"}
LOGO_PATTERNS = re.compile(r"\b(logo|favicon|brandmark|wordmark)\b", re.IGNORECASE)


def _tokenize(s):
    return [t for t in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(t) > 2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", required=True)
    ap.add_argument("--keywords", default="",
                    help="comma-separated extra keywords to weight (e.g. cluster member terms)")
    ap.add_argument("--assets-dir", required=True)
    ap.add_argument("--out", default="output/assets.json")
    ap.add_argument("--top", type=int, default=8)
    args = ap.parse_args()

    root = Path(args.assets_dir)
    if not root.exists():
        print(f"ERROR: assets dir does not exist: {root}", file=sys.stderr)
        sys.exit(2)

    captions_path = root / "captions.json"
    captions = {}
    if captions_path.exists():
        try:
            captions = json.loads(captions_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print(f"warn: {captions_path} is not valid JSON; ignoring", file=sys.stderr)

    topic_tokens = set(_tokenize(args.topic + " " + args.keywords))

    matches = []
    brand_assets = []
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in IMG_EXTS:
            continue
        name = p.name
        rel = str(p.relative_to(root))
        if LOGO_PATTERNS.search(name):
            brand_assets.append({"path": str(p), "rel": rel, "kind": "logo_or_brand"})
            continue
        caption = captions.get(name) or captions.get(rel) or ""
        haystack = set(_tokenize(name)) | set(_tokenize(caption)) | set(_tokenize(p.parent.name))
        overlap = topic_tokens & haystack
        if not overlap:
            continue
        score = len(overlap) + (2 if caption else 0)
        matches.append({
            "path": str(p),
            "rel": rel,
            "score": score,
            "matched_tokens": sorted(overlap),
            "caption": caption or None,
            "suggested_alt": caption or " ".join(sorted(overlap)),
        })

    matches.sort(key=lambda m: -m["score"])
    matches = matches[: args.top]

    out = {
        "topic": args.topic,
        "assets_dir": str(root),
        "matched_assets": matches,
        "brand_assets": brand_assets[:5],
        "_count_matched": len(matches),
        "_count_brand": len(brand_assets),
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Found {len(matches)} matched + {len(brand_assets)} brand assets -> {args.out}",
          file=sys.stderr)
    if not matches and not brand_assets:
        print("note: no matches. The article writer will fall back to web image search "
              "or text-only output.", file=sys.stderr)


if __name__ == "__main__":
    main()
