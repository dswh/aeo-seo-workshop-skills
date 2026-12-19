---
name: content-planner
description: "single ingestion point for the entire workshop. Pulls keyword/topic candidates from company docs (ICP, brand voice), AEO-01 brand-visibility scorecard, AEO-02 content recommendations, SEO-07 GSC striking-distance / decay / cannibalization, and SEO-08 Ahrefs content-gap + volume/KD; clusters them; emits one rich topic brief per cluster with audience, brand-voice cues, intent, outline (PAA wired in), keywords, things-to-cover, schema recommendation, and direction notes. Briefs are read by SEO-02 (content-creator) for actual article generation. Triggers on \"what should we write next\", \"build a content plan from these gaps\", \"turn these signals into briefs\"."
---

# SEO Content Planner

## Role in the workshop

> SEO-05 is the **single planning skill** that turns first-party + third-party signals into shippable content briefs. SEO-02 is then the **content creator** that writes the actual article from one of those briefs.## Pipeline

```
ingest_signals.py → candidates.json (deduped union of all upstream sources + ICP/brand context)
probe_serps.py → probed.json (per-keyword: SERP top-N, PAA, common H2s, word counts, freshness)
cluster.py → clusters.json (token-overlap clustering)
plan_topic.py → topics/<slug>.md (one rich topic brief per cluster)
```

## Inputs (mix and match - at least one signal source required)

| Flag | Source | Notes |
|---|---|---|
| `--icp-md` | `company docs/01-ICP.md` | Used by `plan_topic.py` to write the **Audience** section of each brief |
| `--brand-md` | `company docs/02-Brand.md` | Used to extract **brand voice cues** (parses Voice / Tone / Avoid sections + their bullets) |
| `--aeo-01-scorecard` | `AEO/01 output/aeo_scorecard.csv` | Surfaces queries where the brand is invisible or weak in AI engines (Critical/High priority OR `brand_mentioned=false`) |
| `--aeo-02-csv` | `AEO/02 output/aeo_content_recommendations.csv` | All AEO-recommended queries with priority/action_type/PAA |
| `--gsc-striking-csv` | `SEO/07 output/striking_distance.csv` | Queries already ranking 5–15 - highest-ROI rewrite targets |
| `--gsc-decay-csv` | `SEO/07 output/decay.csv` | Pages losing traffic - refresh briefs (top_query becomes the kw) |
| `--gsc-cannibal-csv` | `SEO/07 output/cannibalization_rank_swap.csv` | Two URLs competing - consolidate / differentiate briefs |
| `--ahrefs-content-gap-json` | `SEO/08 output/content_gap.json` | Keywords ≥1 competitor ranks top-10 for, we don't |
| `--ahrefs-volume-json` | `SEO/08 output/volume_kd.json` | Pure enrichment - adds volume/KD to candidates already collected |
| `--manual-txt` | one keyword per line | Manual additions |

## What each topic brief contains

- **Why this topic** - synthesized from the upstream signals (striking distance, decay, AEO gap, content gap …)
- **Audience** - pulled from the ICP doc
- **Brand voice cues** - pulled from the brand doc's Voice/Tone sections
- **Working titles + meta + URL slug**
- **Recommended outline** - H2 themes from SERP top-10 + PAA-as-FAQ (when probe was run with `--enrich-pages`)
- **Things to cover** - from common H2 themes + PAA
- **Keywords** - primary head term + secondary cluster members
- **Internal-link slots**
- **Top competing domains**
- **Freshness opportunity** - flagged when ≥1 of the SERP top-10 is >1 year old
- **Schema recommendation** - aligned with intent
- **Direction notes** - TL;DR-as-AI-overview-hook, intent-specific guidance
- **Things to avoid** - anchored on brand voice cues
- **Hand-off** - explicit pointers to SEO-02 (writer), AEO-02 shipped.csv, SEO-04 (schema), SEO-06 (links)

## End-to-end

```bash
# 1. Ingest from every available source. Brand context is also captured here.
python scripts/ingest_signals.py \
 --icp-md "../../company docs/01-ICP.md" \
 --brand-md "../../company docs/02-Brand.md" \
 --aeo-01-scorecard "../../skills/aeo-brand-visibility-analysis/output/aeo_scorecard.csv" \
 --aeo-02-csv "../../skills/aeo-content-recommendations/output/aeo_content_recommendations.csv" \
 --gsc-striking-csv ../search-performance-analyzer/output/striking_distance.csv \
 --gsc-decay-csv ../search-performance-analyzer/output/decay.csv \
 --ahrefs-content-gap-json ../competitor-authority/output/content_gap.json \
 --ahrefs-volume-json ../competitor-authority/output/volume_kd.json \
 --out output/candidates.json

# 2. SERP probe - Apify is recommended (returns PAA). Add --enrich-pages for H2/word-count/freshness.
python scripts/probe_serps.py output/candidates.json --enrich-pages --top 5 --max 60 --out output/probed.json

# 3. Cluster
python scripts/cluster.py output/probed.json --threshold 0.55 --out output/clusters.json

# 4. Plan - produces one brief per cluster
python scripts/plan_topic.py \
 --clusters output/clusters.json \
 --probed output/probed.json \
 --candidates output/candidates.json \
 --out-dir output/topics/
```

## What this skill does NOT do

- It does NOT write articles. That's SEO-02's job. This skill produces the brief that SEO-02 reads.
- It does NOT crawl the brand site. AEO-02 already does that and feeds queries here.
- It does NOT call any LLM. Briefs are template-rendered from the gathered signals - fast, deterministic, cheap. The LLM cost is in SEO-02 (writing).
