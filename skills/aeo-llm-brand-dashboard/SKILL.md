---
name: aeo-llm-brand-dashboard
description: "Use when the user wants to generate a rich LLM Brand Presence Dashboard with donut charts, line charts, bar charts, heatmaps, and strategy/attribution callout annotations. Triggers on \"build the dashboard\", \"generate the visual dashboard\", \"create the brand dashboard with charts\", \"show brand presence with callouts\", \"refresh the dashboard\". Reads scored_rows.jsonl (optional -- falls back to demo data if missing), brand_profile.json, queries.json, and an optional strategy_events.json. Produces a self-contained HTML matching the reference llm_brand_presence_dashboard.html layout plus donut charts for share of voice, discovery role, and category presence."
allowed-tools: Bash, Read, Write, Edit
---

# AEO LLM Brand Dashboard

Generates a rich, self-contained HTML dashboard from AEO run data. Matches the reference `llm_brand_presence_dashboard.html` design exactly and adds three donut charts. Works with or without Phase 3 data -- uses deterministic demo data when `scored_rows.jsonl` is absent so you can preview the layout before running queries.

## Chart types included

- **Line chart** with competitor overlay, annotation pins for strategy events, and line/grouped-bar toggle
- **Horizontal funnel bars** for category query distribution
- **Inline SVG bars** for engine volume comparison
- **Grouped bar chart** (toggle on line chart)
- **Horizontal keyword/query bars** for per-query presence breakdown
- **Heatmap** (brand x run-date) with color-coded cells and callout pin row for strategy events
- **Donut chart -- Share of Voice**: proportional attribution across all brands
- **Donut chart -- Discovery Role**: recommended/listed/cited/absent breakdown for target brand
- **Donut chart -- Category Presence**: target brand's % presence across all query categories

## When to use

- After Phase 3 runs and you want to visualize brand presence results
- Before Phase 3, to preview the dashboard layout with demo data
- When presenting brand visibility to a client or stakeholder
- After adding historical runs to `runs/` and wanting a refreshed time-series view
- When you want to annotate the dashboard with strategy milestones (LLMs.txt, schema, advertorials, etc.)

## Prerequisites

Required:
- `output/brand_profile.json` (Phase 0/1)
- `output/queries.json` (Phase 2)

Optional (script falls back to demo data if absent):
- `output/scored_rows.jsonl` (Phase 3 + Phase 4 scoring)

Optional (enables callout pins and story annotations):
- `output/strategy_events.json`

Optional (enables time-series heatmap and trend lines):
- `runs/YYYY-MM-DD/scored_rows.jsonl` (one subdirectory per historical run)

## Steps

### 1. Verify required files exist

```bash
ls output/brand_profile.json output/queries.json
```

If either is missing, stop. Brand profile requires Phase 0; queries.json requires Phase 2.

### 2. (Optional) Create strategy_events.json for callout annotations

If the client has run AEO interventions (LLMs.txt, schema markup, advertorials, content pushes), create a strategy events file so those dates appear as annotation pins on the line chart and heatmap:

```json
[
  {"date": "Oct 20", "label": "LLMs.txt impl.", "color": "#6a994e", "row": 0},
  {"date": "Nov 3",  "label": "Schema+FAQ",     "color": "#386641", "row": 1},
  {"date": "Dec 1",  "label": "Content push",   "color": "#bc4749", "row": 2},
  {"date": "Jan 12", "label": "BREAKOUT",        "color": "#2d6a4f", "row": 3}
]
```

Fields:
- `date`: must exactly match a date label in the heatmap header row
- `label`: short text shown in the pin (keep under 20 chars)
- `color`: hex color for the pin background (use the earthy palette from the CSS)
- `row`: 0-3, controls vertical stagger of pins above the chart

### 3. Snapshot current run for time-series (optional)

```bash
TODAY=$(date +%F)
mkdir -p runs/$TODAY
cp output/scored_rows.jsonl runs/$TODAY/scored_rows.jsonl
```

### 4. Run the renderer

From the AEO-01 skill root (`skills/aeo-brand-visibility-analysis/`):

```bash
python3 scripts/render_dashboard.py \
    --scored output/scored_rows.jsonl \
    --brand-profile output/brand_profile.json \
    --queries output/queries.json \
    --runs-dir runs/ \
    --strategy-events output/strategy_events.json \
    --out output/brand_presence_dashboard.html
```

When `scored_rows.jsonl` is absent the script prints:
```
WARNING: scored_rows.jsonl not found -- using demo data for preview
```
and generates 40 deterministic demo rows using `random.seed(42)`.

### 5. Verify the output

```bash
ls -lh output/brand_presence_dashboard.html
```

A valid output is typically 50-120 KB. Zero bytes or a missing file means the script errored -- re-read stderr.

### 6. Open in browser and present findings

Open the HTML file in Chrome or Firefox. Then compute and present key findings:

