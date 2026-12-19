# Technical SEO Audit Checklist

This is the full inventory of what to check. Items marked `[script]` are detected by `audit.py`. Items marked `[judgment]` need model/human review of the JSON output. Items marked `[psi]` come from PageSpeed Insights when an API key is provided.

## Crawlability & indexing

- `[script]` HTTP status 200 (no 4xx/5xx)
- `[script]` Final URL is HTTPS, not HTTP
- `[script]` No redirect chain longer than 1 hop
- `[script]` `<meta robots>` does not contain `noindex` (unless intended)
- `[script]` `X-Robots-Tag` HTTP header does not contain `noindex`
- `[script]` `robots.txt` is reachable (status 200) and does not block this URL
- `[judgment]` URL is in `sitemap.xml` (verify against sitemap if provided)
- `[judgment]` URL pattern is clean (no session IDs, tracking params in canonical)

## On-page SEO

- `[script]` `<title>` exists, between 30–65 chars
- `[script]` Meta description exists, between 70–160 chars
- `[script]` Exactly one `<h1>` per page, non-empty
- `[script]` Heading hierarchy is logical (no h3 before h2; checked by reading counts)
- `[judgment]` Title and H1 reflect the primary intent of the page (not generic "Home")
- `[script]` `<link rel="canonical">` present and self-referencing for canonical URLs
- `[script]` `<html lang="...">` set
- `[script]` `<meta name="viewport">` present (mobile)

## Schema / structured data

- `[script]` At least one JSON-LD block on the page
- `[script]` JSON-LD parses without errors
- `[judgment]` Schema type matches page type (Article/Product/FAQPage/HowTo/LocalBusiness/etc.)
- `[judgment]` Required properties present for the chosen type (delegate to `schema-markup-generator` for fixes)

## Content quality (judgment)

- `[script]` Word count > 300 for content pages (or appropriate for page type)
- `[judgment]` Content answers the search intent of the title/H1 in the first 200 words
- `[judgment]` AEO-friendly elements present where applicable: TL;DR / FAQ / definitions / lists / tables (delegate to `aeo-answer-optimizer`)

## Internal & external links

- `[script]` At least 3 internal links per content page
- `[script]` No broken outbound links (sample check; deeper crawl needs `internal-linking-optimizer`)
- `[judgment]` Anchor text is descriptive (not "click here") - sample 5 from JSON

## Images

- `[script]` Every `<img>` has non-empty `alt` (decorative images can be empty alt - judgment call)
- `[judgment]` Image format is modern (WebP / AVIF) and sized reasonably
- `[judgment]` Hero/LCP image has `loading="eager"` and `fetchpriority="high"`

## Open Graph & social

- `[script]` `og:title`, `og:description`, `og:image`, `og:url` all present
- `[script]` Twitter card tags present (`twitter:card`, `twitter:title`, etc.)

## International (when applicable)

- `[script]` `hreflang` tags present and self-referencing
- `[judgment]` `hreflang` reciprocal (each page references the others)
- `[judgment]` `x-default` provided where appropriate

## Performance & Core Web Vitals

- `[psi]` Performance score ≥ 0.9 (mobile is the harder one)
- `[psi]` LCP < 2.5s (mobile)
- `[psi]` CLS < 0.1
- `[psi]` INP < 200ms
- `[psi]` TBT < 200ms
- `[script]` Total page weight < 1.5 MB (rough check via content_length)

## Accessibility (a11y feeds AI extraction too)

- `[psi]` Accessibility score ≥ 0.9
- `[judgment]` Form fields have labels (script can be extended for this)
- `[judgment]` Color contrast adequate (PSI flags this)

## AI / GEO readiness

- `[script]` Schema present (covered above)
- `[judgment]` Page has clear, extractable answer blocks (TL;DR, FAQ, definition)
- `[judgment]` Author and date are visible and marked up (Article schema)
- `[judgment]` Source citations present where claims need authority
- `[judgment]` `llms.txt` exists at site root if the site is documentation-heavy (check separately)

## Site-level checks (when auditing >1 URL)

- `[judgment]` Recurring issue patterns - flag any issue affecting >50% of sampled pages
- `[judgment]` Title/meta uniqueness across pages
- `[judgment]` Canonical points to a 200 page (not 404 or redirect)
- `[judgment]` No mixed-case duplicates (`/About` vs `/about`)
