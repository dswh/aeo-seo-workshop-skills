#!/usr/bin/env python3
"""Step-zero dry run for the Apify Ahrefs actor.

Hits each `searchType` the production scripts use with a budget-capped sample
(typically ~$1 of credits) and persists every raw response. Writes a notes.md
that documents which fields actually came back so the caller can verify before
running the production scripts.

Verified-working searchType values (based on the public actor build):
    keyword_metrics, keyword_difficulty, keyword_ideas, ai_visibility,
    serp_overview, website_details, top_websites
Returns empty in practice (paid Ahrefs subscription required):
    backlinks_overview, backlinks_list, broken_links, traffic_overview,
    website_authority, keyword_rank

Usage:
    python dry_run.py --keyword "ad agency reporting tool" \\
        --our-domain "yourbrand.com" \\
        --competitor-domains "competitor1.com,competitor2.com" \\
        --budget-usd 1.0 \\
        --out-dir dry-runs/2026-05-01/
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

THIS_DIR = Path(__file__).parent
sys.path.insert(0, str(THIS_DIR))
from apify_client import run_actor_sync, ApifyError, set_budget, get_spend  # noqa: E402

PRICE_PER_1K_RESULTS_USD = 5.0


def call_and_persist(label, payload, raw_dir, results):
    raw_path = Path(raw_dir) / f"{label}.json"
    print(f"--> {label} ({payload.get('searchType')}) ...", file=sys.stderr)
    try:
        data = run_actor_sync(payload)
    except ApifyError as e:
        results.append({"label": label, "ok": False,
                        "error": str(e)[:200].replace("|", "/").replace("\n", " "),
                        "input": payload})
        raw_path.write_text(json.dumps({"_error": str(e), "input": payload},
                                        indent=2, ensure_ascii=False),
                            encoding="utf-8")
        print(f"    ERROR: {e}", file=sys.stderr)
        return None
    raw_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    n = len(data) if isinstance(data, list) else 1
    sample_keys = sorted({k for it in (data if isinstance(data, list) else [data])
                          if isinstance(it, dict) for k in it.keys()})
    results.append({"label": label, "ok": True, "n_results": n,
                    "sample_keys": sample_keys[:25],
                    "input": payload, "raw_path": str(raw_path)})
    print(f"    ok ({n} results, {len(sample_keys)} unique top-level keys)",
          file=sys.stderr)
    return data


def write_notes(results, out_md, args):
    lines = []
    lines.append("# Competitor Research Apify Ahrefs actor - dry run notes")
    lines.append("")
    lines.append(f"- ran at: {datetime.now(timezone.utc).isoformat()}")
    lines.append(f"- inputs: keyword=`{args.keyword or '-'}`, our domain=`{args.our_domain or '-'}`, "
                 f"competitors=`{args.competitor_domains or '-'}`")
    lines.append(f"- budget cap: ${args.budget_usd:.2f}")
    lines.append("")
    lines.append("## Per-call summary")
    lines.append("")
    lines.append("| label | ok | n_results | top-level keys |")
    lines.append("|---|---|---|---|")
    for r in results:
        keys = ", ".join((r.get("sample_keys") or [])[:8])
        if len(r.get("sample_keys") or []) > 8:
            keys += f" +{len(r.get('sample_keys') or []) - 8}"
        ok = "yes" if r["ok"] else "no"
        err = r.get("error", "")[:60].replace("|", "/").replace("\n", " ")
        lines.append(f"| `{r['label']}` | {ok}{(' - ' + err) if err else ''} "
                     f"| {r.get('n_results') or 0} | {keys} |")
    lines.append("")
    lines.append("## Validation checklist before production runs")
    lines.append("")
    lines.append("- [ ] `keyword_metrics` returned a record with `searchVolume` + `difficulty` + `estimatedCpcUsd`.")
    lines.append("- [ ] `keyword_ideas` returned a record with non-empty `keywords` or `questions` list.")
    lines.append("- [ ] `ai_visibility` returned `citationsByModel` + `topCitedDomains` + `topCitedPages`.")
    lines.append("- [ ] `website_details` returned `topKeywords` + `domainRating` for the competitor domain.")
    lines.append("")
    lines.append("If any of those boxes are empty, the corresponding production report will produce 0 rows. "
                 "This is usually because the input keyword/domain isn't in the actor's index, NOT a script bug.")
    lines.append("")
    lines.append("## Known empty endpoints (actor limitation)")
    lines.append("")
    lines.append("The actor does NOT return populated data for these endpoints in the public build:")
    lines.append("`backlinks_overview`, `backlinks_list`, `broken_links`, `traffic_overview`, "
                 "`website_authority`, `keyword_rank`. The corresponding production scripts "
                 "(`backlink_gap.py`) fall back to `website_details.backlinkSummary` instead.")
    lines.append("")
    lines.append("## Raw JSON files (persisted)")
    for r in results:
        if r.get("raw_path"):
            lines.append(f"- `{r['raw_path']}`")
    Path(out_md).parent.mkdir(parents=True, exist_ok=True)
    Path(out_md).write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keyword", default=None,
                    help="single keyword for keyword_metrics / keyword_ideas / ai_visibility / serp_overview")
    ap.add_argument("--our-domain", default=None)
    ap.add_argument("--competitor-domains", default=None,
                    help="comma-separated; up to 2 used in the dry run")
    ap.add_argument("--budget-usd", type=float, default=1.0)
    ap.add_argument("--country", default=None)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    # Activate the process-wide budget cap. Subsequent run_actor_sync calls
    # will raise BudgetExceededError once running spend would cross the cap.
    set_budget(args.budget_usd)

    out = Path(args.out_dir)
    raw_dir = out / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    competitors = [d.strip() for d in (args.competitor_domains or "").split(",") if d.strip()][:2]
    results = []

    def _payload(extra):
        p = dict(extra)
        if args.country:
            p["country"] = args.country
        return p

    if args.keyword:
        call_and_persist("01_keyword_metrics",
                         _payload({"searchType": "keyword_metrics", "keyword": args.keyword}),
                         raw_dir, results)
        call_and_persist("02_keyword_difficulty",
                         _payload({"searchType": "keyword_difficulty", "keyword": args.keyword}),
                         raw_dir, results)
        call_and_persist("03_keyword_ideas",
                         _payload({"searchType": "keyword_ideas", "keyword": args.keyword}),
                         raw_dir, results)
        call_and_persist("04_ai_visibility",
                         _payload({"searchType": "ai_visibility", "keyword": args.keyword}),
                         raw_dir, results)
        call_and_persist("05_serp_overview",
                         _payload({"searchType": "serp_overview", "keyword": args.keyword}),
                         raw_dir, results)

    if args.our_domain:
        call_and_persist("06_our_domain_details",
                         _payload({"searchType": "website_details", "domain": args.our_domain}),
                         raw_dir, results)

    if competitors:
        for i, d in enumerate(competitors, start=1):
            call_and_persist(f"07_competitor{i}_details",
                             _payload({"searchType": "website_details", "domain": d}),
                             raw_dir, results)

    write_notes(results, out / "notes.md", args)
    spent, cap = get_spend()
    print(f"\nDry run complete. Spent ~${spent:.2f} of ${cap or 0:.2f} cap.",
          file=sys.stderr)
    print(f"Notes      -> {out}/notes.md", file=sys.stderr)
    print(f"Raw JSON   -> {raw_dir}/", file=sys.stderr)
    print("REVIEW notes.md before running production scripts.", file=sys.stderr)


if __name__ == "__main__":
    main()
