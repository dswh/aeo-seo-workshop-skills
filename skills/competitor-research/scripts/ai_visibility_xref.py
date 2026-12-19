#!/usr/bin/env python3
"""AI visibility cross-check.

Calls the actor's `ai_visibility` endpoint per keyword (the actor returns
brand-level AI citation counts per query: per-engine breakdown + top-cited
domains + top-cited pages). Joins the result against Brand Visibility's LLM-judge
scorecard to highlight queries where the two sources disagree about whether
the brand is cited.

Actor returns per call:
    {brand, totalAiCitations, citationsByModel:[{model, count}],
     monthlyCitationsByModel, topCitedDomains, topCitedPages, topTopics}

Usage:
    python ai_visibility_xref.py \\
        --keywords-csv visibility_queries.csv \\
        --visibility-scorecard ../../AEO\\ skills/brand-visibility/output/aeo_scorecard.csv \\
        --brand "YourBrand" \\
        --out output/ai_visibility_xref.json
"""

import argparse
import csv
import json
import sys
from pathlib import Path

THIS_DIR = Path(__file__).parent
sys.path.insert(0, str(THIS_DIR))
from apify_client import cached_run, ApifyError  # noqa: E402


def _load_visibility_scorecard(path):
    """dict[query] -> {visibility_mention_rate, visibility_avg_sov} aggregated across engines."""
    if not Path(path).exists():
        return {}
    by_q = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            q = row.get("query_tested")
            if not q:
                continue
            mentioned = str(row.get("brand_mentioned", "")).lower() == "true"
            try:
                sov = float(row.get("share_of_voice_percentage") or 0)
            except ValueError:
                sov = 0.0
            agg = by_q.setdefault(q, {"_n": 0, "_mentioned": 0, "_sov_sum": 0.0})
            agg["_n"] += 1
            if mentioned:
                agg["_mentioned"] += 1
            agg["_sov_sum"] += sov
    out = {}
    for q, a in by_q.items():
        n = a["_n"] or 1
        out[q] = {
            "visibility_mention_rate": round(a["_mentioned"] / n, 3),
            "visibility_avg_sov":      round(a["_sov_sum"] / n, 1),
        }
    return out


def _normalize(raw, keyword):
    """Map the actor's ai_visibility response to a flat row."""
    by_model = {m["model"]: m["count"] for m in (raw.get("citationsByModel") or [])
                if isinstance(m, dict) and m.get("model")}
    return {
        "keyword":               keyword,
        "ahrefs_total_citations": raw.get("totalAiCitations"),
        "ahrefs_citations_by_model": by_model,
        "ahrefs_top_cited_domains": [d.get("domain") for d in (raw.get("topCitedDomains") or [])
                                      if isinstance(d, dict) and d.get("domain")][:10],
        "ahrefs_top_cited_pages":  [p.get("url") for p in (raw.get("topCitedPages") or [])
                                     if isinstance(p, dict) and p.get("url")][:10],
        "ahrefs_top_topics":      raw.get("topTopics") or [],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keywords-csv", required=True,
                    help="CSV with column `query` (typically Brand Visibility queries.json converted)")
    scorecard = ap.add_mutually_exclusive_group(required=True)
    scorecard.add_argument("--visibility-scorecard")
    scorecard.add_argument("--aeo01-scorecard", dest="visibility_scorecard", help=argparse.SUPPRESS)
    ap.add_argument("--brand", required=True,
                    help="brand name; used as the keyword for ai_visibility lookups")
    ap.add_argument("--country", default=None)
    ap.add_argument("--cache-dir", default="output/cache/")
    ap.add_argument("--out", default="output/ai_visibility_xref.json")
    args = ap.parse_args()

    keywords = []
    with open(args.keywords_csv, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            q = (r.get("query") or r.get("query_tested") or "").strip()
            if q:
                keywords.append(q)
    if not keywords:
        print("ERROR: no queries found in --keywords-csv", file=sys.stderr)
        sys.exit(2)

    visibility = _load_visibility_scorecard(args.visibility_scorecard)

    rows = []
    failures = []
    for i, kw in enumerate(keywords, 1):
        payload = {"searchType": "ai_visibility", "keyword": kw}
        if args.country:
            payload["country"] = args.country
        cache_key = kw.lower().replace(" ", "_").replace("/", "_")[:80]
        cache_path = Path(args.cache_dir) / f"ai_visibility__{cache_key}.json"
        try:
            raw = cached_run(payload, cache_path=cache_path)
        except ApifyError as e:
            failures.append({"keyword": kw, "error": str(e)[:300]})
            continue
        record = raw[0] if isinstance(raw, list) and raw else (raw if isinstance(raw, dict) else None)
        ahrefs_view = _normalize(record or {}, kw)
        # Did Ahrefs see the target brand cited for this keyword?
        brand_lower = args.brand.lower()
        ahrefs_brand_cited = any(brand_lower in (p or "").lower() for p in ahrefs_view["ahrefs_top_cited_pages"]) \
                             or any(brand_lower in (d or "").lower() for d in ahrefs_view["ahrefs_top_cited_domains"])

        m = visibility.get(kw) or {}
        our_rate = m.get("visibility_mention_rate")
        disagreement = None
        if ahrefs_brand_cited is not None and our_rate is not None:
            ahrefs_signal = 1.0 if ahrefs_brand_cited else 0.0
            disagreement = abs(ahrefs_signal - our_rate)
        rows.append({
            **ahrefs_view,
            "ahrefs_brand_cited":  ahrefs_brand_cited,
            **m,
            "disagreement_score": round(disagreement, 3) if disagreement is not None else None,
        })
        if i % 5 == 0:
            print(f"  {i}/{len(keywords)} cross-checked", file=sys.stderr)

    rows.sort(key=lambda r: -((r.get("disagreement_score") or 0)))

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(
        json.dumps({"items": rows, "failures": failures,
                    "_brand": args.brand, "_count": len(rows)},
                   indent=2, ensure_ascii=False),
        encoding="utf-8")
    print(f"Wrote {len(rows)} cross-checked queries ({len(failures)} failed) -> {args.out}",
          file=sys.stderr)
    high_disagree = [r for r in rows if (r.get("disagreement_score") or 0) >= 0.5]
    if high_disagree:
        print(f"  {len(high_disagree)} queries have disagreement_score >= 0.5",
              file=sys.stderr)


if __name__ == "__main__":
    main()
