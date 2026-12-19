# Shared utilities

Helpers reused across multiple skills. Always invoke fresh - never rely on cached or older snapshots.

## adapters

- `gsc_ga4.py` - GSC + GA4 CSV reading helpers. Re-exports from `search-performance-analyzer/scripts/_common.py`. Used by skills 03 (on-page optimizer's GSC join) and 06 (internal-linking GA4 weighting).
_(SEO-08's Apify client lives at `competitor-authority/scripts/apify_client.py`; SEO-08 scripts import it directly.)_

Skills should `from _shared import gsc_ga4` (or `ahrefs`) so the adapter import path is one place to update if the implementation moves.

## `apify_serp.py`

Unified Apify Google-Search wrapper used by skills that probe SERPs. Returns a normalized `{organic, people_also_ask, ai_overview, ...}` shape across providers.

## `fetch_brand_context.py`

Pulls a fresh brand-context snapshot from a homepage. Used by skills that need to know **who the company is, how they sound, and what they sell** before producing copy, schema, or strategy.

**What it does:**

1. Fetches the homepage
2. Discovers nav-linked pages by scoring anchor text against common patterns (about, product, pricing, customers, contact, team, leadership) - no hardcoded URL paths
3. Crawls a small, diversified sample (≤ 8 pages by default; ≤ 2 per category)
4. Extracts: brand name, tagline, value prop, social profiles, logo URL, voice samples (first 1,500 chars of body text per page)

**Usage:**

```bash
python _shared/fetch_brand_context.py https://example.com --out brand.json
```

**Output** (excerpt):

```json
{
 "brand_facts": {
 "brand_name": "Acme",
 "tagline": "The source of truth for revenue.",
 "description": "Acme is the revenue operations platform...",
 "logo_url": "https://example.com/og-logo.png",
 "voice_samples": ["...", "..."]
 },
 "social_profiles": ["https://linkedin.com/company/acme", ...],
 "supporting_pages": [...],
 "categories_covered": ["about", "product", "pricing"]
}
```

## When to use

Skills that produce **brand-aligned output** (copy, schema, anchor text, content briefs) should call this at the start of every run. It guarantees:

- Brand-facts are current - no stale memory from a previous session
- Voice samples match the live site, not a year-old assumption
- Organization-level schema (logo, sameAs, name) is grounded in reality

Skills that operate purely on a single URL (technical audits, page optimization) can skip it unless the user wants brand-aware severity weighting.

## When NOT to use

- The skill is auditing a single page that has nothing to do with brand voice (a robots.txt audit, for example)
- The user has already provided a fresh brand snapshot in this session
