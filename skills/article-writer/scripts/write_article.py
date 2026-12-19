#!/usr/bin/env python3
"""Main article writer.

Reads:
  --brief        the topic brief produced by Content Planner (or by clarify_topic.py)
  --icp-md       company docs/01-ICP.md
  --brand-md     company docs/02-Brand.md
  --assets-json  (optional) discover_assets.py output
  --images-json  (optional) find_images.py output

Writes:
  output/articles/<slug>.md   - final markdown article (frontmatter + body)

Usage:
    python write_article.py \
        --brief ../content-planner/output/topics/filter-coffee-recipe.md \
        --icp-md "../../company docs/01-ICP.md" \
        --brand-md "../../company docs/02-Brand.md" \
        --assets-json output/assets.json \
        --images-json output/web_images.json \
        --out output/articles/filter-coffee-recipe.md
"""

import argparse
import json
import re
import sys
from pathlib import Path

THIS = Path(__file__).resolve()
sys.path.insert(0, str(THIS.parent))
import _llm  # noqa: E402

PROMPT_PATH = THIS.parent.parent / "templates" / "article_writer_prompt.md"


def slugify(s):
    s = re.sub(r"[^a-z0-9\s-]", "", (s or "").lower())
    s = re.sub(r"\s+", "-", s).strip("-")
    return s[:60] or "article"


def _read_file(path):
    if path and Path(path).exists():
        return Path(path).read_text(encoding="utf-8")
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True)
    ap.add_argument("--icp-md")
    ap.add_argument("--brand-md")
    ap.add_argument("--assets-json")
    ap.add_argument("--images-json")
    ap.add_argument("--sitemap", default=None,
                    help="optional path to an Internal Links crawl.json or a plain text/CSV file with one "
                         "URL per line. Passed to the writer so internal links resolve to real URLs "
                         "instead of #TODO placeholders.")
    ap.add_argument("--out", default=None,
                    help="default: output/articles/<slug-from-brief>.md")
    ap.add_argument("--model", default=None,
                    help="override LLM model id")
    ap.add_argument("--max-tokens", type=int, default=5000)
    ap.add_argument("--temperature", type=float, default=0.4)
    args = ap.parse_args()

    if not _llm.is_available():
        print("ERROR: no LLM key set (ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY).",
              file=sys.stderr)
        sys.exit(1)

    brief_md = _read_file(args.brief)
    if not brief_md.strip():
        print(f"ERROR: brief is empty or missing: {args.brief}", file=sys.stderr)
        sys.exit(1)

    icp_md = _read_file(args.icp_md)
    brand_md = _read_file(args.brand_md)

    local_assets, local_brand = [], []
    if args.assets_json and Path(args.assets_json).exists():
        a = json.loads(Path(args.assets_json).read_text(encoding="utf-8"))
        local_assets = a.get("matched_assets") or []
        local_brand = a.get("brand_assets") or []

    web_images = []
    if args.images_json and Path(args.images_json).exists():
        wd = json.loads(Path(args.images_json).read_text(encoding="utf-8"))
        for q, payload in (wd.get("by_query") or {}).items():
            for it in (payload.get("results") or []):
                it["_for_query"] = q
                web_images.append(it)

    sitemap_urls = []
    if args.sitemap and Path(args.sitemap).exists():
        try:
            sm_text = Path(args.sitemap).read_text(encoding="utf-8")
            # If it's an Internal Links crawl.json, pull the URLs out.
            try:
                sm_data = json.loads(sm_text)
                if isinstance(sm_data, dict) and "pages" in sm_data:
                    sitemap_urls = [p.get("url") for p in sm_data["pages"]
                                     if isinstance(p, dict) and p.get("url")]
                elif isinstance(sm_data, list):
                    sitemap_urls = [u for u in sm_data if isinstance(u, str)]
            except json.JSONDecodeError:
                # Plain text / CSV: one URL per line
                sitemap_urls = [line.strip().split(",")[0]
                                 for line in sm_text.splitlines()
                                 if line.strip().startswith(("http://", "https://"))]
            sitemap_urls = sorted(set(sitemap_urls))[:500]  # cap payload size
            print(f"sitemap: loaded {len(sitemap_urls)} URLs the writer can link to",
                  file=sys.stderr)
        except OSError as e:
            print(f"warn: could not read --sitemap {args.sitemap}: {e}", file=sys.stderr)

    h1 = re.search(r"^#\s+Topic Brief\s*[-\-]\s*(.+?)\s*$", brief_md, re.MULTILINE)
    if not h1:
        h1 = re.search(r"^#\s+(.+?)\s*$", brief_md, re.MULTILINE)
    title = (h1.group(1) if h1 else "article").strip()
    out_path = Path(args.out) if args.out else Path("output/articles") / f"{slugify(title)}.md"

    system_prompt = PROMPT_PATH.read_text(encoding="utf-8")
    user_payload = {
        "brief_md":           brief_md,
        "icp_md":             icp_md or "(none provided)",
        "brand_md":           brand_md or "(none provided)",
        "local_assets":       local_assets,
        "local_brand_assets": local_brand,
        "web_images":         web_images,
        "sitemap_urls":       sitemap_urls,
    }

    print("Writing article (provider auto-pick) ...", file=sys.stderr)
    article = _llm.complete(
        system_prompt,
        json.dumps(user_payload, ensure_ascii=False),
        max_tokens=args.max_tokens,
        temperature=args.temperature,
        model=args.model,
    )
    article = (article or "").strip()
    if not article:
        print("ERROR: LLM returned empty content. Check API key + quota.", file=sys.stderr)
        sys.exit(1)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(article + "\n", encoding="utf-8")
    print(f"Article written -> {out_path}", file=sys.stderr)
    print(f"  brief={args.brief}  icp={'yes' if icp_md else 'no'}  brand={'yes' if brand_md else 'no'}",
          file=sys.stderr)
    print(f"  local_assets={len(local_assets)}  local_brand={len(local_brand)}  web_images={len(web_images)}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
