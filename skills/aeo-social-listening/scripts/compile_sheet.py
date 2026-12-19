#!/usr/bin/env python3
"""
Phase 4 (part 1) - Dedup, filter, and flatten classified rows into the 13-column CSV/XLSX.

Steps:
  1. Load all classified rows from --classified
  2. Drop rows with `_classify_error` (logged)
  3. Drop rows with `relevance_category: irrelevant`
  4. Drop rows with `relevance_score < --min-relevance` (default 40)
  5. Normalize URLs (strip utm_*, fragment, /amp/, lowercase host)
  6. Dedup by normalized URL - keep the row with highest relevance_score; preserve all
     query_ids that found this URL in `_dedup_sources` (XLSX helper column)
  7. Validate each remaining row against the 13-column schema
  8. Write CSV (13 columns) + XLSX (16 columns: 3 helpers + 13 spec)

Usage:
    python compile_sheet.py \
        --classified output/classified_results.jsonl \
        --plan       output/discovery_plan.json \
        --min-relevance 40 \
        --out-csv  output/social_listening.csv \
        --out-xlsx output/social_listening.xlsx
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode

import pandas as pd
from openpyxl import load_workbook
from openpyxl.formatting.rule import CellIsRule, DataBarRule
from openpyxl.styles import Font, PatternFill

VALID_PLATFORM = ["reddit", "x", "linkedin", "instagram", "facebook", "other"]
VALID_LABEL = ["low", "medium", "high"]
# NOTE: `irrelevant` is intentionally NOT in this list - irrelevant rows are
# dropped at filter time (Phase 4.1) before validation runs. Keeping it out of
# VALID_CATEGORY means a row that survived the filter but is still tagged
# irrelevant (shouldn't happen, but defense-in-depth) gets caught by validate_row.
VALID_CATEGORY = [
    "brand_mention_positive", "brand_mention_negative", "brand_mention_neutral",
    "customer_question", "category_question", "competitor_mention",
    "pitch_opportunity", "thought_leadership", "social_post_idea", "community_meme",
    "industry_news", "partnership_opportunity",
]
VALID_ACTION = ["engage_company", "engage_dummy", "amplify_company", "observe_only", "do_not_engage"]

# Safety keyword list - defense-in-depth mirror of classify_results.py.
# If reason wording suggests an aggressive / negative framing toward a competitor,
# engage_company on competitor_mention is forbidden.
SAFETY_NEGATIVE_KEYWORDS = (
    "attack", "smear", "trash", "destroy", "humiliate", "expose", "burn", "takedown",
    "take down", "shame", "call out", "dunk on", "drag", "roast",
)


def label_from_score(score):
    if not isinstance(score, int):
        return None
    if score >= 70: return "high"
    if score >= 40: return "medium"
    return "low"

CSV_COLUMNS = [
    "topic", "query", "platform", "position", "title", "url", "snippet",
    "relevance_score", "relevance_label", "relevance_category",
    "recommended_action", "reason", "processed_at",
]
XLSX_HELPER_COLUMNS = ["topic_id", "query_id", "_dedup_sources"]


_TRACKING_PARAM_PREFIXES = ("utm_", "fbclid", "gclid", "mc_", "_ga", "ref_", "ref=",
                            "si=", "share_", "share=", "spm_", "yclid", "msclkid", "igshid")
_TRACKING_PARAM_EXACT = {"ref", "share", "src", "source", "context", "ref_url",
                          "ref_src", "ref_source", "trk", "feature", "rdt"}


def _is_tracking_param(key):
    k = key.lower()
    if k in _TRACKING_PARAM_EXACT:
        return True
    return any(k.startswith(pref.rstrip("=")) for pref in _TRACKING_PARAM_PREFIXES)


def normalize_url(url):
    if not url: return None
    try:
        p = urlparse(url)
        host = (p.netloc or "").lower()
        if host.startswith("www."):
            host = host[4:]
        path = re.sub(r"/amp/?$", "/", p.path or "/", flags=re.IGNORECASE)
        # Strip tracking + share params (Reddit's ?ref=share, IG's ?igshid=, X's ?s=, etc.)
        keep = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=False)
                if not _is_tracking_param(k)]
        query = urlencode(keep)
        return urlunparse((p.scheme.lower() or "https", host, path, "", query, ""))
    except Exception:
        return url


def load_classified(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def load_plan(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate_row(rec):
    problems = []
    if not rec.get("topic"): problems.append("missing topic")
    if not rec.get("query"): problems.append("missing query")
    if rec.get("platform") not in VALID_PLATFORM:
        problems.append(f"platform invalid: {rec.get('platform')}")
    pos = rec.get("position")
    if not isinstance(pos, int) or not (1 <= pos <= 10):
        problems.append(f"position out of range: {pos}")
    if not (rec.get("url") or "").startswith(("http://", "https://")):
        problems.append("url invalid")
    score = rec.get("relevance_score")
    if not isinstance(score, int) or not (0 <= score <= 100):
        problems.append(f"relevance_score out of range: {score}")
    if rec.get("relevance_label") not in VALID_LABEL:
        problems.append(f"relevance_label invalid: {rec.get('relevance_label')}")
    # score ↔ label consistency (mirrors output-schema.md band definitions)
    expected_label = label_from_score(score)
    if expected_label and rec.get("relevance_label") in VALID_LABEL \
       and expected_label != rec.get("relevance_label"):
        problems.append(f"relevance_label '{rec.get('relevance_label')}' inconsistent with "
                        f"score {score} (expected '{expected_label}')")
    if rec.get("relevance_category") not in VALID_CATEGORY:
        problems.append(f"relevance_category invalid: {rec.get('relevance_category')}")
    if rec.get("recommended_action") not in VALID_ACTION:
        problems.append(f"recommended_action invalid: {rec.get('recommended_action')}")
    reason = rec.get("reason") or ""
    if not (40 <= len(reason) <= 250):
        problems.append(f"reason length {len(reason)} not in 40-250")
    # Defense-in-depth safety: never let engage_company + competitor_mention with
    # aggressive framing leak into the deliverable, even if the upstream classifier
    # validator missed it (e.g., re-classified with a different prompt, hand-edited).
    if rec.get("recommended_action") == "engage_company" \
       and rec.get("relevance_category") == "competitor_mention":
        rl = reason.lower()
        if any(kw in rl for kw in SAFETY_NEGATIVE_KEYWORDS):
            problems.append("safety: engage_company forbidden on competitor attack framing")
    try:
        datetime.fromisoformat(rec.get("processed_at", "").rstrip("Z"))
    except Exception:
        problems.append(f"processed_at not ISO: {rec.get('processed_at')}")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--classified", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--min-relevance", type=int, default=40)
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--out-xlsx", required=True)
    args = ap.parse_args()

    rows = load_classified(args.classified)
    plan = load_plan(args.plan)
    topic_titles = {t["id"]: t["title"] for t in plan.get("topics") or []}

    skipped_reasons = []

    # Phase 4.1 - drop classify errors / irrelevant / below threshold
    keep = []
    for r in rows:
        if "_classify_error" in r:
            skipped_reasons.append((r.get("row_id"), "classify_error"))
            continue
        if r.get("relevance_category") == "irrelevant":
            skipped_reasons.append((r.get("row_id"), "category=irrelevant"))
            continue
        if (r.get("relevance_score") or 0) < args.min_relevance:
            skipped_reasons.append((r.get("row_id"), f"score<{args.min_relevance}"))
            continue
        if not r.get("url"):
            skipped_reasons.append((r.get("row_id"), "no url"))
            continue
        keep.append(r)

    # Phase 4.2 - dedup by normalized URL; keep highest relevance_score
    by_url = defaultdict(list)
    for r in keep:
        nu = normalize_url(r.get("url"))
        r["_normalized_url"] = nu
        by_url[nu].append(r)

    deduped = []
    for nu, group in by_url.items():
        group.sort(key=lambda x: -(x.get("relevance_score") or 0))
        winner = group[0]
        sources = sorted({g.get("query_id") for g in group if g.get("query_id")})
        winner["_dedup_sources"] = ", ".join(sources)
        deduped.append(winner)

    # Phase 4.3 - flatten to records
    records = []
    for r in deduped:
        topic_id = r.get("topic_id")
        rec = {
            "topic_id":         topic_id,
            "query_id":         r.get("query_id"),
            "_dedup_sources":   r.get("_dedup_sources") or r.get("query_id") or "",

            "topic":            topic_titles.get(topic_id) or r.get("topic_title") or "",
            "query":            r.get("search_query") or "",
            "platform":         r.get("platform") if r.get("platform") in VALID_PLATFORM else "other",
            "position":         r.get("position"),
            "title":            r.get("title") or "",
            "url":              r.get("_normalized_url") or r.get("url"),
            "snippet":          r.get("snippet") or "",
            "relevance_score":  r.get("relevance_score"),
            "relevance_label":  r.get("relevance_label"),
            "relevance_category": r.get("relevance_category"),
            "recommended_action": r.get("recommended_action"),
            "reason":           r.get("reason") or "",
            "processed_at":     r.get("processed_at"),
        }
        problems = validate_row(rec)
        if problems:
            skipped_reasons.append((r.get("row_id"), "; ".join(problems)))
            continue
        records.append(rec)

    # Sort: highest priority on top (engage_company first, then by score desc)
    action_rank = {"engage_company": 0, "engage_dummy": 1, "amplify_company": 2,
                   "observe_only": 3, "do_not_engage": 4}
    records.sort(key=lambda r: (action_rank.get(r["recommended_action"], 99),
                                 -(r.get("relevance_score") or 0)))

    # Bucket skip reasons so we don't spam N lines of "category=irrelevant" /
    # "score<40" - a single counter per bucket is enough for a weekly run.
    skip_buckets = {}
    detail_skips = []  # only validation / safety / unexpected reasons land here
    for rid, why in skipped_reasons:
        if why in ("classify_error", "category=irrelevant", "no url") or why.startswith("score<"):
            skip_buckets[why] = skip_buckets.get(why, 0) + 1
        else:
            detail_skips.append((rid, why))

    print(f"Loaded {len(rows)} classified rows.", file=sys.stderr)
    print(f"After filter + dedup: {len(records)} kept, {len(skipped_reasons)} skipped.", file=sys.stderr)
    if skip_buckets:
        bucket_str = ", ".join(f"{k}={v}" for k, v in sorted(skip_buckets.items()))
        print(f"  Routine skips: {bucket_str}", file=sys.stderr)
    if detail_skips[:10]:
        print(f"  Validation / safety skips ({len(detail_skips)} total, first 10):", file=sys.stderr)
        for rid, why in detail_skips[:10]:
            print(f"    - {rid}: {why}", file=sys.stderr)

    # Write CSV
    Path(args.out_csv).parent.mkdir(parents=True, exist_ok=True)
    df_csv = pd.DataFrame(records, columns=CSV_COLUMNS)
    df_csv.to_csv(args.out_csv, index=False, encoding="utf-8")

    # Write XLSX (helpers prepended)
    cols = XLSX_HELPER_COLUMNS + CSV_COLUMNS
    df_xlsx = pd.DataFrame(records, columns=cols)
    df_xlsx.to_excel(args.out_xlsx, index=False, sheet_name="Social Listening")
    _format_xlsx(args.out_xlsx)

    print(f"Wrote {args.out_csv} and {args.out_xlsx}", file=sys.stderr)


def _format_xlsx(path):
    wb = load_workbook(path)
    ws = wb.active
    ws.freeze_panes = "A2"
    bold = Font(bold=True)
    for c in ws[1]:
        c.font = bold

    headers = {c.value: c.column_letter for c in ws[1]}
    n_rows = ws.max_row
    has_data = n_rows >= 2

    def fill(color):
        return PatternFill(start_color=color, end_color=color, fill_type="solid")

    if has_data:
        if headers.get("relevance_score"):
            rng = f"{headers['relevance_score']}2:{headers['relevance_score']}{n_rows}"
            ws.conditional_formatting.add(rng, DataBarRule(start_type="num", start_value=0,
                                                            end_type="num", end_value=100, color="4F81BD"))
        enum_colors = {
            "relevance_label": {"high": "C6EFCE", "medium": "FFEB9C", "low": "D9D9D9"},
            "recommended_action": {
                "engage_company":   "BDD7EE",
                "engage_dummy":     "B4C7E7",
                "amplify_company":  "C6EFCE",
                "observe_only":     "D9D9D9",
                "do_not_engage":    "F8696B",
            },
        }
        for col_name, color_map in enum_colors.items():
            cl = headers.get(col_name)
            if not cl: continue
            for value, color in color_map.items():
                rule = CellIsRule(operator="equal", formula=[f'"{value}"'], fill=fill(color))
                ws.conditional_formatting.add(f"{cl}2:{cl}{n_rows}", rule)

    # Autosize (rough)
    for c in ws[1]:
        col_letter = c.column_letter
        max_len = len(str(c.value or ""))
        for cell in ws[col_letter][1:]:
            v = str(cell.value) if cell.value is not None else ""
            if len(v) > max_len:
                max_len = min(len(v), 80)
        ws.column_dimensions[col_letter].width = min(max(max_len + 2, 12), 80)

    wb.save(path)


if __name__ == "__main__":
    main()
