# Data sources for the search-performance-analyzer

## Google Search Console

### Manual export (works for all four reports)
1. Open Search Console for the property.
2. Performance → Search Results.
3. Click `Export` → `CSV`. Switch the dimension to `Pages` then `Queries` then `Devices` and export each.
4. For decay analysis you need 16-month history - that's the limit of the GSC web UI; the API can do longer.

### API (recommended for weekly automation)
Search Console API provides up to 16 months of history with daily granularity, including `query`, `page`, `device`, `country`, and `searchAppearance` dimensions. You'll need an OAuth credential or service-account JSON. 50 K rows/day default quota.

## Google Analytics 4

### Manual export
GA4 → Explore → Free-form → add dimensions: `Landing page` (or `Page path and screen class`); add metrics: `Sessions`, `Conversions`, `Total revenue`. Export as CSV.

### BigQuery export (recommended for serious work)
GA4 → Admin → BigQuery Links - exports daily to BigQuery for free under quota. Lets you write SQL like the practitioner-favorite queries in `references/seo-tactics.md`. Decay, cannibalization, and revenue-attribution work get dramatically more accurate at the BigQuery level (event-level data, not aggregated).

## What about a unified MCP server?

Practitioners increasingly run a BigQuery-backed MCP server that exposes 30+ pre-canned SEO tools (striking distance, CTR gaps, decay, cannibalization, device split) over the joined GSC+GA4 dataset. That's a longer-term move; the CSV-driven pipeline here is the lightweight equivalent that does not require any infrastructure beyond `python` and a couple of exported files.
