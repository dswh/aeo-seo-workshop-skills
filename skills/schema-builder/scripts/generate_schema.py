#!/usr/bin/env python3
"""Generate JSON-LD schema for a URL via LLM, grounded in the page's actual HTML.

Inputs:
  - URL (or path to extract_schema.py output JSON)
  - Optional --type override (Article, Product, FAQPage, etc.)
  - Optional --signals path to a `page_signals` JSON (from extract_schema.py
    --detect-signals) so the LLM can lift real ratings / video URLs / FAQ
    Q/A pairs instead of leaving REPLACE_ME tokens.

Output:
  - JSON file with one or more JSON-LD blocks ready to drop into a `<script
    type="application/ld+json">` tag.

The LLM is instructed to fill every Google-required and recommended field it
can ground in the page text, and to use `REPLACE_ME` only for fields that
genuinely cannot be derived from the input. A second pass through
`validate_schema.py --strict` is the right next step before publishing.

Usage:
    python generate_schema.py https://example.com/blog/post --out blog_schema.json
    python generate_schema.py https://example.com/ --type SoftwareApplication --out home.json
    python generate_schema.py --from-extract home_existing.json --out home_schema.json
"""

import argparse
import json
import re
import sys
from pathlib import Path

import requests
from bs4 import BeautifulSoup

THIS = Path(__file__).resolve()
# Reuse Article Writer's tiny LLM helper so we get the cascading provider fallback for free.
sys.path.insert(0, str(THIS.parents[2] / "article-writer" / "scripts"))
import _llm  # noqa: E402

UA = "Mozilla/5.0 (compatible; SchemaGenerator/1.0)"

PROMPT = """You are an SEO/AEO schema-markup engineer. Given an HTML page (text +
existing JSON-LD if present + auto-detected page signals), produce one or more
JSON-LD blocks that Google's Rich Results test would accept.

Rules:
1. Output STRICT JSON - a single object with key `blocks`, value = list of
   JSON-LD blocks (each block is a dict with `@context` and `@type`). No prose,
   no markdown fences.
2. Pick the right `@type` based on the page (Article/BlogPosting for blog
   posts, Product for product pages, SoftwareApplication for app marketing
   pages, FAQPage where there are >=3 Q/A pairs, HowTo for step-by-step, etc.).
3. Fill every Google-required field you can ground in the input. For dates use
   ISO 8601 (YYYY-MM-DD or full RFC 3339). For URLs use the absolute form.
4. Recommended fields: fill when grounded; otherwise use the literal string
   "REPLACE_ME" so Schema Builder's validator can flag the gap. NEVER hallucinate
   facts (made-up author names, fake review counts, invented prices).
5. If page_signals.aggregateRating is present, use those values verbatim. If
   page_signals.video is present, emit a VideoObject block. If
   page_signals.faq_qa_candidates has >=3 unique questions with non-trivial
   answers, emit a FAQPage block.
6. Wherever the page already has a JSON-LD block of a given type, build on it
   (don't drop fields the page already has).

USER PAYLOAD will contain:
{
  "url": "...",
  "type_override": "Article" | null,
  "html_excerpt": "...",            // first ~6000 chars of the rendered page text
  "existing_schema_types": [...],   // types already present on the page
  "existing_blocks": [...],         // verbatim existing JSON-LD
  "page_signals": {...} | null      // from extract_schema.py --detect-signals
}

Return only:
{"blocks": [...]}
"""


def _fetch(url):
    r = requests.get(url, headers={"User-Agent": UA}, timeout=30, allow_redirects=True)
    r.raise_for_status()
    return r


