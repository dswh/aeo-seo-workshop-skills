---
name: aeo-brand-presence-dashboard
description: "Use when the user wants to generate or refresh the LLM Brand Presence Dashboard HTML from AEO Phase 4 output. Triggers on requests like \"generate the dashboard\", \"render the brand presence dashboard\", \"show me the HTML report\", \"update the dashboard with new data\", \"create the brand visibility dashboard\". Reads scored_rows.jsonl, brand_profile.json, and queries.json produced by Phases 3 and 4 of the AEO brand visibility workflow, then runs render_dashboard.py to produce a self-contained HTML file."
allowed-tools: Bash, Read, Write, Edit
---

# AEO Brand Presence Dashboard

Generates a populated, self-contained HTML dashboard from AEO Phase 4 scored output. The dashboard matches the reference design at `llm_brand_presence_dashboard.html` in structure, CSS, and chart renderer, but is populated with real audit data for the target brand.

## When to use

- The user asks to generate, render, or refresh the brand presence dashboard
- Phase 3 (run_queries.py) and Phase 4 (analyze_response.py) have already run
- The user wants to see a visual summary of brand visibility across LLM engines
- A new audit run has completed and the user wants an updated HTML report
- The user is preparing a client-facing or board-level dashboard from AEO data

If Phase 3 or Phase 4 have not run yet, stop and instruct the user to complete those phases first. Do not fabricate or estimate data.

## Prerequisites

All three files must exist before running the dashboard renderer:

1. `output/scored_rows.jsonl` -- produced by Phase 4 (`analyze_response.py`). One JSON object per line, one row per (query, engine) combination. Each row must have `brands_mentioned_list`, `query_id`, `engine`, `brand_mentioned`, `share_of_voice_percentage`, `positional_authority_score`, `sentiment_direction_score`.

2. `output/brand_profile.json` -- produced by Phase 0/1. Must include `brand_name`, `brand_aliases`, `competitors.direct`, `competitors.indirect`, `category`.

3. `output/queries.json` -- produced by Phase 2 (`generate_queries.py`). Must include a `queries` array with `id`, `category`, `category_name`, `query`, `intent`.

Historical runs in `runs/YYYY-MM-DD/scored_rows.jsonl` are optional. When present, they enable time-series charts and heatmaps. When absent, the dashboard shows single-point data.

## Steps

### 1. Verify prerequisites

```bash
ls output/scored_rows.jsonl output/brand_profile.json output/queries.json
```

If any file is missing, stop and tell the user which phase to run first:

- Missing `scored_rows.jsonl`: run Phase 4 first.
  ```bash
  python scripts/analyze_response.py \
      --responses output/raw_responses.jsonl \
      --brand-profile output/brand_profile.json \
      --out output/scored_rows.jsonl
  ```
- Missing `brand_profile.json`: run Phase 0 (brand intake) first.
- Missing `queries.json`: run Phase 2 (query generation) first.

### 2. Optionally snapshot the current run for time-series

If you want this run to appear in future time-series charts, save it now before rendering:

```bash
TODAY=$(date +%F)
mkdir -p runs/$TODAY
cp output/scored_rows.jsonl runs/$TODAY/scored_rows.jsonl
```

### 3. Run the dashboard renderer

From the skill root (`skills/aeo-brand-visibility-analysis/`):

```bash
python scripts/render_dashboard.py \
    --scored output/scored_rows.jsonl \
    --brand-profile output/brand_profile.json \
    --queries output/queries.json \
    --runs-dir runs/ \
    --out output/brand_presence_dashboard.html
```

All arguments have defaults pointing to the paths above. If running from the scripts directory, use:

```bash
python render_dashboard.py
```

The script resolves paths relative to its own grandparent directory (the skill root).

### 4. Verify the output was written

```bash
ls -lh output/brand_presence_dashboard.html
```

If the file is absent or zero bytes, the script will have already printed an error. Re-read the error, fix the underlying data issue, and rerun.

### 5. Extract findings and present to user

Read the generated dashboard's key metrics directly from the scored data, then present a structured summary. Do not re-read the HTML; compute from the source JSONL.

To extract the five findings, run:

