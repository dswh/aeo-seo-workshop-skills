# Phase 4 - Reporting

**Goal:** turn `output/classified_results.jsonl` into:

1. `output/social_listening.csv` - the 13-column spec from the brief, deduplicated, relevance ≥ threshold
2. `output/social_listening.xlsx` - same with conditional formatting + 3 helper columns
3. `output/social_listening_report.pdf` - weekly digest with charts, top opportunities, what to act on
4. `output/social_listening_executive_summary.md` - one-page markdown for Slack

## CSV columns (per the brief)

| # | Column | Source |
|---|---|---|
| 1 | `topic` | from discovery_plan, joined by topic_id |
| 2 | `query` | the actual `search_query` string that found this result |
| 3 | `platform` | reddit / x / linkedin / instagram / facebook / other |
| 4 | `position` | SERP rank (1-10) |
| 5 | `title` | from apidojo |
| 6 | `url` | normalized (utm/fragment/amp stripped) |
| 7 | `snippet` | from apidojo |
| 8 | `relevance_score` | 0–100 from classifier |
| 9 | `relevance_label` | low / medium / high |
| 10 | `relevance_category` | one of 13 enums |
| 11 | `recommended_action` | one of 5 enums |
| 12 | `reason` | one-sentence why |
| 13 | `processed_at` | UTC timestamp |

(XLSX adds `topic_id`, `query_id`, `_dedup_sources` as helper columns at the front.)

## Steps

1. **Compile:**
 ```bash
 python scripts/compile_sheet.py \
 --classified output/classified_results.jsonl \
 --plan output/discovery_plan.json \
 --min-relevance 40 \
 --out-csv output/social_listening.csv \
 --out-xlsx output/social_listening.xlsx
 ```

 The script:
 - Joins each classified row with topic title from the discovery plan
 - **Deduplicates by normalized URL** - strips `utm_*` / `?fbclid=` / `#hash` / `/amp/`, lowercases scheme + host. The same Reddit thread surfacing across 3 queries collapses to one row, with `_dedup_sources` listing all `query_id`s that found it.
 - Drops rows with `relevance_score < min-relevance` (default 40)
 - Drops rows with `relevance_category: irrelevant` regardless of score
 - Validates remaining rows against the 13-column schema
 - Writes CSV (clean 13 columns) and XLSX (16 columns with helpers + conditional formatting)

2. **Render PDF:**
 ```bash
 python scripts/render_pdf_report.py \
 --xlsx output/social_listening.xlsx \
 --plan output/discovery_plan.json \
 --brand-profile output/brand_profile.json \
 --out output/social_listening_report.pdf
 ```

 Also writes `output/social_listening_executive_summary.md`.

3. **Hand off** in chat:
 ```
 Social listening - week of YYYY-MM-DD
 - 312 raw posts → 47 relevant after dedup + filter
 - Top action: 23 engage_company · 8 engage_dummy · 5 amplify · 11 observe
 - Most opportunity: reddit (28 high-relevance posts)
 - Top 3 to act on this week:
 1. [reddit] r/ProductManagement - "Pendo too expensive for our team, alternatives?"
 → engage_company, pitch_opportunity (relevance 92)
 2. [linkedin] Head of Product post on async feedback → engage_dummy (88)
 3. [reddit] r/SaaS thread comparing in-app survey tools → engage_company (85)
 - Files: output/social_listening.{csv,xlsx,pdf,md}
 ```

## PDF structure

### Section 1 - This week at a glance (page 1)
- Window: `after_date` → today, day count
- Total raw posts found, total after dedup + relevance filter
- **Action breakdown donut**: engage_company / engage_dummy / amplify_company / observe_only / do_not_engage
- **Top 5 highest-priority posts** (sorted by relevance_score desc)

### Section 2 - Charts
- **Action-type donut**
- **Category bar** - count per relevance_category (drops `irrelevant`)
- **Per-platform stacked bar** - high / medium relevance counts per platform (proves where the signal is)
- **Topic yield bar** - relevant rows per topic (helps the user see which topics are paying off)

### Section 3 - The action queue (this week's to-do)
Sorted by `recommended_action` then `relevance_score`. Shows: platform · title · URL · category · reason. The user works the list top-to-bottom; engage_company first, then engage_dummy, then amplify, then observe.

### Section 4 - Per-platform breakdown
For each platform: count of relevant posts, top 3 categories surfaced, suggested 1-line strategy ("reddit is paying off this week - increase reddit query weight next run").

### Section 5 - Per-topic breakdown
For each topic from the discovery plan: how many relevant posts surfaced, action distribution, whether to keep / drop / refine the topic next week.

### Section 6 - Methodology
- Engines used (apidojo only)
- Window dates
- Plan summary (topics × queries × platforms)
- Classifier model + spot-check confirmation
- Rows skipped (with reason counts)

## Color conventions in the XLSX and PDF

| Field | Value | Color |
|---|---|---|
| `relevance_label` | high | green |
| | medium | yellow |
| | low | gray (filtered out anyway) |
| `recommended_action` | engage_company | blue |
| | engage_dummy | teal |
| | amplify_company | green |
| | observe_only | gray |
| | do_not_engage | red |
| `relevance_score` | data bar 0–100 | blue gradient |

## Common pitfalls

- **Forgetting to dedup before filter** - same URL classified twice (because two different queries surfaced it) would yield two rows with the same content but possibly different scores. Dedup keeps the highest-scoring classification.
- **Filtering too aggressively** - `--min-relevance 60` will produce 5 rows on a slow week and look like the skill is broken. 40 is the right default.
- **Treating the action queue as exhaustive** - engage_company rows still need a human to write the actual reply. The skill recommends; the human writes.
- **Skipping the PDF** - the CSV is for engineers; the PDF is what marketing / community managers will actually open. Both should be produced every run.
