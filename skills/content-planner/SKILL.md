---
name: content-planner
description: "Group related questions and search opportunities into topics. Use to prioritize what to write and prepare briefs for Article Writer."
---

# Content Planner

## Role in the workshop

Content Planner turns search data and buyer questions into briefs. Article Writer turns a brief into a draft.

## Pipeline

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
| `--visibility-scorecard` | `../brand-visibility/output/aeo_scorecard.csv` | Surfaces queries where the brand is invisible or weak in AI engines (Critical/High priority OR `brand_mentioned=false`) |
| `--content-gaps-csv` | `../content-gaps/output/aeo_content_recommendations.csv` | All AEO-recommended queries with priority/action_type/PAA |
| `--gsc-striking-csv` | `../search-performance/output/striking_distance.csv` | Queries already ranking 5–15 - highest-ROI rewrite targets |
| `--gsc-decay-csv` | `../search-performance/output/decay.csv` | Pages losing traffic - refresh briefs (top_query becomes the kw) |
| `--gsc-cannibal-csv` | `../search-performance/output/cannibalization_rank_swap.csv` | Two URLs competing - consolidate / differentiate briefs |
| `--ahrefs-content-gap-json` | `../competitor-research/output/content_gap.json` | Keywords ≥1 competitor ranks top-10 for, we don't |
| `--ahrefs-volume-json` | `../competitor-research/output/volume_kd.json` | Pure enrichment - adds volume/KD to candidates already collected |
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
- **Hand-off** - explicit pointers to Article Writer (writer), Content Gaps shipped.csv, Schema Builder (schema), Internal Links (links)

## End-to-end

```bash
# 1. Ingest from every available source. Brand context is also captured here.
python scripts/ingest_signals.py \
 --icp-md "../../company docs/01-ICP.md" \
 --brand-md "../../company docs/02-Brand.md" \
 --visibility-scorecard "../../skills/brand-visibility/output/aeo_scorecard.csv" \
 --content-gaps-csv "../../skills/content-gaps/output/aeo_content_recommendations.csv" \
 --gsc-striking-csv ../search-performance/output/striking_distance.csv \
 --gsc-decay-csv ../search-performance/output/decay.csv \
 --ahrefs-content-gap-json ../competitor-research/output/content_gap.json \
 --ahrefs-volume-json ../competitor-research/output/volume_kd.json \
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

- It does NOT write articles. That's Article Writer's job. This skill produces the brief that Article Writer reads.
- It does NOT crawl the brand site. Content Gaps already does that and feeds queries here.
- It does NOT call any LLM. Briefs are template-rendered from the gathered signals - fast, deterministic, cheap. The LLM cost is in Article Writer (writing).
