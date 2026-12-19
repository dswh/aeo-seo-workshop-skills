# Anchor Text Rules

Anchor text tells search engines what the linked page is about, and tells humans whether to click. Get it right and pages rank for the query in the anchor; get it wrong and you over-optimize, look spammy, or waste the link.

## The five anchor types

| Type | Example | Use when |
|---|---|---|
| **Exact match** | "sales forecast accuracy" → `/blog/forecast-accuracy` | Sparingly - natural one-off mentions only |
| **Partial match** | "improving forecast accuracy" → same target | The default; fits naturally in sentences |
| **Branded** | "Acme's forecasting tool" → `/product/forecast` | Linking to product pages from content |
| **Topic / generic-descriptive** | "the weighted forecast formula" → `/blog/weighted-forecast` | Body links inside long-form content |
| **Naked URL or page title** | "[Acme blog](https://acme.com/blog)" | Citation-style links; comparison tables |

## The 30/20/20/20/10 mix (rough guideline)

For inbound links to a single target page:

- ~30% partial match
- ~20% exact match
- ~20% branded
- ~20% topic / generic descriptive
- ~10% other (citation, naked URL, page title)

If 80% of inbound anchors to one page are exact match, you're over-optimizing - diversify.

## Don't

- **Don't use "click here", "read more", "learn more", "this article"** as the anchor for a contextual body link. They tell search engines (and screen-reader users) nothing.
- **Don't stuff anchors with full keyword phrases that don't read fluently.** "best sales forecast accuracy 2026 software comparison" is not how anyone writes.
- **Don't use the same anchor for every link to the same target.** Vary it - search engines learn the page from the diversity of anchors.
- **Don't link an anchor that doesn't reflect the linked page.** "Read our pricing" linking to a blog post breaks user trust and hurts ranking.
- **Don't bold/italicize anchors as a CTR trick.** It looks like manipulation.

## Do

- **Do let the anchor read like part of the sentence.** A reader should be able to understand the meaning without realizing it's a link.
- **Do match anchor topic to target page topic.** If the link goes to a definition page, the anchor should be the term being defined.
- **Do prefer descriptive over keyword-stuffed.** "How weighted forecasting works" is better than "weighted forecast" - both are fine, the first reads better.
- **Do vary anchor length.** A page with 50 inbound links shouldn't have 50 two-word anchors. Mix in 3-, 5-, 7-word anchors.
- **Do use the page title or H1 of the target as a default starting point**, then rewrite for the surrounding sentence.

## Examples (good → bad)

| Linking to | Good | Bad (why) |
|---|---|---|
| `/blog/forecast-accuracy` | "guide to forecast accuracy" | "click here" (generic) |
| `/blog/forecast-accuracy` | "five ways to improve forecast accuracy" | "sales forecast accuracy 2026 best guide" (stuffed) |
| `/product/forecast` | "Acme Forecast" or "our forecasting module" | "this product" (vague) |
| `/pricing` | "see Acme's pricing" | "pricing" (too short, low context) |
| `/customers/notion` | "Notion's RevOps team cut variance to 4%" | "customer story" (generic) |

## Special cases

### Linking to a tool / interactive page
"Try the [forecast accuracy calculator]" - descriptive plus action verb.

### Linking from inside a list / product comparison
Use the brand or product name as the anchor; the surrounding context tells the reader what they'll find.

### Linking from a footer or sidebar
Generic anchors (e.g., "Pricing", "Blog", "About") are fine here - Google treats nav anchors differently from contextual body anchors. The body is where descriptive anchors matter.

### Multi-link sentences
If a sentence has two links, make sure each anchor refers to *that target*, not both. Example: "Read our [pricing page] or [start a free trial]" - two distinct targets, two distinct anchors.

## Auditing anchor distribution

For each target page in your link graph, compute:

- Total inbound count
- Top anchor by frequency
- Concentration: `top_anchor_count / total_inbound_count`

If concentration > 50% on a competitive target page, diversify. Easiest path: rewrite the anchor at the lowest-traffic source first (least risk).