```bash
python3 - <<'EOF'
import json, sys
from collections import defaultdict

rows = [json.loads(l) for l in open("output/scored_rows.jsonl") if l.strip()]
bp = json.load(open("output/brand_profile.json"))
qm = {q["id"]: q for q in json.load(open("output/queries.json")).get("queries", [])}

brand = bp["brand_name"]
aliases = set(a.lower() for a in bp.get("brand_aliases", []))

def is_target(b):
    bl = b.lower()
    return bl == brand.lower() or bl in aliases

total = len(rows)
target_rows = sum(1 for r in rows if any(is_target(b) for b in r.get("brands_mentioned_list", [])))
overall_pct = target_rows / total * 100 if total else 0

# By engine
eng_counts = defaultdict(lambda: [0,0])
for r in rows:
    e = r.get("engine","").replace("llm_","").replace("serp_","")
    eng_counts[e][1] += 1
    if any(is_target(b) for b in r.get("brands_mentioned_list", [])):
        eng_counts[e][0] += 1

# Competitor rank
brand_counts = defaultdict(int)
for r in rows:
    for b in r.get("brands_mentioned_list", []):
        brand_counts[b.strip()] += 1

# By category
cat_counts = defaultdict(lambda: [0,0])
for r in rows:
    cat = qm.get(r.get("query_id",""), {}).get("category_name", "?")
    cat_counts[cat][1] += 1
    if any(is_target(b) for b in r.get("brands_mentioned_list", [])):
        cat_counts[cat][0] += 1

best_cat = max(cat_counts, key=lambda c: cat_counts[c][0]/cat_counts[c][1] if cat_counts[c][1] else 0)
worst_eng = min(eng_counts, key=lambda e: eng_counts[e][0]/eng_counts[e][1] if eng_counts[e][1] else 0)
top_comp = max((b for b in brand_counts if not is_target(b)), key=lambda b: brand_counts[b])
top_comp_pct = brand_counts[top_comp] / total * 100

print(f"Overall presence:  {overall_pct:.1f}% ({target_rows}/{total} rows)")
print(f"Top competitor:    {top_comp} at {top_comp_pct:.1f}% (gap: {top_comp_pct - overall_pct:.1f}pp)")
print(f"Best category:     {best_cat} ({cat_counts[best_cat][0]/cat_counts[best_cat][1]*100:.1f}%)")
print(f"Worst engine:      {worst_eng} ({eng_counts[worst_eng][0]/eng_counts[worst_eng][1]*100:.1f}%)")
print(f"Gap to close:      {top_comp_pct - overall_pct:.1f}pp vs {top_comp}")
EOF
```

Present the five findings to the user in this format:

```
BRAND PRESENCE DASHBOARD: KEY FINDINGS
=======================================
1. Overall presence: [X]% across all (query, engine) rows
2. Rank vs competitors: #[N] overall; [top competitor] leads at [Y]%
3. Best-performing category: [category name] at [X]% presence
4. Weakest engine: [engine name] at [X]% (largest gap from target)
5. Biggest gap to close: [X]pp behind [competitor] -- priority focus
```

## Output contract

- File: `output/brand_presence_dashboard.html`
- Self-contained: no external CSS, JS, or font dependencies
- Valid HTML5, renders correctly in Chrome, Firefox, Safari
- Three tabs: Overview, By Category, By Keyword
- Charts: SVG-based, interactive (hover tooltips, line/bar toggle)
- Heatmap: one column per run date; target brand row always highlighted in honey (#f2cc8f) or terracotta (#bc4749)

## How to interpret key metrics

**Brand presence %**
The share of (query, engine) rows in which the target brand appears anywhere in `brands_mentioned_list`. A row is counted once regardless of how many times the brand appears in that response. Presence of 100% means the brand appeared in every response tested.

**Share of voice %**
Stored per row in `share_of_voice_percentage`. Reflects how much of the response text is attributable to the brand, relative to all brands mentioned. Higher is better; compare to the brand's presence % to see if it is mentioned prominently or briefly.

**Positional authority score (0-100)**
Stored per row in `positional_authority_score`. Measures whether the brand is mentioned first, in a recommendation position, or buried later in the response. Scores above 60 indicate the brand is consistently recommended, not just listed.

**Sentiment direction score (-50 to +50)**
Stored per row in `sentiment_direction_score`. Positive means the brand is cited approvingly; negative means cautionary or critical mentions. Aim for scores above +15 for a health or consumer brand.

**Market position type**
Categorical field in `market_position_type`: `leader`, `challenger`, `niche`, `absent`. `absent` means the brand appeared in zero rows for that (query, engine). Challenger at 30%+ presence is a strong result for a new AEO program.

**Discovery role**
Categorical field in `discovery_role`: `recommended`, `listed`, `cited`, `absent`. `recommended` means the LLM named the brand in a "you should try" or "best choice" framing. This is the highest-value signal.

## When to re-run

Re-run the dashboard renderer whenever:

- A new Phase 3 run completes (new raw_responses.jsonl collected)
- A new Phase 4 scoring run completes (new scored_rows.jsonl)
- You add historical runs to the `runs/` directory for time-series expansion
- The brand profile changes (new aliases, new competitors added)
- You are preparing a client or team report and want the freshest data

You do not need to re-run Phases 0-4 to refresh the dashboard if the underlying JSONL files have not changed. The renderer always reads the latest files at invocation time.

## Common errors

**"Run Phase 4 (analyze_response.py) first to produce scored_rows.jsonl"**
The scored rows file does not exist at the expected path. Check the `--scored` argument or run Phase 4.

**Empty heatmap / single-column heatmap**
No historical runs exist in `runs/`. This is expected for a first audit. Add more runs over time to build the time-series view.

**All brands show 0% for an engine**
The engine produced no rows with `brands_mentioned_list` populated. Check that Phase 4 ran successfully for that engine and that brand extraction was not blocked by a missing API key or parsing error.

**Brand name not matching**
If the target brand appears in responses but shows 0% presence, check `brand_aliases` in `brand_profile.json`. Add any alternate spellings, abbreviations, or domain-name variants to the aliases list, then re-run the renderer.
