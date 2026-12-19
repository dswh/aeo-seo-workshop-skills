#!/usr/bin/env python3
"""
Phase 1 - Build the social-listening discovery plan.

One LLM call. Loads the brand profile, computes the after_date from window_days,
sends everything to the planner LLM (templates/discovery_plan_prompt.md), parses
the strict-JSON response, validates it, writes output/discovery_plan.json.

Usage:
    python plan_discovery.py \
        --brand-profile output/brand_profile.json \
        --window-days 8 \
        --topics-target 6 \
        --queries-per-topic 2 \
        --judge-provider anthropic \
        --out output/discovery_plan.json

    python plan_discovery.py --brand-profile ... --platforms reddit,linkedin --out ...
    python plan_discovery.py --brand-profile ... --dry-run --out /dev/null
"""

import argparse
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

THIS_DIR = Path(__file__).parent
sys.path.insert(0, str(THIS_DIR))
import providers as P  # noqa: E402

PROMPT_PATH = THIS_DIR.parent / "templates" / "discovery_plan_prompt.md"
ALLOWED_PLATFORMS = ["reddit", "x", "linkedin", "instagram", "facebook"]


def parse_strict_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if m:
            return json.loads(m.group(0))
        raise RuntimeError(f"LLM response not valid JSON: {text[:500]}")


def validate_plan(plan, after_date_str, allowed_platforms):
    problems = []

    sel = plan.get("selected_platforms") or []
    if not (3 <= len(sel) <= 5):
        problems.append(f"selected_platforms count {len(sel)} not in 3-5")
    for p in sel:
        if p.get("platform") not in allowed_platforms:
            problems.append(f"selected_platforms has invalid platform: {p.get('platform')}")
        if not (p.get("reason") or "").strip():
            problems.append(f"selected_platforms missing reason: {p.get('platform')}")

    selected_set = {p.get("platform") for p in sel}

    topics = plan.get("topics") or []
    if not (4 <= len(topics) <= 8):
        problems.append(f"topics count {len(topics)} not in 4-8")
    for t in topics:
        if not t.get("id") or not t.get("title"):
            problems.append("topic missing id or title"); continue
        for q in t.get("queries") or []:
            if q.get("platform") not in selected_set:
                problems.append(f"{t['id']}: query platform {q.get('platform')} not in selected_platforms")
            sq = q.get("search_query") or ""
            if "site:" not in sq:
                problems.append(f"{q.get('id')}: missing site: dork -> {sq[:80]}")
            if "after:" not in sq:
                problems.append(f"{q.get('id')}: missing after: dork -> {sq[:80]}")
            if after_date_str not in sq:
                problems.append(f"{q.get('id')}: after: date doesn't match {after_date_str} -> {sq[:80]}")

    total_queries = sum(len(t.get("queries") or []) for t in topics)
    if total_queries > 60:
        problems.append(f"total query count {total_queries} exceeds 60 cost-cap")

    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand-profile", required=True)
    ap.add_argument("--window-days", type=int, default=8)
    ap.add_argument("--topics-target", type=int, default=6)
    ap.add_argument("--queries-per-topic", type=int, default=2)
    ap.add_argument("--platforms", default=None,
                    help="comma-separated override (e.g., reddit,linkedin,x); skips auto-selection")
    ap.add_argument("--judge-provider", default="anthropic", choices=["anthropic", "openai", "gemini"])
    ap.add_argument("--judge-model", default=None)
    ap.add_argument("--dry-run", action="store_true",
                    help="print the prompt + computed after_date and exit; no LLM call")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.brand_profile, encoding="utf-8") as f:
        brand_profile = json.load(f)

    after = (date.today() - timedelta(days=args.window_days)).isoformat()
    print(f"Window: last {args.window_days} days  ->  after:{after}", file=sys.stderr)

    platform_override = None
    if args.platforms:
        platform_override = [p.strip() for p in args.platforms.split(",") if p.strip()]
        bad = [p for p in platform_override if p not in ALLOWED_PLATFORMS]
        if bad:
            print(f"ERROR: invalid platforms in override: {bad}", file=sys.stderr); sys.exit(2)

    payload = {
        "brand_profile":     brand_profile,
        "window_days":       args.window_days,
        "after_date":        after,
        "topics_target":     args.topics_target,
        "queries_per_topic": args.queries_per_topic,
        "platform_override": platform_override,
        "allowed_platforms": ALLOWED_PLATFORMS,
    }

    if args.dry_run:
        print("\n--dry-run payload:\n", file=sys.stderr)
        print(json.dumps(payload, indent=2, ensure_ascii=False), file=sys.stderr)
        return

    judge_mod = P.judge_provider(prefer=args.judge_provider)
    if not judge_mod:
        print("ERROR: no LLM judge available. Set ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY.",
              file=sys.stderr); sys.exit(1)
    if args.judge_model:
        try: judge_mod.JUDGE_MODEL = args.judge_model
        except Exception: pass

    prompt = PROMPT_PATH.read_text(encoding="utf-8")
    print(f"Calling {judge_mod.PROVIDER_NAME} ({judge_mod.JUDGE_MODEL}) for the discovery plan...",
          file=sys.stderr)

    last_err = None
    for attempt in range(3):
        try:
            text = judge_mod.judge(prompt, payload)
            plan = parse_strict_json(text)
            problems = validate_plan(plan, after, ALLOWED_PLATFORMS)
            if not problems:
                allowed_set = ALLOWED_PLATFORMS
                plan["brand"] = (brand_profile.get("brand_name")
                                 or ((brand_profile.get("target_brand") or {}).get("name")))
                plan["window_days"] = args.window_days
                plan["after_date"] = after
                plan["generated_at"] = __import__("datetime").datetime.utcnow().isoformat() + "Z"
                Path(args.out).parent.mkdir(parents=True, exist_ok=True)
                with open(args.out, "w", encoding="utf-8") as f:
                    json.dump(plan, f, indent=2, ensure_ascii=False)
                total_q = sum(len(t.get("queries") or []) for t in plan.get("topics") or [])
                print(f"Wrote {args.out} - {len(plan.get('topics') or [])} topics, "
                      f"{total_q} total queries across {len(plan.get('selected_platforms') or [])} platforms.",
                      file=sys.stderr)
                return
            last_err = problems
            payload["_validator_feedback"] = problems
        except Exception as e:
            last_err = str(e)

    print(f"ERROR: planner failed after retries: {last_err}", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
