---
name: competitor-research
description: "Compare competitor keywords, top pages, AI citations and backlinks. Use for keyword and link gaps. Check provider costs before running."
---

# Competitor Research

Thin wrapper around the [`pro100chok/ahrefs-seo-tools`](https://apify.com/pro100chok/ahrefs-seo-tools) Apify actor. The actor exposes 13 `searchType` values, of which 7 reliably return populated data on the public build:

| searchType | Returns | Used by |
|---|---|---|
| `keyword_metrics` | `{searchVolume, difficulty, estimatedCpcUsd, trafficPotential, serpResults[]}` | volume_kd.py |
| `keyword_difficulty` | same as above with `lastUpdate` | volume_kd.py |
| `keyword_ideas` | `{keywords[], questions[]}` | (helper for Content Planner) |
| `ai_visibility` | `{citationsByModel, topCitedDomains, topCitedPages, topTopics, totalAiCitations}` | ai_visibility_xref.py |
| `serp_overview` | `{serpResults[]}` | (helper) |
| `website_details` | `{domainRating, searchTraffic, topKeywords[], topCountries[], competitors[], backlinkSummary}` | content_gap.py, top_pages.py, backlink_gap.py |
| `top_websites` | list of `{rank, website, category, searchTraffic}` per country | (research helper) |

Six other endpoints (`backlinks_overview`, `backlinks_list`, `broken_links`, `traffic_overview`, `website_authority`, `keyword_rank`) accept the request and return HTTP 201 but with an empty list. Production scripts route around them.

## The five reports

### 1. `volume_kd.json` - keyword volume + KD enrichment
Per-keyword `keyword_metrics` calls. Feeds `../content-planner/scripts/ingest_signals.py --ahrefs-volume-json`.

### 2. `content_gap.json` - competitors rank, we don't
For our domain + each competitor, fetch `website_details` and compare each domain's `topKeywords` lists. Output: keywords we don't rank for that >=1 competitor does, ranked by max volume. Feeds `../content-planner/scripts/ingest_signals.py --ahrefs-content-gap-json`.

### 3. `top_competitor_pages.json` - top competitor keywords by traffic
Per-domain `website_details.topKeywords` (with traffic, position, change). Reference URLs for Article Writer briefs.

### 4. `backlink_gap.json` - per-competitor backlink summary
Summary metrics from `website_details.backlinkSummary` + `linkingWebsites` count per competitor. True Link-Intersect (referring-domain enumeration) requires a paid Ahrefs subscription; the report explicitly notes that limitation.

### 5. `ai_visibility_xref.json` - Ahrefs AI-visibility vs Brand Visibility
Per-keyword `ai_visibility` calls return citation counts across ChatGPT, Gemini, Perplexity, Copilot, Grok, Google AI Overviews + Google AI Mode. Joined with Brand Visibility's mention rate. High `disagreement_score` rows highlight where the two sources disagree on whether the brand was cited.

## Inputs

```bash
# .env at workshop root must have APIFY_TOKEN set
```

| Report | Inputs |
|---|---|
| volume_kd | keyword list (txt or csv with column `keyword`) |
| content_gap | our domain + 1+ competitor domains |
| top_competitor_pages | competitor domain list |
| backlink_gap | our domain + 1+ competitor domains |
| ai_visibility_xref | brand name + Brand Visibility scorecard.csv to join against |

## Step 0 - dry run before production

Run a single keyword + your domain + 2 competitors with a $1 budget cap:

```bash
python scripts/dry_run.py \
    --keyword "ad agency reporting tool" \
    --our-domain "yourbrand.com" \
    --competitor-domains "competitor1.com,competitor2.com" \
    --budget-usd 1.0 \
    --out-dir dry-runs/$(date +%F)/
```

The dry run persists every raw JSON response under `dry-runs/<date>/raw/*.json` and writes `notes.md` documenting which fields actually came back. **Review notes.md before running production scripts.** If `keyword_metrics` returns an empty record for your test keyword, the actor doesn't have data on it and `volume_kd.py` will produce empty rows in production too.

## Cadence

- volume_kd, content_gap, top_competitor_pages, backlink_gap - **monthly**
- ai_visibility_xref - **quarterly**

All reports cache under `output/cache/` so re-runs the same day reuse cached data.

## What this skill is NOT

- Not a full Ahrefs subscription. The actor scrapes / proxies Ahrefs surface data; it is fine for periodic competitive intel but rate-limit-sensitive workloads should buy the real subscription.
- Not a rank tracker. Use the GSC pipeline in Search Performance for own-domain ranks.
- Not the right tool for daily monitoring - design for monthly cadence and budget accordingly.
