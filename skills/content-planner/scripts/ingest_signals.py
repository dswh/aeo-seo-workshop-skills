#!/usr/bin/env python3
"""Single ingestion point for the content planner.

Pulls keyword/topic candidates from upstream sources and emits a deduped
candidates.json with full metadata (Ahrefs volume + KD, GSC position +
impressions, AEO priority, source list, etc.) plus a `brand_context` block
carrying the ICP/brand markdown verbatim for the planner step.

Inputs (mix and match - at least one must be supplied):

    Brand context  --icp-md             company docs/01-ICP.md
                   --brand-md           company docs/02-Brand.md
    AEO            --visibility-scorecard   ../brand-visibility/output/aeo_scorecard.csv
                   --content-gaps-csv         ../content-gaps/output/aeo_content_recommendations.csv
    GSC (Search Performance)   --gsc-striking-csv   striking_distance.csv
                   --gsc-decay-csv      decay.csv
                   --gsc-cannibal-csv   cannibalization_rank_swap.csv
    Ahrefs (Competitor Research) --ahrefs-content-gap-json   content_gap.json
                    --ahrefs-volume-json        volume_kd.json
    Manual         --manual-txt   one-keyword-per-line text file
"""

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path


def _read_csv_column(path, *col_candidates):
    if not path or not Path(path).exists():
        return []
    out = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cmap = {k.strip().lower(): k for k in (reader.fieldnames or [])}
        chosen = next((cmap[c] for c in col_candidates if c in cmap), None)
        if not chosen:
            return []
        for r in reader:
            v = (r.get(chosen) or "").strip()
            if v:
                out.append((v, r))
    return out


def _read_text(path):
    if path and Path(path).exists():
        return Path(path).read_text(encoding="utf-8")
    return None


def _norm_key(kw):
    """Same normalization the dedupe loop uses, so metadata stays single-keyed."""
    return " ".join((kw or "").split()).lower()


