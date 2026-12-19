# Technical SEO Audit - example.com/pricing

**Audited:** 2026-04-26 · **Pages checked:** 1 · **Severity counts:** P0: 1 · P1: 4 · P2: 3

## Executive summary

The pricing page is being accidentally deindexed by a `noindex` meta tag - fixing that single line will allow the page to compete in SERPs again. Beyond that, the page is missing a meta description and a self-referencing canonical, has 3 H1 tags, and is loading the LCP image lazily on mobile (LCP 4.8s). Resolving the P0 + the four P1s should restore organic traffic to the page within 2–3 weeks of re-indexing.

## P0 - Blocking issues (fix now)

| # | Issue | URL(s) | Evidence | Fix |
|---|---|---|---|---|
| 1 | Page is `noindex` | /pricing | `<meta name="robots" content="noindex, nofollow" />` in `<head>` | Remove the meta tag (or set to `index, follow`). Verify the source - likely a leftover from staging. |

## P1 - Ranking & AI-extraction issues (fix this sprint)

| # | Issue | URL(s) | Evidence | Fix |
|---|---|---|---|---|
| 1 | Missing meta description | /pricing | No `<meta name="description">` in `<head>` | Add a 140-character description leading with "Pricing for [Brand] - plans starting at $X. See what's included, compare tiers, and start a free trial." |
| 2 | Three H1 tags | /pricing | H1 texts: "Pricing", "Starter", "Enterprise" | Keep one H1 ("Pricing"). Demote "Starter" and "Enterprise" to H2. |
| 3 | LCP is 4.8s on mobile (Core Web Vitals "poor") | /pricing | PageSpeed mobile: LCP 4823ms, FCP 2100ms | The hero illustration is 980KB. Convert to WebP (~140KB), set `loading="eager"` and `fetchpriority="high"`, and add explicit `width`/`height`. |
| 4 | No JSON-LD schema | /pricing | No `<script type="application/ld+json">` blocks found | Add `Product` schema with `Offer` for each pricing tier so rich results can include price snippets. See `references/fix-snippets.md` §15. |

## P2 - Quality & best practice (backlog)

| # | Issue | URL(s) | Evidence | Fix |
|---|---|---|---|---|
| 1 | 4 images missing alt text | /pricing | `/img/check-icon.svg`, `/img/star.png`, ... | Add descriptive alt attributes; decorative icons can use `alt=""` (empty but present). |
| 2 | Title 71 chars - slight truncation risk | /pricing | "Pricing | Acme - The revenue operations platform for growth-stage SaaS" (71 chars) | Trim to ≤ 65: "Pricing | Acme - RevOps platform for growth-stage SaaS" (54 chars). |
| 3 | No Twitter card tags | /pricing | OG present, `twitter:*` absent | Add `twitter:card`, `twitter:title`, `twitter:description`, `twitter:image`. |

## What looks good

- HTTPS with valid cert, single redirect from `http://` → `https://`
- `robots.txt` is clean and does not block `/pricing`
- Open Graph tags are complete (`og:title`, `og:description`, `og:image`, `og:url`)
- Internal link count is healthy (18 internal links, all 200 status)
- Page has clear pricing tiers and CTAs above the fold

## Next steps

1. **Today** - Remove the `noindex` meta tag and re-request indexing in Google Search Console. (Owner: web engineer)
2. **This week** - Add the meta description, fix H1 hierarchy, and convert the hero image. Re-test LCP. (Owner: design + web)
3. **This sprint** - Add `Product`/`Offer` schema. Validate with Google's Rich Results Test before deploy. Delegate detail to `schema-markup-generator`. (Owner: web)
4. **Backlog** - Address P2 items in a single PR.

## Appendix - raw findings

- `report.json` - full deterministic output from `audit.py`
- Checks performed: HTTP, robots.txt, meta tags, headings, images, links, JSON-LD, OG, Twitter, viewport, lang, hreflang, content size, Core Web Vitals (mobile + desktop) via PageSpeed Insights API
