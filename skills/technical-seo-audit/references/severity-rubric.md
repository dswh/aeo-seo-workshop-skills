# Severity Rubric

Use this rubric to assign P0 / P1 / P2 to each finding. Be honest - over-classifying everything as P0 makes the report useless.

## P0 - Blocking issues (fix now)

The page or site cannot be indexed, rendered, or trusted by search/AI engines.

Examples:
- HTTP 4xx or 5xx response
- `noindex` in `<meta robots>` or `X-Robots-Tag` on a page that should be indexed
- Blocked by `robots.txt`
- Canonical points to a 404, a different domain, or creates a loop
- Mixed content (HTTPS page loading HTTP assets) blocking render
- Redirect chain >3 hops or redirect loop
- JSON-LD schema parse error breaking rich results

**Rule of thumb:** if Google or an AI engine literally cannot ingest this page, it's P0.

## P1 - Ranking & AI-extraction issues (fix this sprint)

The page can be indexed but is leaving significant ranking, CTR, or AI-extraction value on the table.

Examples:
- Missing or duplicate `<title>`
- Missing or empty `<h1>`, or multiple `<h1>` tags
- No meta description, or one over 160 chars (truncates in SERP)
- LCP > 4s on mobile (Core Web Vitals "poor")
- INP > 500ms
- Page has no schema on a schema-eligible page type (Article without `Article`, Product without `Product`, FAQ without `FAQPage`)
- Hreflang missing or non-reciprocal on a multilingual site
- No internal links to the page (orphan)
- Open Graph missing `og:title` or `og:image` (kills social CTR)

**Rule of thumb:** if a smart SEO would make you fix this before launch, it's P1.

## P2 - Quality & best practice (backlog)

Worth fixing but won't move the needle on its own. Group these.

Examples:
- A handful of images missing alt text (≤ 10% of images on page)
- Anchor text says "click here" or "read more"
- Images served as JPG instead of WebP
- Title slightly outside 30–65 chars but readable
- Minor heading hierarchy quirks (h3 used as h2)
- Missing Twitter card (OG present)
- Page weight 1.5–2.5 MB

**Rule of thumb:** if removing this finding would make the report scannable without losing material info, it might belong as a P2 (or grouped into a single line item).

## When in doubt

- One missing alt → P2. Twenty missing alt across the page → P1.
- One slow page → P2. Site-wide LCP > 4s → P1 or P0 depending on traffic.
- One issue is a P2; the same issue across 80% of the site is a P1.

Always ask: **"If this is the only thing they fix in the next 7 days, will it materially help?"** If yes → P0 or P1. If no → P2.
