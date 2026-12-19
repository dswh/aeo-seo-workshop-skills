---
name: on-page-optimizer
description: "Use when the user has an existing webpage and wants to optimize it to rank for a specific target keyword. Triggers on requests like \"optimize this page for [keyword]\", \"improve SEO of this URL\", \"this page isn't ranking\", \"rank this for X\", \"rewrite the title\", \"fix the title\", \"rewrite my meta description\", \"improve the meta\", \"page is on page 2\", \"this title is bad\", \"is this page optimized for [keyword]\", \"what's wrong with this page\". Compares the current page against the top SERP results, finds gaps in title, meta, headings, entity coverage, internal links, and word count, and outputs a concrete change list."
---

# On-Page SEO Optimizer

Takes an existing URL and a target keyword, compares the page against the current top SERP results, and produces an actionable change list: what to rewrite, what to add, what to remove. Not an audit (that's `technical-seo-audit`); not a plan for new content (that's `content-planner` → `content-creator`). This is "the page exists, make it rank."

## When to use

- A user has a page that ranks position 11–30 (or not at all) and wants to push it into the top 10
- A page used to rank but has slipped (Google Search Console shows declining clicks/position)
- A page is targeting the wrong keyword and the user wants to retarget it
- A new page just shipped and the user wants a final pass before promoting it

If the page does not exist yet, use `content-planner` (then `content-creator`). If the page has technical/indexing issues, run `technical-seo-audit` first - there's no point optimizing a page that's noindexed.

## Inputs

Required:
- **URL** of the existing page
- **Target keyword** to rank for

Optional but recommended:
- **Country / language** (default `us / en`)
- **Brand / audience / product context** - read any brand, ICP, or product documentation available in the workspace. If none exists, the skill will run `_shared/fetch_brand_context.py` against the page's domain to derive a fresh snapshot.
- **Internal sitemap or list of pages** for internal-link suggestions

**Always crawl fresh.** Every run must re-fetch the target page and re-fetch the SERP - the goal is to compare *what's live now* against *what's ranking now*.

## Steps

1. **Fetch a fresh brand-context snapshot** if no brand documentation is loaded in the workspace:

 ```bash
 python _shared/fetch_brand_context.py https://<page-domain> --out brand.json
 ```

 This grounds the rewrites in current voice, lists internal pages available for linking, and prevents the model from inventing copy that contradicts the live brand. Skip if richer brand context is already provided.

2. **Fetch the current page**:

 ```bash
 python scripts/fetch_page.py <url> --out current.json
 ```

 Output: title, meta, headings, body text, links, schema, word count.

3. **Fetch the SERP + outlines** for the target keyword (self-contained ):

 ```bash
 python scripts/fetch_serp_outlines.py "<keyword>" --top 8 --out outlines.json
 ```

 Auto-picks Apify (if `APIFY_TOKEN`) → SerpApi (if `SERPAPI_KEY`) → DuckDuckGo HTML. Writes the `aggregate.{common_h2_themes, common_entities, avg_word_count}` and `people_also_ask` shape `compare.py` reads.

