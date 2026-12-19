#!/usr/bin/env python3
"""
Phase 3 - Classify each SERP row for relevance + category + recommended action.

Batches ~10 results per LLM call (the classifier prompt's payload is small enough
that a 10-result batch costs the same as a 1-result one).

Usage:
    python classify_results.py \
        --serp-results output/serp_results.jsonl \
        --brand-profile output/brand_profile.json \
        --plan output/discovery_plan.json \
        --batch-size 10 \
        --concurrency 4 \
        --judge-provider anthropic \
        --out output/classified_results.jsonl
"""

import argparse
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

THIS_DIR = Path(__file__).parent
sys.path.insert(0, str(THIS_DIR))
import providers as P  # noqa: E402

PROMPT_PATH = THIS_DIR.parent / "templates" / "relevance_classification_prompt.md"

VALID_CATEGORY = {
    "brand_mention_positive", "brand_mention_negative", "brand_mention_neutral",
    "customer_question", "category_question", "competitor_mention",
    "pitch_opportunity", "thought_leadership", "social_post_idea", "community_meme",
    "industry_news", "partnership_opportunity", "irrelevant",
}
VALID_ACTION = {
    "engage_company", "engage_dummy", "amplify_company", "observe_only", "do_not_engage",
}
VALID_LABEL = {"low", "medium", "high"}

# Safety keyword list - kept in sync with compile_sheet.py SAFETY_NEGATIVE_KEYWORDS.
# When the LLM emits engage_company + competitor_mention with any of these in `reason`,
# the row is rejected and the batch is re-prompted (defense-in-depth).
SAFETY_NEGATIVE_KEYWORDS = (
    "attack", "smear", "trash", "destroy", "humiliate", "expose", "burn", "takedown",
    "take down", "shame", "call out", "dunk on", "drag", "roast",
)


def parse_strict_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if m:
            return json.loads(m.group(0))
        raise


def label_from_score(score):
    if score >= 70: return "high"
    if score >= 40: return "medium"
    return "low"


def validate_classification(c, allowed_row_ids):
    problems = []
    rid = c.get("row_id")
    if rid not in allowed_row_ids:
        problems.append(f"unknown row_id: {rid}")
    score = c.get("relevance_score")
    if not isinstance(score, int) or not (0 <= score <= 100):
        problems.append(f"relevance_score out of range: {score}")
    if c.get("relevance_label") not in VALID_LABEL:
        problems.append(f"relevance_label invalid: {c.get('relevance_label')}")
    if isinstance(score, int) and label_from_score(score) != c.get("relevance_label"):
        problems.append(f"label {c.get('relevance_label')} doesn't match score {score}")
    if c.get("relevance_category") not in VALID_CATEGORY:
        problems.append(f"relevance_category invalid: {c.get('relevance_category')}")
    if c.get("recommended_action") not in VALID_ACTION:
        problems.append(f"recommended_action invalid: {c.get('recommended_action')}")
    reason = c.get("reason") or ""
    if not (40 <= len(reason) <= 250):
        problems.append(f"reason length {len(reason)} not in 40-250")
    # safety: never engage_company on competitor attack
    if c.get("recommended_action") == "engage_company" and c.get("relevance_category") == "competitor_mention":
        if any(k in reason.lower() for k in SAFETY_NEGATIVE_KEYWORDS):
            problems.append("safety: engage_company forbidden on competitor attack framing")
    return problems


