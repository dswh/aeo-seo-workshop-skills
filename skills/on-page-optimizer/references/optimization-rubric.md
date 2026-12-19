# Optimization Rubric

Severity rules for each gap surfaced by `compare.py`. Use this to assign P0 / P1 / P2 to every recommendation in the optimization plan.

## P0 - Blocks ranking

These prevent the page from competing at all for the target keyword.

- **Keyword absent from title and H1.** Search engines cannot tell what the page is about.
- **Page is `noindex` / blocked by robots / 4xx-5xx.** (Run `technical-seo-audit` first; do not optimize until indexability is fixed.)
- **Wrong intent.** The page is a blog post but the SERP is product pages (or vice versa). No amount of body editing will rank a blog where Google wants a tool. Recommend pivoting the page format or sunsetting.
- **Severe cannibalization.** Multiple pages on the same domain target the same query and collectively dilute ranking. Fix by consolidating or differentiating before optimizing.

## P1 - Significant ranking gap

These keep the page on page 2 or page 3 of the SERP.

- **Title outside 30–65 chars** - truncation in SERP, lower CTR.
- **Title contains the keyword but in the back half.** Move keyword to the first 50%.
- **Missing or empty meta description.**
- **Multiple H1 tags or no H1.**
- **Word count < 50% of SERP top-8 average.** The page is materially thinner than what's ranking.
- **Missing > 50% of SERP common entities.** Search engines will not recognize topical depth.
- **Missing > 50% of SERP common H2 themes.** Structural gap.
- **No `Article` / `Product` / `FAQPage` schema** on a page where the SERP shows rich results for those types.
- **CTR is < 50% of SERP average for the page's current position.** Title/meta rewrite needed.

## P2 - Quality polish

Worth fixing but won't move the needle alone.

- **One or two missing entities** (most are covered).
- **Word count slightly under SERP average** (≥ 80% but < 100%).
- **Internal link count < 3** (P1 if < 1).
- **Anchor text quality** ("click here", over-optimized exact-match concentration < 40%).
- **Image alt-text gaps** on a few images.
- **Open Graph tags missing or partial.**
- **`dateModified` stale on `Article` schema** (a freshness signal but not blocking).

## Decision flow

When a finding is borderline, ask:

1. **Does this finding alone explain the ranking gap?** → P0
2. **Is this finding one of 2–3 things that, fixed together, would close the gap?** → P1
3. **Would I notice if this were missing in a finished post?** → P2

If you can't say yes to any, drop it from the report. A short, confident plan beats a long one with filler.

## Order of operations

When the plan has multiple P1 items, prioritize in this order:

1. **Title + H1 + meta** - biggest CTR + relevance lift, cheapest to ship
2. **Add missing H2 sections** - structural completeness
3. **Add missing entities** - semantic depth (often happens naturally inside the new H2 sections)
4. **Schema + internal links + alt text** - final polish

This sequencing matches what experienced SEO leads ship in practice, and is intentionally biased toward shipping in hours, not weeks.
