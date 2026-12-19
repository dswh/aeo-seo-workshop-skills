# On-Page Optimization Plan - example.com/blog/forecast-accuracy

**Target keyword:** sales forecast accuracy · **Current position (if known):** 18 · **Created:** 2026-04-26

## 1. Diagnosis

The page targets the right intent (informational, "how to improve forecast accuracy") but is leaving three big things on the table: the H1 doesn't contain the keyword, the article is 1,100 words versus a SERP average of 2,400, and 6 of the 8 entities every top page covers (sandbagging, pipeline coverage ratio, weighted forecast, etc.) are missing entirely. Fixing those three should move the page into the top 10 within a typical 4–8 week window.

## 2. Title rewrite

**Current:** "Why Your Forecast Is Always Wrong (And How to Fix It)" (53 chars)
**New:** "How to Improve Sales Forecast Accuracy: A 2026 Playbook" (56 chars)
**Why:** The current title is engaging but buries the keyword and misses the "how to" intent that dominates the SERP (7/8 top results lead with "how to"). The new title puts the primary keyword in the first 50% and adopts the SERP-winning pattern.

## 3. Meta description rewrite

**Current:** *"Most sales teams get their forecast wrong. We explain why."* (62 chars - too short and too vague)
**New:** *"Sales forecast accuracy under 5%: the 6 inputs every RevOps team should track, the 3 most common biases that distort numbers, and a quarterly playbook."* (155 chars)

## 4. URL slug

Keep `/blog/forecast-accuracy`. The current slug is clean and contains the topic. Changing it would require a 301 and lose link equity for marginal gain.

## 5. Heading changes

| Action | Current | Proposed | Why |
|---|---|---|---|
| Rewrite H1 | "Why your forecast is always wrong" | "How to Improve Sales Forecast Accuracy" | Mirrors the new title and surfaces the keyword |
| Add H2 | - | "How to calculate weighted forecast (with formula)" | Covered in 8/8 SERP results |
| Add H2 | - | "Pipeline coverage ratio: what 'good' looks like" | Covered in 6/8 |
| Add H2 | - | "The 3 forecast biases (and how to spot them)" | Covered in 5/8 |
| Promote | "FAQ" appears as H4 inside conclusion | Promote to H2 with 4 questions | FAQs typically pull featured-snippet eligibility |

## 6. Content additions

### Add: How to calculate weighted forecast (with formula)
**Why:** This is in 8/8 top-ranking pages and is the single biggest entity gap.
**Cover:**
- The formula: `Weighted forecast = Σ (deal value × stage probability)`
- A worked example: 3 deals, different stages, total weighted vs. unweighted
- When weighted is misleading (e.g., when stage probabilities are stale)
- Pull a stat from Pavilion's 2026 RevOps Compensation Report on weighted-forecast adoption
**Length:** ~350 words.

### Add: Pipeline coverage ratio
**Why:** 6/8 top results cover this. It anchors the "how much pipeline do we need" question.
**Cover:**
- Definition: open pipeline ÷ remaining target
- Industry benchmarks (3–4× for SaaS at growth stage)
- How RevOps Rachel uses it in QBRs
**Length:** ~250 words.

### Add: The 3 forecast biases
**Why:** 5/8 top results have a bias section; ours has none.
**Cover:**
- Sandbagging
- End-of-quarter heroics
- "Sales rep optimism tax"
- For each: how to detect and how to correct
**Length:** ~400 words.

## 7. Content edits to existing sections

| Existing section | Issue | Edit |
|---|---|---|
| "Why forecasts go wrong" (H2) | Anecdotal, no data | Add a stat from the Pavilion report ("76% of growth-stage SaaS miss forecast by >10%") and one customer example |
| "How to fix it" (H2) | Lists 12 generic tips | Cut to the 5 most concrete; each tip should reference a specific entity (CRM hygiene, pipeline coverage, weighted forecast) |
| Conclusion | Generic CTA "talk to sales" | Replace with a specific next step: "Run our 5-minute forecast accuracy diagnostic" linking to a real tool or template |

## 8. Entities and concepts to add (must-mention)

| Entity | In top SERP results | On our page now? | Where to add |
|---|---|---|---|
| Weighted forecast | 8/8 | ❌ | New H2 (above) |
| Pipeline coverage ratio | 6/8 | ❌ | New H2 (above) |
| Sandbagging | 5/8 | ❌ | New "biases" H2 |
| Stage probability | 5/8 | ❌ | Inside weighted forecast section |
| Forecast variance | 8/8 | ✅ | (already covered) |
| CRM hygiene | 6/8 | ✅ | (already covered) |
| Quota attainment | 4/8 | ❌ | Mention in intro |

## 9. Internal links to add

- → `/product/forecast` using anchor "Acme's forecasting module" (in the "How to fix it" section, as one example of tooling)
- → `/customers/notion` using anchor "Notion's RevOps team cut variance to 4%" (as a proof point inside the bias section)
- → `/blog/revops-automation-tools` using anchor "RevOps automation tools" (in the conclusion)

## 10. Internal links to remove or fix

- The link to `/blog/old-pipeline-post-2022` is dead (404). Remove or 301 to the new pipeline coverage section above.
- The anchor "click here" linking to `/contact` should become "talk to a RevOps specialist".

## 11. Word count adjustment

- **Current:** 1,100 words
- **SERP top-8 average:** 2,400 words
- **Target:** 2,500–2,600 words. (≈ +1,400 words from the additions above; do not pad existing thin sections beyond what they need.)

## 12. Schema additions

- Currently: `Article` only.
- Add: `FAQPage` schema for the new FAQ section. Delegate JSON-LD generation to `schema-markup-generator`.

## 13. Other changes

- 4 images missing alt text - add descriptions
- The hero illustration is 720KB PNG - convert to WebP (~120KB), add `fetchpriority="high"` and explicit `width`/`height`
- Update `dateModified` in the existing `Article` schema after publishing

## 14. Order of operations

1. **Rewrite the H1 + title + meta description** (15 minutes; biggest CTR + relevance lift)
2. **Add the three missing H2 sections** (weighted forecast, pipeline coverage ratio, biases) - this closes the entity gap and brings word count to target
3. **Edit existing sections** with stats and a customer example
4. **Add FAQPage schema** + fix internal links + alt text + image conversion
5. **Re-request indexing** in Google Search Console

## 15. Expected impact & how to measure

- Movement should appear in 2–6 weeks. Target: top 10 in 8 weeks.
- Watch position for "sales forecast accuracy" in GSC weekly.
- Watch CTR on the page - title rewrites typically move CTR before position.
- Re-evaluate at 30 days. If no movement, the issue is likely intent (does the page truly match commercial-investigation? we treated it as informational) or page authority (might need a few quality backlinks).

## Appendix - comparison data

- `current.json` - fetched page data (title, headings, entities, word count)
- `outlines.json` - SERP top-8 outlines (average 2,400 words; 8 common entities)
- `gaps.json` - gap report from `compare.py`
