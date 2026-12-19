#!/usr/bin/env python3
"""Compare a current page against SERP outlines and emit a gap report.

Usage:
    python compare.py current.json outlines.json --keyword "..." [--out gaps.json]
    python compare.py current.json outlines.json --keyword "..." \\
        --gsc-csv gsc_export.csv --out gaps.json   # joins position/CTR/impressions
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

# Pull GSC parsing + CTR baselines from the shared adapter.
_THIS = Path(__file__).resolve()
sys.path.insert(0, str(_THIS.parents[2]))   # skills/
from _shared.gsc_ga4 import expected_ctr as _expected_ctr, parse_ctr  # noqa: E402


def normalize(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


def load_gsc_row(gsc_csv_path, page_url, keyword):
    """Read a GSC export and return the row matching (page, query)."""
    if not gsc_csv_path:
        return None
    target_path = urlparse(page_url).path or "/"
    target_host = (urlparse(page_url).netloc or "").lower().replace("www.", "")
    kw_norm = normalize(keyword)
    candidates = []
    with open(gsc_csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cmap = {k.strip().lower(): k for k in (reader.fieldnames or [])}
        # GSC web-UI bundle exports use "Top queries"/"Top pages"; API/BigQuery
        # exports use "Query"/"Page". Accept both - keep this aligned with
        # `_shared/gsc_ga4.py::read_gsc_csv`, which has the same alias list.
        c_query = (cmap.get("query") or cmap.get("queries")
                   or cmap.get("top queries") or cmap.get("top query"))
        c_page = (cmap.get("page") or cmap.get("landing page") or cmap.get("url")
                  or cmap.get("top pages") or cmap.get("top page"))
        c_clicks = cmap.get("clicks")
        c_impr = cmap.get("impressions")
        c_ctr = cmap.get("ctr")
        c_position = cmap.get("position") or cmap.get("avg. position") or cmap.get("average position")
        if not (c_query and c_page):
            return None
        for r in reader:
            row_q = normalize(r.get(c_query, ""))
            row_p = (r.get(c_page) or "").strip()
            if row_q != kw_norm:
                continue
            row_path = urlparse(row_p).path or row_p
            row_host = (urlparse(row_p).netloc or "").lower().replace("www.", "")
            page_match = (row_p == page_url) or (
                row_path == target_path
                and (not target_host or not row_host or row_host == target_host))
            if not page_match:
                continue

            def _f(v, default=None):
                if v in (None, ""):
                    return default
                try:
                    return float(str(v).replace("%", "").replace(",", ""))
                except ValueError:
                    return default

            candidates.append({
                "clicks":      _f(r.get(c_clicks)),
                "impressions": _f(r.get(c_impr)),
                "ctr":         parse_ctr(r.get(c_ctr)),
                "position":    _f(r.get(c_position)),
            })
    if not candidates:
        return None
    total_clicks = sum(c["clicks"] or 0 for c in candidates)
    total_impr = sum(c["impressions"] or 0 for c in candidates)
    avg_pos = (sum((c["position"] or 0) * (c["impressions"] or 0) for c in candidates)
               / total_impr) if total_impr else (candidates[0]["position"])
    ctr = (total_clicks / total_impr) if total_impr else None
    return {
        "clicks":                  total_clicks,
        "impressions":             total_impr,
        "ctr":                     round(ctr, 4) if ctr is not None else None,
        "position":                round(avg_pos, 1) if avg_pos is not None else None,
        "expected_ctr_at_position": _expected_ctr(avg_pos),
    }


def keyword_in(s: str, keyword: str) -> dict:
    s_norm = normalize(s)
    kw = normalize(keyword)
    if not s_norm:
        return {"present": False, "position_pct": None}
    if kw in s_norm:
        idx = s_norm.find(kw)
        return {"present": True, "position_pct": round(100 * idx / max(len(s_norm), 1), 1)}
    # Token-level fallback
    kw_tokens = set(kw.split())
    s_tokens = set(s_norm.split())
    overlap = len(kw_tokens & s_tokens) / max(len(kw_tokens), 1)
    return {"present": False, "position_pct": None, "token_overlap_pct": round(100 * overlap, 1)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("current_json")
    p.add_argument("outlines_json")
    p.add_argument("--keyword", required=True)
    p.add_argument("--gsc-csv", default=None,
                   help="optional GSC export CSV; when provided the report joins current "
                        "position/CTR/impressions for the target query")
    p.add_argument("--out", default="gaps.json")
    args = p.parse_args()

    # encoding="utf-8" is mandatory: SERP outlines routinely contain em-dashes
    # / smart quotes that crash on Windows cp1252 default.
    current = json.loads(open(args.current_json, encoding="utf-8").read())
    outlines = json.loads(open(args.outlines_json, encoding="utf-8").read())
    agg = outlines.get("aggregate", {})

    # GSC join needs the current page URL to match rows in the export.
    gsc = load_gsc_row(args.gsc_csv, current.get("url") or "", args.keyword) if args.gsc_csv else None

    # Title
    title_text = current.get("title", {}).get("text", "")
    title_check = {
        "current": title_text,
        "current_length": current.get("title", {}).get("length", 0),
        "keyword": keyword_in(title_text, args.keyword),
        "in_recommended_range": 30 <= current.get("title", {}).get("length", 0) <= 65,
    }

    # Meta
    meta_text = current.get("meta_description", {}).get("text", "")
    meta_check = {
        "current": meta_text,
        "current_length": current.get("meta_description", {}).get("length", 0),
        "keyword": keyword_in(meta_text, args.keyword),
        "in_recommended_range": 70 <= current.get("meta_description", {}).get("length", 0) <= 160,
    }

    # H1
    h1s = current.get("headings", {}).get("h1", [])
    h1_check = {
        "count": len(h1s),
        "texts": h1s,
        "keyword": keyword_in(h1s[0] if h1s else "", args.keyword),
    }

    # H2 coverage vs SERP common themes - token-overlap, not substring
    STOPWORDS = {"a", "an", "and", "or", "the", "of", "for", "to", "in", "on", "at",
                 "by", "is", "are", "with", "from", "your", "you", "what", "how", "why"}

    def heading_tokens(s: str) -> set:
        return {t for t in re.findall(r"[a-z][a-z0-9]+", normalize(s))
                if t not in STOPWORDS and len(t) > 2}

    current_h2_token_sets = [heading_tokens(h) for h in current.get("headings", {}).get("h2", [])]
    current_h2s = [normalize(h) for h in current.get("headings", {}).get("h2", [])]
    common_themes = agg.get("common_h2_themes", [])
    missing_themes = []
    for theme in common_themes:
        theme_tok = heading_tokens(theme)
        if not theme_tok:
            continue
        # A theme is "covered" if some current H2 shares ≥ 50% of the theme's content tokens
        covered = any(
            (len(theme_tok & ct) / len(theme_tok)) >= 0.5
            for ct in current_h2_token_sets if ct
        )
        if not covered:
            missing_themes.append(theme)

    # Entity coverage
    current_entities_lower = [e.lower() for e in current.get("entities", [])]
    serp_entities = agg.get("common_entities", [])
    missing_entities = [e for e in serp_entities if e.lower() not in current_entities_lower]

    # Word count
    current_words = current.get("word_count", 0)
    avg_words = agg.get("avg_word_count", 0)
    word_count_check = {
        "current": current_words,
        "serp_avg": avg_words,
        "delta_pct": round(100 * (current_words - avg_words) / max(avg_words, 1), 1) if avg_words else None,
        "recommended_target": int(avg_words * 1.1) if avg_words else None,
    }

    # Schema
    schema_check = {
        "current_types": current.get("schema_types", []),
        "has_schema": bool(current.get("schema_types")),
    }

    # Internal links
    internal_count = len(current.get("internal_links", []))
    internal_links_check = {
        "count": internal_count,
        "below_threshold": internal_count < 3,
    }

    # GSC priority signal (only when --gsc-csv was provided)
    gsc_priority = None
    if gsc:
        pos = gsc.get("position")
        impr = gsc.get("impressions") or 0
        ctr = gsc.get("ctr")
        exp_ctr = gsc.get("expected_ctr_at_position")
        notes = []
        if pos is not None and 5 <= pos <= 15 and impr >= 100:
            notes.append("STRIKING_DISTANCE - pos 5-15 with >=100 impressions; on-page work is highest-ROI")
        if pos is not None and ctr is not None and exp_ctr and ctr < 0.6 * exp_ctr:
            notes.append(f"CTR_GAP - actual {ctr*100:.1f}% vs expected {exp_ctr*100:.1f}% at pos {pos:g}; rewrite title/meta")
        if pos is not None and pos > 20 and impr >= 50:
            notes.append("DEEP_PAGE - position >20 with notable impressions; content/intent gap likely")
        gsc_priority = {"notes": notes, "raw": gsc}

    gaps = {
        "url": current.get("url"),
        "keyword": args.keyword,
        "title": title_check,
        "meta_description": meta_check,
        "h1": h1_check,
        "h2_missing_themes": missing_themes,
        "h2_present": current_h2s,
        "missing_entities": missing_entities,
        "word_count": word_count_check,
        "schema": schema_check,
        "gsc_performance": gsc,
        "gsc_priority": gsc_priority,
        "internal_links": internal_links_check,
        "serp_aggregate": agg,
    }

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(gaps, f, indent=2, ensure_ascii=False)
    print(f"Wrote {args.out}", file=sys.stderr)
    print(f"  Title keyword present: {title_check['keyword']['present']}", file=sys.stderr)
    print(f"  H2 themes missing: {len(missing_themes)}/{len(common_themes)}", file=sys.stderr)
    print(f"  Entities missing: {len(missing_entities)}", file=sys.stderr)
    print(f"  Word count delta: {word_count_check['delta_pct']}%", file=sys.stderr)


if __name__ == "__main__":
    main()
