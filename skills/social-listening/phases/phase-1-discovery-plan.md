# Phase 1 - Discovery plan

**Goal:** end the phase with `output/discovery_plan.json` listing the platforms to query, the topics worth listening on, and the ready-to-fire Google search strings (with `site:` and `after:` dorks already baked in) - plus a brief reasoning note for each platform pick.

The plan is created by **one** LLM call to a judge model with the prompt at [`../templates/discovery_plan_prompt.md`](../templates/discovery_plan_prompt.md). The script just prepares inputs, calls the LLM, validates the response, and writes the file.

## Steps

1. **Confirm prerequisites:**
 - `output/brand_profile.json` exists (from Brand Visibility or hand-crafted)
 - `ANTHROPIC_API_KEY` (or other LLM key) is set
 - `APIFY_TOKEN` is set (Phase 2 needs it; checking here saves a wasted Phase 1 if it's missing)

2. **Run the planner:**
 ```bash
 python scripts/plan_discovery.py \
 --brand-profile output/brand_profile.json \
 --window-days 8 \
 --topics-target 6 \
 --queries-per-topic 2 \
 --judge-provider anthropic \
 --out output/discovery_plan.json
 ```

 Optional overrides:
 - `--platforms reddit,linkedin,x` - bypass the LLM's platform selection
 - `--judge-model claude-opus-4-7`
 - `--dry-run` - print what would be planned without calling the LLM

3. **Show the user the plan** (always - this is the cheap human-in-the-loop checkpoint before anything spends Apify credits):
 ```
 Platforms selected (with reasoning):
 - reddit : B2B SaaS audience asks technical/decision questions here
 - linkedin : where the brand's ICP (Heads of Product) post and discuss
 - x : industry chatter; lower yield since 2023 indexing changes
 - (instagram, facebook deprioritized - mostly profile pages, low signal for B2B)

 Topics (6) and queries (2 per topic per platform = 36 total queries):
 T01 brand mentions
 - site:reddit.com "Acme" after:2026-04-19
 - (site:twitter.com OR site:x.com) "Acme" after:2026-04-19
 - site:linkedin.com "Acme" after:2026-04-19
 T02 competitor mentions (Pendo, Sprig, FullStory)
 - site:reddit.com ("Pendo" OR "Sprig" OR "FullStory") after:2026-04-19
 ...
 ```

 Ask the user one question:
 > Plan above will fire 36 apidojo searches (~$0.30) + 4 LLM classification batches (~$0.50). Proceed? (y/n)

4. **Loop on edits** if the user wants to add/remove a topic, swap a competitor, or restrict platforms. Re-run the planner with the override flags.

## Topic and query strategy (what the planner aims for)

- **Topic granularity**: a topic is a *theme*, not a single phrase. Each topic gets 1–N queries that probe it from different angles.
- **Coverage**: across all topics, the plan should cover:
 - **Brand mentions** - direct mentions of the brand name and aliases
 - **Competitor mentions** - direct mentions of named competitors (always include `alternative` / `vs` queries - these are pitch-opportunity gold)
 - **Category discussion** - broad conversation about the product category (where the brand can establish thought leadership)
 - **Use-case discussion** - narrower threads about the specific problem the brand solves
 - **Adjacent territory** - communities where the ICP hangs out (e.g., r/ProductManagement for a product-feedback tool); even if the brand isn't named, these are credibility-building opportunities
 - **Industry news / trends** - for trend-jacking and timely commentary

- **Per-topic query count** (`--queries-per-topic`, default 2): keeps the plan from ballooning. Each query is fired against each selected platform, so 2 queries × 4 platforms × 6 topics = 48 SERP calls. Adjust based on budget.

## Platform-aware dorking

The planner always emits **fully-formed Google search strings** ready for Phase 2 - no per-platform formatting needed downstream:

| Platform | Dork pattern |
|---|---|
| Reddit | `site:reddit.com "<term>" after:YYYY-MM-DD` |
| X | `(site:twitter.com OR site:x.com) "<term>" after:YYYY-MM-DD` |
| LinkedIn | `(site:linkedin.com/posts OR site:linkedin.com/pulse) "<term>" after:YYYY-MM-DD` |
| Instagram | `site:instagram.com "<term>" after:YYYY-MM-DD` |
| Facebook | `site:facebook.com "<term>" after:YYYY-MM-DD` |

Realistic yield expectations are documented in [`../references/platform-strategy.md`](../references/platform-strategy.md). The planner is told to weight platform selection accordingly.

## Output contract

`output/discovery_plan.json`:

```json
{
 "brand": "Acme",
 "generated_at": "2026-04-27T12:34:00Z",
 "window_days": 8,
 "after_date": "2026-04-19",
 "selected_platforms": [
 { "platform": "reddit", "reason": "B2B SaaS audience asks technical questions here" },
 { "platform": "linkedin", "reason": "ICP (Heads of Product) post and engage here" },
 { "platform": "x", "reason": "industry chatter; lower yield since 2023" }
 ],
 "deprioritized_platforms": [
 { "platform": "instagram", "reason": "B2B SaaS - IG yields mostly profile pages, not real conversations" },
 { "platform": "facebook", "reason": "same as IG; rare for B2B technical buyers to discuss tools here" }
 ],
 "topics": [
 {
 "id": "T01",
 "title": "brand mentions",
 "intent": "monitor direct mentions of the brand and aliases",
 "queries": [
 {
 "id": "T01-Q1",
 "platform": "reddit",
 "search_query": "site:reddit.com \"Acme\" after:2026-04-19"
 },
 {
 "id": "T01-Q2",
 "platform": "linkedin",
 "search_query": "(site:linkedin.com/posts OR site:linkedin.com/pulse) \"Acme\" after:2026-04-19"
 }
 ]
 },
 ...
 ],
 "approved_at": "2026-04-27",
 "approved_by": "user"
}
```

## Quality bar before exiting Phase 1

- 3–5 selected platforms with explicit reasoning each
- 4–8 topics covering brand / competitors / category / use-cases / adjacent / news
- Every query has a fully-formed `search_query` string with `site:` AND `after:` dorks
- `after_date` matches `today - window_days`
- User has approved (`approved_at` stamped)

## Common pitfalls

- **Generating too many queries** - keeps Phase 2 cost down. 30–60 queries is the sweet spot.
- **Quoting too aggressively** - `"Acme"` only matches exact case-insensitive token; without quotes you get loose matches. Use quotes for proper nouns + multi-word terms; skip them for broad themes.
- **Forgetting to include `after:` on every query** - without the date dork you get years of stale posts. The validator catches this.
- **Selecting Instagram/Facebook for B2B brands** - wastes credits on profile-page hits. The planner should justify each pick.
- **Not running brand-mention queries** - easy to fixate on competitor / category and miss the brand's own mentions. Always include T01.