def _extract_existing(html, base_url):
    soup = BeautifulSoup(html, "lxml")
    blocks = []
    types = []
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(s.string or "")
            blocks.append(data)
            if isinstance(data, dict):
                t = data.get("@type")
                if isinstance(t, str):
                    types.append(t)
                elif isinstance(t, list):
                    types.extend(x for x in t if isinstance(x, str))
        except (json.JSONDecodeError, TypeError):
            continue
    # Strip scripts/styles/nav for a clean text excerpt
    for s in soup(["script", "style", "noscript", "nav", "header", "footer", "aside"]):
        s.decompose()
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    return {"text_excerpt": text[:6000], "existing_blocks": blocks,
            "existing_types": sorted(set(types))}


def main():
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("url", nargs="?", default=None)
    src.add_argument("--from-extract", help="path to a previously-saved extract_schema.py output JSON")
    ap.add_argument("--type", default=None,
                    help="optional @type override (Article, Product, FAQPage, ...)")
    ap.add_argument("--signals", default=None,
                    help="optional path to a JSON with `page_signals` (extract_schema.py --detect-signals)")
    ap.add_argument("--out", default="schema.json")
    args = ap.parse_args()

    if not _llm.is_available():
        print("ERROR: no LLM key set (ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY).",
              file=sys.stderr)
        sys.exit(1)

    if args.from_extract:
        data = json.loads(Path(args.from_extract).read_text(encoding="utf-8"))
        url = data.get("url") or data.get("final_url") or "(unknown)"
        existing_blocks = [b.get("data") for b in (data.get("json_ld_blocks") or [])
                            if isinstance(b, dict) and b.get("ok") and "data" in b]
        existing_types = data.get("types_found") or []
        # Re-fetch just for the text excerpt (we don't trust the extract to have body text)
        try:
            r = _fetch(url)
            text_excerpt = re.sub(r"\s+", " ", BeautifulSoup(r.text, "lxml").get_text(" ", strip=True))[:6000]
        except requests.RequestException as e:
            print(f"warn: couldn't re-fetch {url} for text excerpt: {e}", file=sys.stderr)
            text_excerpt = "(could not re-fetch page; relying on existing schema only)"
        signals = data.get("page_signals")
    else:
        url = args.url
        r = _fetch(url)
        ex = _extract_existing(r.text, url)
        text_excerpt = ex["text_excerpt"]
        existing_blocks = ex["existing_blocks"]
        existing_types = ex["existing_types"]
        signals = None

    if args.signals and Path(args.signals).exists():
        sig_doc = json.loads(Path(args.signals).read_text(encoding="utf-8"))
        signals = sig_doc.get("page_signals") or sig_doc

    user_payload = {
        "url":                    url,
        "type_override":          args.type,
        "html_excerpt":           text_excerpt,
        "existing_schema_types":  existing_types,
        "existing_blocks":        existing_blocks,
        "page_signals":           signals,
    }

    print(f"Generating schema for {url} ...", file=sys.stderr)
    raw = _llm.complete(PROMPT,
                         json.dumps(user_payload, ensure_ascii=False),
                         max_tokens=4000, temperature=0.2)

    # Tolerate fenced output even though the prompt says strict JSON.
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.MULTILINE).strip()
    try:
        out = json.loads(raw)
    except json.JSONDecodeError:
        # Last-resort: extract the first {...}
        m = re.search(r"\{[\s\S]*\}", raw)
        if not m:
            print("ERROR: LLM did not return parseable JSON. First 500 chars:\n"
                  + raw[:500], file=sys.stderr)
            sys.exit(2)
        out = json.loads(m.group(0))

    blocks = out.get("blocks") or []
    if not blocks:
        print("warn: LLM returned 0 blocks. Inspect output for diagnostics.", file=sys.stderr)

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(
        json.dumps({"url": url, "blocks": blocks, "_count": len(blocks)},
                   indent=2, ensure_ascii=False),
        encoding="utf-8")
    print(f"Wrote {len(blocks)} schema block(s) -> {args.out}", file=sys.stderr)
    print(f"Next: `python validate_schema.py {args.out} --strict`", file=sys.stderr)


if __name__ == "__main__":
    main()
