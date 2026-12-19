# Phase 2 - Search execution

**Goal:** run every approved query in `output/discovery_plan.json` through Apify's `apidojo/google-search-scraper` actor, save the raw + normalized first-page results to `output/serp_results.jsonl`.

## Engine

Single Apify actor - `apidojo/google-search-scraper` - with `maxItemsPerQuery: 10` (first page only). No alternatives. The same actor is used by Brand Visibility's Apify SERP fallback so there's one auth + billing surface.

## Steps

1. **Pre-flight:**
 ```bash
 python scripts/search_serp.py --check 2>&1
 ```
 Confirms `APIFY_TOKEN` is set and the apidojo actor is reachable.

2. **Show cost estimate** based on plan size:
 ```
 Plan: 6 topics × 4 platforms × 2 queries = 48 SERP calls
 Estimated cost: ~$0.30–$0.50 (apidojo @ ~$0.005–$0.01/query)
 Proceed? (y/n)
 ```

3. **Run the sweep:**
 ```bash
 python scripts/search_serp.py \
 --plan output/discovery_plan.json \
 --concurrency 4 \
 --out output/serp_results.jsonl
 ```
 - `--concurrency 4` - keeps Apify's rate limit happy
 - Retries on 429 with exponential backoff (max 3)
 - Each (topic, platform, query) call produces 0–10 result rows in the JSONL
 - Failures are logged but do not abort the run

4. **Mid-run sanity check** (printed every 10 queries):
 - Per-platform yield (e.g., `reddit: avg 6.3 results/query · linkedin: 2.1 · x: 0.8`)
 - Queries returning 0 results (often a too-specific quote)
 - Total raw result count so far

5. **Final summary:**
 ```
 Plan: 48 queries fired. 47 succeeded, 1 failed (reddit T03-Q2 - apidojo timeout).
 Total raw results: 312
 Per-platform yield: reddit 184 · linkedin 67 · x 38 · instagram 15 · facebook 8
 ```

## Per-row schema (`output/serp_results.jsonl`)

One JSON line per **organic result**, not per query (so a query that returned 7 results becomes 7 lines):

```json
{
 "row_id": "T01-Q1__pos1",
 "topic_id": "T01",
 "topic_title": "brand mentions",
 "query_id": "T01-Q1",
 "search_query": "site:reddit.com \"Acme\" after:2026-04-19",
 "platform": "reddit",
 "after_date": "2026-04-19",
 "fetched_at": "2026-04-27T12:35:01Z",
 "ok": true,
 "error": null,

 "position": 1,
 "title": "Anyone using Acme for in-app feedback? - r/ProductManagement",
 "url": "https://www.reddit.com/r/ProductManagement/comments/.../",
 "snippet": "We've been evaluating Acme vs Pendo for our async product team and...",
 "displayed_url": "www.reddit.com › r/ProductManagement",
 "raw": { ... full apidojo item ... }
}
```

For queries that returned zero results, one row is emitted with `ok: true` and no result fields populated (so Phase 3 / 4 can still account for the query without the planner's count being misleading).

For queries that errored, one row is emitted with `ok: false, error: "..."`.

## URL normalization (deferred to Phase 3 dedup)

URLs come back from Google with tracking parameters, fragment IDs, AMP variants, etc. The dedup step in Phase 4 normalizes them (strip `?utm_*`, `#`, `/amp/`, leading `www.`); Phase 2 stores them as-returned so the audit trail is intact.

## Quality bar before exiting Phase 2

- ≥ 90% query success rate
- Every (topic × platform) pair has at least one row in the JSONL (even if zero-result rows)
- No abort on individual query failures - the run completes regardless

## Common pitfalls

- **Hitting rate limits** - apidojo is generous but parallel runs across multiple skills can trip it. `--concurrency 4` is the sweet spot.
- **Treating low yield as a bug** - Instagram returning 0 results for B2B brands is expected, not broken. Phase 1's `deprioritized_platforms` already warned about this.
- **Forgetting to `--check` first** - always cheap to confirm `APIFY_TOKEN` is valid before kicking off a 48-query sweep.
- **Re-running without cleaning** - `search_serp.py` overwrites `output/serp_results.jsonl` by default. Pass `--append` if you want to add to a previous run (rare; usually just re-run from scratch).
