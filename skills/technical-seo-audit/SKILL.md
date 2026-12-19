---
name: technical-seo-audit
description: "Use when the user wants a technical SEO audit of a webpage or website. Triggers on requests like \"audit my site\", \"check SEO of this URL\", \"find SEO issues on page\", \"run an SEO check\", \"is my page indexable / crawlable / fast\". Crawls pages, checks meta tags, headings, alt text, canonical, robots, schema, internal links, and (optionally) PageSpeed Insights, then produces a prioritized issue report."
---

# Technical SEO Audit

Audits a single page or a small site for technical SEO issues that block crawling, indexing, ranking, or AI-engine extraction. The skill combines deterministic Python checks (`scripts/audit.py`) with semantic judgment (you, the model) to produce a prioritized report a developer or marketer can act on the same day.

## When to use

- The user gives a URL and asks for an audit, SEO check, or "what's wrong with this page"
- Pre-launch QA: "we're shipping a new landing page on Friday, give it a once-over"
- Recurring monthly health check on a small site (≤ 50 pages)
- Diagnosing a sudden traffic drop where a technical issue is suspected
- **Site-wide health check** - 404s, redirect chains, duplicate canonicals, cannibalization (use `scripts/site_health.py`; see "Site-wide mode" below)

If the user wants **content-level** suggestions for *new* content, use `content-planner` (then `content-creator` to write it). For *existing* pages that need better headings or entity coverage, use `on-page-optimizer`. If the user wants **schema specifically**, use `schema-markup-generator`.

## Inputs

Required:
- **URL** - single URL, or a small list of URLs (one per line)

Optional:
- **PageSpeed Insights API key** - free at <https://developers.google.com/speed/docs/insights/v5/get-started>. If absent, the skill skips the performance section.
- **Sitemap URL** - for site-wide checks; the skill will sample up to 25 URLs by default.
- **Brand / audience context** - if any brand-profile, ICP, or product documentation is available in the workspace, read it to tailor severity (e.g., a B2B SaaS landing page weights schema differently than a B2C product page). Otherwise, the skill can run `_shared/fetch_brand_context.py` against the site's homepage to derive a fresh snapshot.

**Always crawl fresh.** Never reason from cached or remembered page state - every run must re-fetch the URL(s) the user asks about.

## Steps

1. **Run the audit script** for each URL:

 ```bash
 python scripts/audit.py <url> [--psi-key YOUR_KEY] [--out report.json]
 ```

 The script outputs a JSON file with deterministic findings (status code, title length, meta description, H1 count, image alt coverage, canonical, robots meta, schema present/absent, link counts, response time, content size, mobile viewport, HTTPS, etc.).

2. **Read the JSON** and walk through findings. For each, classify severity using `references/severity-rubric.md`:
 - **P0 - blocks indexing or rendering** (noindex, blocked by robots.txt, 4xx/5xx, broken canonical loop)
 - **P1 - degrades ranking or AI extraction** (missing/duplicate title, missing H1, no schema on schema-eligible page, slow LCP)
 - **P2 - quality and best practice** (alt text gaps, internal link counts, OG tags, image format)

3. **Cross-check** against `references/checklist.md` for items the script does not detect on its own - content-quality flags, navigation issues, accessibility hints, anything that needs a human/model judgment.

4. **If the user provided multiple URLs**, group recurring issues at the site level (e.g., "12 of 14 pages missing meta description") and call out per-page exceptions.

5. **If brand / audience context is available** (workspace docs, prior conversation, or by running `_shared/fetch_brand_context.py` on the homepage), weight the report:
 - B2B SaaS → emphasize indexability, schema, page speed for paid traffic, internal-linking depth.
 - B2C ecommerce → emphasize Product schema, image optimization, mobile UX, structured FAQ.
 - Local business → emphasize LocalBusiness schema, NAP consistency, mobile speed.

6. **Write the report** using the exact template below.

## Output format

ALWAYS use this exact template:

```markdown
# Technical SEO Audit - [URL or domain]

**Audited:** YYYY-MM-DD · **Pages checked:** N · **Severity counts:** P0: X · P1: Y · P2: Z

## Executive summary
[3–5 sentences: overall health, the single most important fix, expected impact if all P0+P1 are resolved.]

## P0 - Blocking issues (fix now)
| # | Issue | URL(s) | Evidence | Fix |
|---|---|---|---|---|
| 1 | ... | ... | "noindex" in <meta robots> | Remove the meta robots noindex tag from /pricing |

## P1 - Ranking & AI-extraction issues (fix this sprint)
[same table format]

## P2 - Quality & best practice (backlog)
[same table format]

## What looks good
- [3–5 bullets: what the site is doing well - keeps morale honest and confirms strengths]

## Next steps
1. [Concrete first action with owner suggestion]
2. ...
3. ...

## Appendix - raw findings
[link to the JSON file, plus a one-line note on what was checked]
```