def _add(metadata, kw, source, **extras):
    key = _norm_key(kw)
    m = metadata[key]
    m.setdefault("sources", [])
    if source not in m["sources"]:
        m["sources"].append(source)
    for k, v in extras.items():
        if v not in (None, "") and m.get(k) in (None, ""):
            m[k] = v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--icp-md", help="company docs/01-ICP.md")
    ap.add_argument("--brand-md", help="company docs/02-Brand.md")
    ap.add_argument("--visibility-scorecard")
    ap.add_argument("--aeo-01-scorecard", dest="visibility_scorecard", help=argparse.SUPPRESS)
    ap.add_argument("--content-gaps-csv")
    ap.add_argument("--aeo-02-csv", dest="content_gaps_csv", help=argparse.SUPPRESS)
    ap.add_argument("--gsc-striking-csv")
    ap.add_argument("--gsc-decay-csv")
    ap.add_argument("--gsc-cannibal-csv")
    ap.add_argument("--ahrefs-content-gap-json")
    ap.add_argument("--ahrefs-volume-json")
    ap.add_argument("--manual-txt")
    ap.add_argument("--out", default="output/candidates.json")
    args = ap.parse_args()

    candidates = []
    metadata = defaultdict(dict)
    sources = defaultdict(int)

    # Content Gaps
    for kw, row in _read_csv_column(args.content_gaps_csv, "query"):
        candidates.append(kw)
        _add(metadata, kw, "content_gaps",
             aeo_priority=row.get("priority"),
             aeo_action=row.get("action_type"),
             aeo_related_questions=row.get("related_questions"))
        sources["content_gaps"] += 1

    # Brand Visibility (only Critical/High or brand-absent rows)
    for kw, row in _read_csv_column(args.visibility_scorecard, "query_tested"):
        prio = (row.get("optimization_priority") or "").strip()
        mentioned = (row.get("brand_mentioned") or "").strip().lower() == "true"
        if prio not in ("Critical", "High") and mentioned:
            continue
        candidates.append(kw)
        _add(metadata, kw, "brand_visibility",
             aeo_priority=prio or "Medium",
             visibility_brand_mentioned=mentioned,
             visibility_overall_assessment=row.get("overall_visibility_assessment"))
        sources["brand_visibility"] += 1

    # GSC striking
    for kw, row in _read_csv_column(args.gsc_striking_csv, "query"):
        candidates.append(kw)

        def _to_float(v):
            try:
                return float(str(v).replace("%", "").replace(",", ""))
            except (ValueError, TypeError):
                return None

        _add(metadata, kw, "gsc_striking",
             gsc_position=_to_float(row.get("position")),
             gsc_impressions=_to_float(row.get("impressions")),
             gsc_clicks=_to_float(row.get("clicks")),
             gsc_priority_score=_to_float(row.get("priority_score")),
             gsc_target_url=row.get("page"))
        sources["gsc_striking"] += 1

    # GSC decay
    for kw, row in _read_csv_column(args.gsc_decay_csv, "top_query", "query"):
        candidates.append(kw)
        _add(metadata, kw, "gsc_decay",
             decay_url=row.get("page"),
             decay_drop_pct=row.get("drop_pct"),
             decay_lost_revenue=row.get("lost_revenue_estimate"))
        sources["gsc_decay"] += 1

    # GSC cannibalization
    for kw, row in _read_csv_column(args.gsc_cannibal_csv, "query"):
        candidates.append(kw)
        _add(metadata, kw, "gsc_cannibal",
             cannibal_urls=f"{row.get('url_a')} | {row.get('url_b')}",
             cannibal_type=row.get("type"))
        sources["gsc_cannibal"] += 1

    # Ahrefs content gap
    if args.ahrefs_content_gap_json and Path(args.ahrefs_content_gap_json).exists():
        data = json.loads(Path(args.ahrefs_content_gap_json).read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else (data.get("items") or [])
        for it in items:
            kw = (it.get("keyword") or "").strip()
            if not kw:
                continue
            candidates.append(kw)
            _add(metadata, kw, "ahrefs_content_gap",
                 ahrefs_volume=it.get("volume"),
                 ahrefs_kd=it.get("difficulty") or it.get("kd"),
                 ahrefs_best_competitor_position=it.get("best_competitor_position"))
            sources["ahrefs_content_gap"] += 1

    # Ahrefs volume (enrichment only)
    if args.ahrefs_volume_json and Path(args.ahrefs_volume_json).exists():
        data = json.loads(Path(args.ahrefs_volume_json).read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else (data.get("items") or [])
        for it in items:
            kw = (it.get("keyword") or "").strip()
            if not kw:
                continue
            _add(metadata, kw, "ahrefs_volume",
                 ahrefs_volume=it.get("volume"),
                 ahrefs_kd=it.get("difficulty") or it.get("kd"),
                 ahrefs_cpc=it.get("cpc"),
                 ahrefs_intent=it.get("intent"))
            sources["ahrefs_volume"] += 1

    # Manual additions
    if args.manual_txt and Path(args.manual_txt).exists():
        for line in Path(args.manual_txt).read_text(encoding="utf-8").splitlines():
            kw = line.strip()
            if kw and not kw.startswith("#"):
                candidates.append(kw)
                _add(metadata, kw, "manual")
                sources["manual"] += 1

    brand_context = {
        "icp_md":   _read_text(args.icp_md),
        "brand_md": _read_text(args.brand_md),
    }

    # Dedupe
    seen = {}
    for kw in candidates:
        key = " ".join(kw.split()).lower()
        if key not in seen:
            seen[key] = kw
    deduped = list(seen.values())

    if not deduped:
        print("ERROR: zero candidates produced. Pass at least one --aeo-* / --gsc-* / "
              "--ahrefs-* / --manual-txt input.", file=sys.stderr)
        sys.exit(2)

    out = {
        "candidates":     deduped,
        "source_summary": dict(sources),
        "total_unique":   len(deduped),
        "metadata":       dict(metadata),
        "brand_context":  brand_context,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    print(f"Ingested {len(deduped)} unique candidates from sources: {dict(sources)}",
          file=sys.stderr)
    if brand_context["icp_md"] or brand_context["brand_md"]:
        loaded = [k for k in ("icp_md", "brand_md") if brand_context[k]]
        print(f"Brand context loaded: {', '.join(loaded)}", file=sys.stderr)
    print(f"-> {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