4. **Compare** the current page to the top results:

 ```bash
 python scripts/compare.py current.json outlines.json --keyword "<keyword>" --out gaps.json
 ```

 The comparator computes:
 - Title match strength (does the page's title contain the keyword? where? is it competitive in length?)
 - Meta description presence and keyword inclusion
 - Heading coverage vs common H2 themes
 - Entity coverage vs SERP common entities
 - Word count vs SERP average (under-served pages typically need ~1.0–1.15× the average)
 - Internal-link count
 - Schema presence

5. **Read** `gaps.json` and synthesize. For each gap:
 - **Severity:** P0 (likely blocking ranking - e.g., keyword missing from title and H1) / P1 (significant gap - entity coverage <50% of SERP common entities) / P2 (polish)
 - **Concrete change:** the literal new title, the literal added section, the specific entity to mention.

6. **Apply brand and audience context** (from workspace docs and/or the fresh `brand.json` from step 1): make sure rewritten copy matches the live brand voice; only suggest internal-link targets that actually exist on the site; never recommend phrasing the brand has explicitly forbidden.

7. **Write the optimization plan** using the exact template below.

## Output format

ALWAYS use this exact template:

```markdown
# On-Page Optimization Plan - [URL]

**Target keyword:** [keyword] · **Current position (if known):** N · **Created:** YYYY-MM-DD

## 1. Diagnosis (1 paragraph)
[What's the gap between this page and the top 10? In one paragraph: the 1–3 things that most likely explain the ranking gap.]

## 2. Title rewrite

**Current:** "[exact current title]" (N chars)
**New:** "[recommended title]" (N chars)
**Why:** [reason - keyword position, competitive length, intent match]

## 3. Meta description rewrite

**Current:** "[exact current meta or 'missing']"
**New:** "[recommended meta, 140–160 chars]"

## 4. URL slug
[Keep current OR change to /new-slug - only recommend changing if the current slug is materially harming and the user can implement a 301 redirect. Default: keep.]

## 5. Heading changes

| Action | Current | Proposed | Why |
|---|---|---|---|
| Rewrite H1 | "[current H1]" | "[new H1]" | Mirrors the new title, keyword in first 50% |
| Add H2 | - | "[Section about X]" | Covered by 7/8 top results, currently missing |
| Reorder | "FAQ" appears as H4 | Promote to H2 near the bottom | FAQs are Top SERP feature for this query |

## 6. Content additions

For each missing or thin section, give the user a "what to write" instruction (200–400 word direction, not the full draft):

### Add: [Section name]
**Why:** [SERP gap or entity gap]
**Cover:**
- [Bullet 1 - specific point with supporting fact or stat]
- [Bullet 2]
- [Bullet 3]
**Length:** ~N words.

(Repeat per section to add)

## 7. Content edits to existing sections

| Existing section | Issue | Edit |
|---|---|---|
| "Why X matters" (H2) | Thin (80 words); no examples | Expand to 300 words; add 2 customer examples and a stat from [source]. |
| "How it works" (H2) | Generic; no entities | Mention [entity 1], [entity 2]; add a 3-step process diagram. |

## 8. Entities and concepts to add (must-mention)

Drawn from the SERP common-entity list, with our current page's coverage:

| Entity | In top SERP results | On our page now? | Where to add |
|---|---|---|---|
| [Entity 1] | 8/8 | ❌ | Section "How it works" |
| [Entity 2] | 6/8 | ✅ | (already covered) |
| [Entity 3] | 5/8 | ❌ | New section "Common pitfalls" |

## 9. Internal links to add (3–6)
- → `/internal/path` using anchor "[descriptive anchor]" - current page should reference this because [reason]
- → ...

## 10. Internal links to remove or fix
- The link to `/old-product-page` is dead (returns 404) - remove or redirect
- The anchor "click here" linking to `/about` should become "see the [product] story"

## 11. Word count adjustment

- **Current:** N words
- **SERP top-8 average:** N words
- **Target:** N words ([+/−] X words)

## 12. Schema additions

- Currently: [schema types found, or "none"]
- Add: [Article + FAQPage / Product / etc.] - delegate to `schema-markup-generator` skill

## 13. Other changes

- Image alt text: 4 images missing alt - add descriptions
- LCP image: convert hero from PNG to WebP, add `fetchpriority="high"`
- (Other non-content changes that surfaced)

## 14. Order of operations (priority)

1. [The single highest-impact change - usually the title + H1]
2. [Second]
3. [Third]
...

## 15. Expected impact & how to measure

- Re-request indexing in Google Search Console after publish
- Watch position for the target keyword in GSC; expect movement in 2–6 weeks
- Track CTR - title rewrites usually show CTR change first
- Recheck this page in 30 days; if no movement, revisit intent classification (the keyword may not match the page type)

## Appendix - comparison data

[Reference: gaps.json, outlines.json - what the comparator measured]
```

## Output guarantees

- Every recommended change is grounded in a concrete signal from the comparison (the keyword is missing from the H1; entity X appears in 8/8 SERP pages but not on ours; etc.). No "improve readability" without specifics.
- The new title and meta description are written out in full, not described.
- If a recommendation cannot be made confidently (e.g., we lack brand context), say so rather than inventing copy.
- The order of operations is opinionated - the top item is the *one change* most likely to move the needle.

## References

- `references/optimization-rubric.md` - how to score each gap (P0/P1/P2)
- `references/title-meta-patterns.md` - proven title/meta patterns by intent
- `examples/sample-plan.md` - a complete sample optimization plan