## Site-wide mode

Per-URL `audit.py` checks one page at a time. For checks that need a **graph view across pages** - broken internal links, redirect chains, duplicate / chained / foreign canonicals, and cannibalization clusters - use `scripts/site_health.py`. It consumes the crawl that SEO 06's `crawl_sitemap.py` already produces, so most of the heavy lifting is shared.

### Workflow

1. **Crawl the site** with the SEO 06 crawler (already canonical-aware after the recent patch - captures `<link rel=canonical>`, `og:url`, `meta robots`, redirect chains, and per-link anchors):
 ```bash
 python ../internal-linking-optimizer/scripts/crawl_sitemap.py \
 https://acme.com/sitemap.xml --limit 200 --out output/crawl.json
 ```

2. **Run the site-wide analysis:**
 ```bash
 python scripts/site_health.py \
 --crawl output/crawl.json \
 --out output/site_health.json \
 --md-out output/site_health.md
 ```

3. **Read the markdown summary** (the model paraphrases this into the final audit report). The JSON also carries a `severity_findings` array - each finding pre-classified P0/P1/P2 with concrete evidence so the model just narrates instead of judging.

### What site_health.py checks (and what each finding means)

| Check | Severity | Fix |
|---|---|---|
| **Broken internal link** - page A links to page B (HTTP ≥ 400) | P0 | Either fix the target (un-publish? 301-redirect to live equivalent?) or delete/update the source link. The script groups by *target* URL so you see "this 404 page has 7 inbound links" not 7 separate findings. |
| **Redirect loop** - chain that revisits a URL | P0 | Webserver misconfiguration; trace the rules in `.htaccess` / nginx / Cloudflare workers / Shopify redirects. |
| **Long redirect chain** (≥ 4 hops) | P0 | Each hop bleeds 5–10% of authority; collapse to a single 301 from the original URL to the final URL. |
| **Short redirect chain** (2–3 hops) | P1 | Same fix as above but lower urgency. |
| **Duplicate canonical** - N pages claim canonical=X | P0 | Pick one as the surviving page. Either unify the others' canonicals to it (preferred) or 301-redirect them. Common Shopify / WooCommerce variant-URL bug. |
| **Canonical chain** - A canon→B, B canon→C | P1 | Set A's canonical directly to C. Google honors short chains but the indirection is wasted hops. |
| **Foreign canonical** - page on yourdomain.com canonicalizes to other-domain.com | P1 | Almost always a mis-configured CMS plugin or copy-paste error. Verify intent - if syndicated, this is correct; otherwise fix immediately. |
| **Cannibalization cluster** - 2+ pages with the same primary IDF signal AND different canonicals | P1 | Either consolidate (301 the duplicate to the keeper) or differentiate intent (one targets comparison queries, the other how-to). |

### Cannibalization signal (how the cluster is detected)

The script reuses the same TF-IDF pattern from SEO 06's `suggest_links.py`:
- For each page, compute the top 4 most distinctive tokens across `title + h1 + URL-slug` weighted by document-level IDF (so common boilerplate like "Buy", "Online", brand name is downweighted).
- Two+ pages that share that 4-token signature AND have distinct canonicals = cannibalization candidate.
- Report includes a Jaccard token-overlap percentage so the user can prioritize the highest-overlap pairs.

### Reading site_health.json

Top-level fields: `broken_internal_links`, `redirect_chains`, `canonicals { duplicates, chained, foreign, missing_canonical }`, `cannibalization`, `severity_findings`. Every finding has `severity`, `check`, `evidence` so the model can paraphrase directly.

## Output guarantees

- Every issue listed has: a clear claim, the URL(s) affected, the literal evidence (a code snippet, header value, or measurement), and a concrete fix.
- Severity follows the rubric - no "P0" without a real blocking impact.
- The report is action-ready: a developer reading it should not need to re-investigate.

## References

- `references/checklist.md` - full 40-item checklist of what to check (script-detectable + judgment items)
- `references/severity-rubric.md` - how to assign P0/P1/P2
- `references/fix-snippets.md` - copy-paste HTML/HTTP fixes for the 20 most common issues
- `examples/sample-report.md` - a complete sample audit report for reference
