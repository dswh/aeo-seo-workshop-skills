---
name: aeo-social-listening
description: "Use when the user wants a weekly sweep of social-media + community posts (Reddit, X / Twitter, LinkedIn, Instagram, Facebook) where the brand, competitors, category, or use-cases are being discussed - and a per-post recommendation for whether/how to engage. Triggers on requests like \"find Reddit posts about us this week\", \"where are people talking about [category]\", \"social-listening report\", \"weekly community-engagement opportunities\", \"find LinkedIn posts to comment on\". Generates topics → platform-aware Google-dorked queries (`site:` + `after:` date) → runs them through the apidojo/google-search-scraper Apify actor → LLM scores each result for relevance + categorizes the engagement opportunity (pitch / answer / amplify / observe / etc.) + recommends company vs dummy-account engagement. Outputs a deduplicated CSV/XLSX of relevant posts plus a PDF report. Default: 8-day rolling window, runs weekly."
allowed-tools: Bash, Read, Write, Edit, Glob, Grep
---

# AEO Social Listening

Finds posts across social platforms where the brand or its conversational territory is being discussed, classifies each by the engagement opportunity it represents, and tells the user whether to reply from the company account, a personal/dummy account, just amplify, observe, or stay away.

## When to use

- Weekly community-engagement sweep (the default cadence - pairs with an 8-day Google dork window)
- Pre-launch / post-launch monitoring (catch brand mentions and customer questions early)
- Competitive intelligence (find people complaining about competitors → pitch opportunity)
- Social content ideation (mine viral posts and memes in the brand's territory for inspiration)
- Customer-support trawl (catch product questions buyers asked publicly instead of opening a ticket)
- Trend / category research (spot what's bubbling in the industry conversation)

If the user wants to **measure** AI-search visibility, use skill 01. If the user wants to **fix the website content**, use skill 02. This skill is the **engagement layer** on top - what to do this week.

## Inputs

Required:
- **Brand profile** - `output/brand_profile.json` from skill 01 if available; provides brand name, ICP, competitors, market focus. If absent, the skill prompts the user for the same fields.

Required env vars:
- **`APIFY_TOKEN`** - used for the SERP actor (`apidojo/google-search-scraper`). The skill is built around this single actor across the whole AEO skills set.
- **At least one LLM key** (`ANTHROPIC_API_KEY` preferred; `OPENAI_API_KEY` / `GEMINI_API_KEY` as alternatives) - used for the discovery-plan LLM call and the per-result classification calls.

Optional flags:
- `--window-days 8` (default) - how far back the date dork looks. Weekly cadence + 8 days = 1-day overlap to catch posts that took a day to be indexed.
- `--topics-target 6` (default) - how many topics the planner generates.
- `--queries-per-topic 2` (default) - how many query variants per topic per platform.
- `--min-relevance 40` (default) - score below this is dropped from the CSV (no garbage in the database).
- `--platforms reddit,linkedin,x` - override the auto-selected platform list.

## The 4 phases

| # | Phase | Reference |
|---|---|---|
| 1 | **Discovery plan** - pick platforms + generate topics + per-platform queries with `site:` and `after:` dorks | [`phases/phase-1-discovery-plan.md`](phases/phase-1-discovery-plan.md) |
| 2 | **Search execution** - run every (topic × platform × query) through `apidojo/google-search-scraper`, first page only | [`phases/phase-2-search-execution.md`](phases/phase-2-search-execution.md) |
| 3 | **Relevance classification** - LLM scores + categorizes each result, recommends action and account type, drops irrelevant | [`phases/phase-3-relevance-classification.md`](phases/phase-3-relevance-classification.md) |
| 4 | **Reporting** - dedup by URL, write CSV/XLSX with the 13 columns from the brief + render PDF | [`phases/phase-4-reporting.md`](phases/phase-4-reporting.md) |

## Steps (high-level orchestration)

1. **Read** [`phases/phase-1-discovery-plan.md`](phases/phase-1-discovery-plan.md). Build the discovery plan:
 ```bash
 python scripts/plan_discovery.py \
 --brand-profile output/brand_profile.json \
 --window-days 8 \
 --topics-target 6 \
 --queries-per-topic 2 \
 --judge-provider anthropic \
 --out output/discovery_plan.json
 ```
 Produces `output/discovery_plan.json` with: selected platforms (with reasoning), topics, per-(topic, platform) queries with the final dorked Google-search strings ready to run, and the date window.

2. **Show the user the plan** before spending API credits. The plan doc lists the queries that will be fired - it's worth a 30-second human glance for sanity.

3. **Read** [`phases/phase-2-search-execution.md`](phases/phase-2-search-execution.md). Run the searches:
 ```bash
 python scripts/search_serp.py \
 --plan output/discovery_plan.json \
 --concurrency 4 \
 --out output/serp_results.jsonl
 ```
 One apidojo call per (topic, platform, query). First page only. Output is a JSONL of raw SERP items (URL, title, snippet, position) tagged with the topic/platform/query that produced them.

4. **Read** [`phases/phase-3-relevance-classification.md`](phases/phase-3-relevance-classification.md). Classify:
 ```bash
 python scripts/classify_results.py \
 --serp-results output/serp_results.jsonl \
 --brand-profile output/brand_profile.json \
 --plan output/discovery_plan.json \
 --batch-size 10 \
 --concurrency 4 \
 --out output/classified_results.jsonl
 ```
 The judge LLM scores relevance (0–100), labels (low/medium/high), assigns a `relevance_category` (e.g., `customer_question`, `brand_mention_negative`, `competitor_mention`, `pitch_opportunity`, `social_post_idea`, …), recommends a `recommended_action` (`engage_company` / `engage_dummy` / `amplify_company` / `observe_only` / `do_not_engage`), and writes a one-sentence `reason`. Batched ~10 results per LLM call to keep cost down.

5. **Read** [`phases/phase-4-reporting.md`](phases/phase-4-reporting.md). Compile + render:
 ```bash
 python scripts/compile_sheet.py \
 --classified output/classified_results.jsonl \
 --plan output/discovery_plan.json \
 --min-relevance 40 \
 --out-csv output/social_listening.csv \
 --out-xlsx output/social_listening.xlsx

 python scripts/render_pdf_report.py \
 --xlsx output/social_listening.xlsx \
 --plan output/discovery_plan.json \
 --brand-profile output/brand_profile.json \
 --out output/social_listening_report.pdf
 ```

6. **Hand off** the four deliverables:
 - `output/social_listening.csv` and `.xlsx` (deduplicated, relevance ≥ threshold, the 13 columns from the brief)
 - `output/social_listening_report.pdf` (this-week-in-our-conversation digest with charts + top engagement opportunities)
 - `output/social_listening_executive_summary.md` (one-page markdown for Slack)

 Reply in chat: total relevant posts found, breakdown by `recommended_action` (e.g., "23 engage_company · 8 engage_dummy · 5 amplify · 12 observe"), and the top 3 highest-priority posts to act on this week.

## Output guarantees

- **One Apify actor across the skill set**: every SERP call goes through `apidojo/google-search-scraper`, first page only. No deeper pages, no other actors.
- **Date-windowed**: every query carries an `after:YYYY-MM-DD` dork. The default 8-day window is intentional (7 days + 1-day buffer for Google's indexing lag). Override with `--window-days`.
- **Deduplicated**: results are deduplicated by URL before scoring. The same Reddit thread appearing in 3 different queries counts as one row, with all topic/query attributions preserved in `_dedup_sources`.
- **No garbage**: posts with `relevance_score < min-relevance` (default 40) are dropped from the CSV. The full pre-filter set is kept in `output/classified_results.jsonl` for audit.
- **Account guidance is explicit**: every actionable row tells the user whether to engage from `engage_company` or `engage_dummy`, and `do_not_engage` rows explain why.
- **Safety guardrails**: the classifier prompt forbids recommending dishonest behavior, brigading, or `engage_company` actions on direct competitor attacks. See [`references/safety-guardrails.md`](references/safety-guardrails.md).
- **Reproducibility**: re-running on a different week produces a comparable second snapshot. The full `output/` folder + `output/serp_results.jsonl` is the audit trail; you can re-classify with a different prompt without re-paying for SERP.

## How this skill chains with skills 01 and 02

```
Skill 01 (visibility audit) → AEO scorecard, brand_profile.json
Skill 02 (content recommendations) → on-site content roadmap (CSV + PDF)
Skill 03 (this - social listening) → off-site engagement queue (weekly CSV + PDF)
```

01 + 02 close the **owned-content** gap. 03 closes the **earned-conversation** gap. They share `brand_profile.json` and a single Apify SERP actor (`apidojo/google-search-scraper`).

## References

- [`references/output-schema.md`](references/output-schema.md) - exact 13-column CSV spec + nested JSONL form
- [`references/platform-strategy.md`](references/platform-strategy.md) - which platforms work for which brand types, dorking patterns, realistic indexing yield per platform
- [`references/relevance-categories.md`](references/relevance-categories.md) - the 13 relevance_category enum values, when each applies
- [`references/recommended-actions.md`](references/recommended-actions.md) - the 5 recommended_action enum values, when to use company vs dummy account
- [`references/safety-guardrails.md`](references/safety-guardrails.md) - what the classifier must never recommend
- [`templates/discovery_plan_prompt.md`](templates/discovery_plan_prompt.md) - system prompt loaded by `plan_discovery.py`
- [`templates/relevance_classification_prompt.md`](templates/relevance_classification_prompt.md) - system prompt loaded by `classify_results.py`
- [`examples/sample-row.md`](examples/sample-row.md) - fully-worked example rows across categories