def classify_batch(batch, brand_profile, judge_mod, prompt):
    payload = {
        "brand_profile": {
            "brand_name":   (brand_profile.get("brand_name")
                             or ((brand_profile.get("target_brand") or {}).get("name"))),
            "brand_aliases": (brand_profile.get("brand_aliases")
                              or ((brand_profile.get("target_brand") or {}).get("aliases"))
                              or []),
            "one_liner":    (brand_profile.get("one_liner")
                             or ((brand_profile.get("target_brand") or {}).get("tagline"))),
            "positioning":  (brand_profile.get("positioning")
                             or ((brand_profile.get("target_brand") or {}).get("value_proposition"))),
            "icp":          brand_profile.get("icp"),
            "competitors": (
                (brand_profile.get("competitors") or {}).get("direct", []) +
                (brand_profile.get("competitors") or {}).get("indirect", [])
            ),
            "market_focus": brand_profile.get("market_focus"),
        },
        "batch": [
            {
                "row_id": r["row_id"],
                "topic_id": r.get("topic_id"),
                "topic_title": r.get("topic_title"),
                "query_id": r.get("query_id"),
                "search_query": r.get("search_query"),
                "platform": r.get("platform"),
                "position": r.get("position"),
                "title": r.get("title"),
                "url": r.get("url"),
                "snippet": r.get("snippet"),
            }
            for r in batch
        ],
    }

    allowed_ids = {r["row_id"] for r in batch}
    last_err = None
    for attempt in range(3):
        try:
            text = judge_mod.judge(prompt, payload)
            obj = parse_strict_json(text)
            classifications = obj.get("classifications") or []
            # Build by row_id
            by_id = {c.get("row_id"): c for c in classifications}
            problems = []
            results = []
            for r in batch:
                c = by_id.get(r["row_id"])
                if not c:
                    problems.append(f"missing classification for {r['row_id']}")
                    continue
                vp = validate_classification(c, allowed_ids)
                if vp:
                    problems.append(f"{r['row_id']}: {'; '.join(vp)}")
                    continue
                merged = {**r, **c, "processed_at": datetime.utcnow().isoformat() + "Z",
                          "_judge": {"provider": getattr(judge_mod, "PROVIDER_NAME", None),
                                      "model": getattr(judge_mod, "JUDGE_MODEL", None)}}
                results.append(merged)
            if not problems:
                return results
            last_err = problems
            payload["_validator_feedback"] = problems
        except Exception as e:
            last_err = str(e)

    # Whole batch failed; return placeholder rows so the pipeline keeps going
    return [
        {**r, "_classify_error": str(last_err)[:300],
         "processed_at": datetime.utcnow().isoformat() + "Z"}
        for r in batch
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serp-results", required=True)
    ap.add_argument("--brand-profile", required=True)
    ap.add_argument("--plan", required=False, help="optional, used to enrich topic_title in output")
    ap.add_argument("--batch-size", type=int, default=10)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--judge-provider", default="anthropic", choices=["anthropic", "openai", "gemini"])
    ap.add_argument("--judge-model", default=None)
    ap.add_argument("--limit", type=int, default=None, help="for testing - only first N rows")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the batched plan and exit; no LLM calls")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    judge_mod = P.judge_provider(prefer=args.judge_provider)
    if not judge_mod and not args.dry_run:
        print("ERROR: no LLM judge available.", file=sys.stderr); sys.exit(1)
    if judge_mod and args.judge_model:
        try: judge_mod.JUDGE_MODEL = args.judge_model
        except Exception: pass

    with open(args.brand_profile, encoding="utf-8") as f:
        brand_profile = json.load(f)

    rows = []
    with open(args.serp_results, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line: continue
            r = json.loads(line)
            if r.get("ok") and r.get("url"):
                rows.append(r)

    if args.limit:
        rows = rows[: args.limit]
    if not rows:
        print("ERROR: no SERP rows to classify.", file=sys.stderr); sys.exit(1)

    batches = [rows[i:i + args.batch_size] for i in range(0, len(rows), args.batch_size)]
    rough_per_call = {"Anthropic": 0.05, "OpenAI": 0.03, "Gemini": 0.02}.get(
        getattr(judge_mod, "PROVIDER_NAME", ""), 0.04) if judge_mod else 0
    est_cost = round(rough_per_call * len(batches), 2)

    print(f"Plan: {len(rows)} SERP rows -> {len(batches)} batches of {args.batch_size} "
          f"= {len(batches)} LLM calls via "
          f"{getattr(judge_mod, 'PROVIDER_NAME', '(none)') if judge_mod else '(none - dry run)'}",
          file=sys.stderr)
    print(f"Estimated cost: ~${est_cost:.2f}", file=sys.stderr)

    if args.dry_run:
        print("\n--dry-run: would dispatch the following batches (sizes shown):", file=sys.stderr)
        for i, b in enumerate(batches[:10], 1):
            print(f"  batch {i}: {len(b)} rows", file=sys.stderr)
        if len(batches) > 10:
            print(f"  ... + {len(batches) - 10} more.", file=sys.stderr)
        return

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out_f = open(args.out, "w", encoding="utf-8")
    ok = err = 0
    by_label = Counter()
    by_category = Counter()
    by_action = Counter()

    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futs = [pool.submit(classify_batch, b, brand_profile, judge_mod, PROMPT_PATH.read_text(encoding="utf-8"))
                for b in batches]
        for i, fut in enumerate(as_completed(futs), start=1):
            results = fut.result()
            for r in results:
                out_f.write(json.dumps(r, ensure_ascii=False) + "\n")
                if "_classify_error" in r:
                    err += 1
                else:
                    ok += 1
                    by_label[r.get("relevance_label")] += 1
                    by_category[r.get("relevance_category")] += 1
                    by_action[r.get("recommended_action")] += 1
            out_f.flush()
            if i % 5 == 0:
                print(f"  ... {i}/{len(batches)}  ok={ok} err={err}", file=sys.stderr)

    out_f.close()
    print(f"\nDone. classified={ok}  errors={err}", file=sys.stderr)
    print(f"  Labels:    {dict(by_label)}", file=sys.stderr)
    print(f"  Actions:   {dict(by_action)}", file=sys.stderr)
    print(f"  Top categories: {dict(by_category.most_common(8))}", file=sys.stderr)
    print(f"Output -> {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
