# Output schema - social listening

This skill produces the **flat CSV/XLSX** the user asked for, plus an intermediate **classified JSONL** for full traceability.

## 1. Flat CSV (`output/social_listening.csv`)

The 13-column schema from the brief, in this exact order:

| # | Column | Type | Constraints |
|---|---|---|---|
| 1 | `topic` | string | non-empty (joined from discovery_plan via topic_id) |
| 2 | `query` | string | the actual `search_query` string fired (with `site:` + `after:` dorks) |
| 3 | `platform` | enum | `reddit` / `x` / `linkedin` / `instagram` / `facebook` / `other` |
| 4 | `position` | int | 1–10 (first page only) |
| 5 | `title` | string | from apidojo |
| 6 | `url` | string | normalized: scheme + host lowercased, `?utm_*` / `?fbclid=` / `#fragment` / `/amp/` stripped |
| 7 | `snippet` | string | from apidojo `description` |
| 8 | `relevance_score` | int | 0–100 |
| 9 | `relevance_label` | enum | `low` (0–39) / `medium` (40–69) / `high` (70–100) |
| 10 | `relevance_category` | enum | one of 13 - see [`relevance-categories.md`](relevance-categories.md) |
| 11 | `recommended_action` | enum | `engage_company` / `engage_dummy` / `amplify_company` / `observe_only` / `do_not_engage` |
| 12 | `reason` | string | one sentence (40–250 chars) explaining the category + action choice |
| 13 | `processed_at` | string | UTC ISO timestamp when this row was classified |

### Filtering rules (applied at compile time)

- Rows with `relevance_score < min_relevance` (default 40) → dropped
- Rows with `relevance_category: irrelevant` → dropped regardless of score
- Rows that failed apidojo (`ok: false`) → never made it to classification, never appear here
- Duplicate URLs → collapsed to a single row keeping the **highest-relevance classification**, with the dropped query_ids preserved in the helper column (XLSX) `_dedup_sources`

## 2. XLSX helper columns (added at the front, not in CSV)

| Column | Source |
|---|---|
| `topic_id` | from discovery plan (T01, T02, …) |
| `query_id` | the query that produced the kept-after-dedup row (e.g., T01-Q1) |
| `_dedup_sources` | comma-separated list of all query_ids that found this URL (so the user sees a row hit by 3 different queries is real signal) |

## 3. Classified JSONL (`output/classified_results.jsonl`)

One JSON line per (query × position) BEFORE dedup or filter. Kept as the audit trail and so the user can re-classify with a different threshold without re-running search.

```json
{
 "row_id": "T01-Q1__pos1",
 "topic_id": "T01",
 "topic_title": "brand mentions",
 "query_id": "T01-Q1",
 "search_query": "site:reddit.com \"Acme\" after:2026-04-19",
 "platform": "reddit",
 "position": 1,
 "title": "Anyone using Acme for in-app feedback? - r/ProductManagement",
 "url": "https://www.reddit.com/r/ProductManagement/comments/abc123/",
 "snippet": "We've been evaluating Acme vs Pendo for our async product team and...",
 "relevance_score": 85,
 "relevance_label": "high",
 "relevance_category": "customer_question",
 "recommended_action": "engage_company",
 "reason": "Post-author is asking which feedback tool to pick for an async product team - exact ICP, perfect spot to comment with a brief, helpful answer from the brand's official Reddit account.",
 "processed_at": "2026-04-27T12:36:14Z",
 "_judge": { "provider": "Anthropic", "model": "claude-opus-4-7" }
}
```

## Conditional formatting (XLSX)

| Field | Rule |
|---|---|
| `relevance_score` | Data bar 0–100, blue gradient |
| `relevance_label` | high green · medium yellow · low gray |
| `recommended_action` | engage_company blue · engage_dummy teal · amplify_company green · observe_only gray · do_not_engage red |
| `relevance_category` | (no fill - too many enum values; users filter via the XLSX filter dropdown) |

Header frozen, columns autosized.

## Validation

`scripts/compile_sheet.py` validates each post-dedup, post-filter record before writing:

- All 13 columns present
- Types match
- Enums match exact strings
- `relevance_score` matches `relevance_label` band (e.g., score 85 must be `high`)
- `position` in [1, 10]
- `url` is a valid http(s) URL
- `processed_at` is parseable ISO timestamp
- `reason` length within [40, 250] chars
- **Safety re-check** - `recommended_action == engage_company` combined with
 `relevance_category == competitor_mention` AND any aggressive keyword in `reason`
 (attack / smear / trash / destroy / humiliate / expose / burn / takedown /
 shame / call out / dunk on / drag / roast) is rejected as a duplicate of the
 guardrail in `scripts/classify_results.py`. See [`safety-guardrails.md`](safety-guardrails.md).

Failing rows are logged with the offending field and excluded (with a count + first 10 reasons in the PDF methodology section).
