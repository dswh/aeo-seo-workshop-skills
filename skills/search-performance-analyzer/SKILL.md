---
name: search-performance-analyzer
description: "Turn Google Search Console + GA4 exports into the four high-ROI reports SEO practitioners actually act on weekly - striking-distance keywords (positions 5-15 with healthy impressions), CTR-gap pages (rank fine but click-through is below baseline), content decay (steady click decline), and cannibalization (two URLs swapping rank, mobile vs desktop ranking different URLs). Outputs feed downstream into SEO-03 (on-page rewrites), SEO-05 (content briefs), and SEO-06 (internal linking)."
---

# Search performance analyzer

Reads Google Search Console + (optional) Google Analytics 4 exports and emits the four reports that drive ~80% of week-over-week SEO wins.

## The four reports

### 1. Striking distance (`striking_distance.csv`)
Queries where the page ranks position **5–15** with **>=100 impressions** and (when available) below the position's expected CTR. Moving 8 → 3 typically converts ~1.2% CTR → ~7% - a 5× click win without writing a single new page. **Pick 5–10 per cycle**, not 50; quality of the rewrite matters more than count. Hand off to `SEO-03/scripts/compare.py --gsc-csv` per page+query.

### 2. CTR gap (`ctr_gap.csv`)
Pages with healthy impressions whose **actual CTR is < 60% of the position-expected CTR**. The fix is almost always title + meta description rewrite - content is fine, the SERP listing isn't earning the click. Position-1 ≈ 30%, pos-3 ≈ 10%, pos-5 ≈ 5%, pos-8 ≈ 2.5% (rule-of-thumb baselines).

> Both reports 1 and 2 are emitted by the same script (`scripts/striking_distance.py`) - they share the GSC CSV scan and the position/CTR baseline math. There is no separate `ctr_gap.py`.

### 3. Content decay (`decay.csv`)
Landing pages whose clicks dropped **>20%** comparing the last 6 months vs the previous 6 months, ranked by lost revenue when GA4 is provided. AI engines cite content updated within the last 30 days at far higher rates - refresh, don't rewrite. Hand off to `SEO-05/scripts/ingest_keywords.py --gsc-decay-csv` for "refresh" briefs.

### 4. Cannibalization (`cannibalization.csv`)
Queries where **two URLs swap top-3 ranking** in the period (true cannibalization), AND queries where **mobile vs desktop rank different URLs** (device-split cannibalization, invisible to the GSC UI). Hand off to a content / IA decision: consolidate, redirect, or differentiate intent.

## Inputs

| Source | Required? | How to export |
|---|---|---|
| GSC Performance - by query, page, device, date | required | Search Console → Performance → Export → CSV (or use the API; up to 16-month window) |
| GA4 Pages-and-screens with sessions / conversions / revenue | optional but recommended | GA4 Explore → free-form report with "Landing page", "Sessions", "Conversions", "Revenue" → Export |

The skill does not require an API key - CSV exports are sufficient for the entire pipeline. API hooks are referenced in `references/data-sources.md` for users who want to automate.

## Pipeline

```bash
# 1. Striking distance + CTR gap (single GSC export)
python scripts/strikinge_distance.py \
 --gsc-csv exports/gsc_query_page_2026-04.csv \
 --out-dir output/

# 2. Content decay - needs two periods (last-6mo vs prior-6mo) on the same GSC CSV
python scripts/decay.py \
 --gsc-csv exports/gsc_page_16mo.csv \
 --ga4-csv exports/ga4_pages_16mo.csv \
 --out-dir output/

# 3. Cannibalization - needs query + page + device columns
python scripts/cannibalization.py \
 --gsc-csv exports/gsc_query_page_device_2026-04.csv \
 --out-dir output/
```

## Output (one row at a glance)

```
output/
├── striking_distance.csv # query, page, position, impressions, clicks, ctr, expected_ctr, gap, priority
├── ctr_gap.csv # query, page, position, ctr, expected_ctr, ratio, suggestion
├── decay.csv # page, top_query, clicks_h1, clicks_h2, drop_pct, lost_revenue
├── cannibalization.csv # query, url_a, url_b, type=swap|device_split, evidence
└── summary.md # human-readable executive summary
```

## Cadence

Weekly is the natural rhythm - most of these signals (especially striking distance + CTR gap) shift week-over-week. Decay needs at least 6 months of GSC history; run monthly.

## What this skill does NOT cover

- Continuous rank tracking - needs a persistent worker, not a script run. Use Ahrefs Rank Tracker, AccuRanker, or Wincher.
- Clicks → revenue attribution beyond GA4 last-click - multi-touch attribution is a separate skill area.
- Local-pack / map-pack performance - separate domain (Google Business Profile API, not GSC).