```bash
python3 - <<'EOF'
import json
from collections import defaultdict

rows = [json.loads(l) for l in open("output/scored_rows.jsonl") if l.strip()]
bp   = json.load(open("output/brand_profile.json"))
qm   = {q["id"]: q for q in json.load(open("output/queries.json")).get("queries", [])}

brand   = bp["brand_name"]
aliases = {a.lower() for a in bp.get("brand_aliases", [])}

def is_target(b):
    return b.lower() == brand.lower() or b.lower() in aliases

total        = len(rows)
target_rows  = sum(1 for r in rows if any(is_target(b) for b in r.get("brands_mentioned_list", [])))
overall_pct  = target_rows / total * 100 if total else 0

eng  = defaultdict(lambda: [0, 0])
cats = defaultdict(lambda: [0, 0])
bc   = defaultdict(int)

for r in rows:
    e   = r.get("engine", "").replace("llm_", "")
    cat = qm.get(r.get("query_id", ""), {}).get("category_name", "?")
    eng[e][1]  += 1
    cats[cat][1] += 1
    hit = any(is_target(b) for b in r.get("brands_mentioned_list", []))
    if hit:
        eng[e][0]  += 1
        cats[cat][0] += 1
    for b in r.get("brands_mentioned_list", []):
        bc[b.strip()] += 1

best_cat  = max(cats, key=lambda c: cats[c][0] / cats[c][1] if cats[c][1] else 0)
worst_eng = min(eng,  key=lambda e: eng[e][0]  / eng[e][1]  if eng[e][1]  else 0)
top_comp  = max((b for b in bc if not is_target(b)), key=lambda b: bc[b], default="n/a")
top_pct   = bc[top_comp] / total * 100 if top_comp != "n/a" else 0

print(f"1. Overall presence : {overall_pct:.1f}% ({target_rows}/{total} rows)")
print(f"2. Top competitor   : {top_comp} at {top_pct:.1f}% -- gap {top_pct - overall_pct:+.1f}pp")
print(f"3. Best category    : {best_cat} ({cats[best_cat][0]/cats[best_cat][1]*100:.1f}%)")
print(f"4. Weakest engine   : {worst_eng} ({eng[worst_eng][0]/eng[worst_eng][1]*100:.1f}%)")
print(f"5. SOV gap to close : {top_pct - overall_pct:.1f}pp behind {top_comp}")
EOF
```

Present findings in this format:

```
BRAND PRESENCE DASHBOARD: KEY FINDINGS
Brand: [brand_name] | Run date: [today]
=======================================
1. Overall presence: [X]% across all (query, engine) rows
2. Top competitor: [name] at [Y]% -- gap [Z]pp
3. Best-performing category: [name] at [X]%
4. Weakest engine: [name] at [X]%
5. Gap to close: [Z]pp behind [top competitor]
```

## Dashboard layout (all three tabs)

### Tab 1 -- Overview

| Panel | Content |
|---|---|
| Filter bar | Brand name, engine count, query count |
| Top-row left | Query category distribution (funnel bars) |
| Top-row center | Engine breakdown with inline SVG bars |
| Top-row right | Share of Voice donut chart |
| Three-col | % Presence ranking tables: All / Engine 1 / Engine 2 |
| Full-width | Discovery Role donut (recommended / listed / cited / absent) |
| Full-width | % Presence Over Time (line/bar toggle, annotation pins) |
| Full-width | Time-series heatmap with strategy callout pins |
| Footer | Dashboard description and metric definitions |

### Tab 2 -- By Category

| Panel | Content |
|---|---|
| Filter bar | Category selector (first category shown by default) |
| Three-col | Ranking tables filtered to selected category |
| Full-width | Query-level presence bars within category |
| Full-width | Category presence donut (target brand % across categories) |
| Full-width | Category trend chart (line/bar toggle) |
| Full-width | Category heatmap |
| Footer | Filter warning |

### Tab 3 -- By Keyword

| Panel | Content |
|---|---|
| Filter bar | Query selector |
| Three-col | Ranking tables filtered to selected query |
| Full-width | Single-query trend chart |
| Full-width | Query heatmap |
| Footer | Filter warning |

## strategy_events.json -- full reference

Use this file to annotate the line chart and heatmap with AEO intervention milestones. The renderer shows annotation pins above the chart at the corresponding dates, with dashed vertical lines dropping through the data.

**Intervention types and recommended colors:**

| Type | Color | Description |
|---|---|---|
| LLMs.txt implementation | `#6a994e` | Adding llms.txt to site |
| LLMs.txt first attribution | `#386641` | First LLM citations traced back |
| Schema.org markup | `#386641` | FAQ, HowTo, Product schema deployed |
| Content push | `#bc4749` | High-authority editorial distribution |
| Advertorial placement | `#9c6644` | Paid placement in editorial context |
| Breakout event | `#2d6a4f` | Significant presence jump |

**Row stagger (0-3):** pins at the same date get different rows to avoid overlap. Stagger them: row 0 at top, row 3 at bottom.

**Date format:** must match the date label in the heatmap exactly (e.g., "Oct 20", "Jan 12'26"). The renderer does a string-equality match.

## Common errors

**"WARNING: scored_rows.jsonl not found -- using demo data"**
Normal when previewing before Phase 3 runs. Replace with real data after running queries.

**Empty donut charts**
The `discovery_role` or `share_of_voice_percentage` fields are null/missing in scored_rows.jsonl. Check that Phase 4 (analyze_response.py) populated these fields correctly.

**Strategy pins not appearing**
The `date` field in strategy_events.json does not exactly match any date label in the heatmap. Check the date labels generated by the renderer (they come from run dates) and update strategy_events.json to match.

**Single-column heatmap**
Only one run exists. Add runs to the `runs/` directory over time. The heatmap gains a new column each time you snapshot a run.

**Brand not showing in ranking tables**
The brand name or alias does not match strings in `brands_mentioned_list`. Add the exact variant to `brand_aliases` in brand_profile.json and re-render.
