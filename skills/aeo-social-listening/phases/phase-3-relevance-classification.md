# Phase 3 - Relevance classification

**Goal:** for every successful row in `output/serp_results.jsonl`, the judge LLM produces:
- `relevance_score` (0–100)
- `relevance_label` (low / medium / high)
- `relevance_category` (one of 13 enums - see [`../references/relevance-categories.md`](../references/relevance-categories.md))
- `recommended_action` (one of 5 - see [`../references/recommended-actions.md`](../references/recommended-actions.md))
- `reason` (one sentence - why this category, why this action)

Output: `output/classified_results.jsonl`.

## Why batched

Each LLM call classifies ~10 results at a time, not 1. A single Anthropic call with the full classification prompt + 10 results is roughly the same input-token cost as the prompt alone, so batching reduces total spend by ~10× without loss of fidelity. The judge sees the topic + the brand profile + the 10 results in one call and returns 10 classifications.

## Steps

1. **Confirm prerequisites:**
 - `output/serp_results.jsonl` exists with successful rows
 - `output/brand_profile.json` is present
 - LLM key is set

2. **Run classification:**
 ```bash
 python scripts/classify_results.py \
 --serp-results output/serp_results.jsonl \
 --brand-profile output/brand_profile.json \
 --plan output/discovery_plan.json \
 --batch-size 10 \
 --concurrency 4 \
 --judge-provider anthropic \
 --out output/classified_results.jsonl
 ```

3. **Manual spot-check** (mandatory) - pick 5 rows spanning different `relevance_category` values and read them. Does the recommended action make sense given the post snippet? Does the reason hold up? If 1 of 5 is wrong, tighten the prompt and re-classify.

4. **Aggregate sanity (printed automatically):**
 - Distribution of `relevance_label` (e.g., `high: 22 · medium: 84 · low: 206`)
 - Distribution of `relevance_category` (catches a stuck classifier - if 90% are `irrelevant`, something's off)
 - Distribution of `recommended_action`
 - Per-platform classification: which platform yielded the most `high`-relevance rows

## Output schema

```json
{
 "row_id": "T01-Q1__pos1",
 "topic_id": "T01",
 "query_id": "T01-Q1",
 "platform": "reddit",
 "position": 1,
 "url": "https://www.reddit.com/r/ProductManagement/comments/.../",

 "relevance_score": 85,
 "relevance_label": "high",
 "relevance_category": "customer_question",
 "recommended_action": "engage_company",
 "reason": "Post-author is asking which feedback tool to pick for an async product team - exact ICP, perfect spot to comment with a brief, helpful answer from the brand's official Reddit account."
}
```

## How the judge thinks (rubric the prompt enforces)

The classifier reads each post (title + snippet) and the surrounding context (which topic + query produced it, which platform it's on, the brand profile) and works through:

1. **Is this even relevant?** If the post is off-topic / irrelevant noise (a person named "Acme" who isn't related to the brand; a real-estate listing whose snippet happens to mention "feedback"), set `relevance_score < 30` and `relevance_category: irrelevant`. These are dropped in Phase 4.

2. **What kind of opportunity is this?** Pick exactly one `relevance_category` from the 13 enums. If multiple fit, pick the most actionable one (e.g., `customer_question` over `category_question` if the post explicitly names the brand asking how to do X).

3. **Should we engage and how?** Pick exactly one `recommended_action` from the 5 enums. The choice depends on:
 - **Audience fit** - is this our ICP?
 - **Tone match** - would the brand's official voice land or feel salesy?
 - **Topic risk** - is this a politically charged thread, a competitor smear we'd be amplifying, a complaint where engaging looks defensive?
 - **Account fit** - `engage_company` for direct brand questions / praise / support; `engage_dummy` for thought-leadership comments / category discussions where official corp would feel spammy; `amplify_company` for third-party praise; `observe_only` for trend research; `do_not_engage` when engaging would hurt more than help.

4. **Score the priority.** `relevance_score` is the answer to "if we only had time for 10 of these this week, would this be in the top 10?". 70+ is "yes, do it". 40–69 is "worth a look". Below 40 is "skip / drop from CSV".

## Safety guardrails (enforced by the prompt)

- Never `engage_company` on a direct competitor attack - at most `observe_only`. See [`../references/safety-guardrails.md`](../references/safety-guardrails.md).
- Never recommend creating fake user accounts to inflate engagement, brigading, or astroturfing.
- Never recommend disclosing confidential info to win an argument.
- `engage_dummy` means a real personal account (employee, founder, customer) - not a fake persona.

## Common pitfalls

- **Over-classifying as `pitch_opportunity`** - every "I'm looking for X" post looks like a pitch op to a tired classifier. The prompt is told that pitch_opportunity is the most aggressive category and should require explicit ICP fit and clear unmet need.
- **Under-classifying brand mentions** - if the post's title / snippet contains the brand name in a meaningful way, relevance_score should default to ≥ 60 unless clearly off-topic.
- **Recommending `engage_company` for everything** - feels safe but is wrong. The brand's official voice loses credibility if it shows up in every adjacent thread; `engage_dummy` is the right call ~30–40% of the time.
- **Treating low yield as bad classification** - if the SERP only returned 5 results for a query, low row count is normal, not a sign of a broken classifier.

## References

- [`../references/relevance-categories.md`](../references/relevance-categories.md) - full enum + when to use each
- [`../references/recommended-actions.md`](../references/recommended-actions.md) - when company vs dummy account, when not to engage
- [`../references/safety-guardrails.md`](../references/safety-guardrails.md) - what the classifier must never recommend
- [`../templates/relevance_classification_prompt.md`](../templates/relevance_classification_prompt.md) - the actual system prompt
