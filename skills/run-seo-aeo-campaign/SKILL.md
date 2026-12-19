---
name: run-seo-aeo-campaign
description: "Use when the user wants to run a full SEO + AEO analysis campaign for a company. Triggers on requests like \"run the full analysis for [Company]\", \"start the SEO/AEO campaign for [domain]\", \"analyse [Company] end to end\", \"run all skills for [Company]\". Creates company docs/{Company}/ folder, runs all 11 skills in sequence (SEO-01 through SEO-08, AEO-01 through AEO-03), checkpoints findings into {Company}_analysis.md after every step, then generates two deliverables: {Company}_report.html (rendered findings) and {Company}_aeo_dashboard.html (brand presence dashboard)."
allowed-tools: Bash, Read, Write, Edit, Glob, Grep
---

# SEO + AEO Campaign Runner

End-to-end campaign orchestrator. Takes a company name and domain, runs every skill in the workshop, saves findings per step, and produces two client-ready HTML deliverables.

## When to use

- User says "run the full analysis for [Company]" or equivalent
- User wants a complete SEO + AEO baseline for a new client
- User wants to regenerate deliverables after individual skills have already run

## Inputs

Required:
- **Company name** - used as folder name and in filenames. Normalise to TitleCase with no spaces in filenames (e.g. "Gymshark", "SundayNatural").
- **Domain / URL** - root domain or homepage URL (e.g. `https://www.gymshark.com`).

Optional (pulled from company docs if available):
- `company docs/{Company}/01-ICP.md` - persona and audience context
- `company docs/{Company}/02-Brand.md` - positioning, competitors, product range
- AEO brand profile at `skills/aeo-brand-visibility-analysis/output/{slug}/brand_profile.json`

If brand docs are absent, the skill derives context by crawling the homepage before Step 1.

## Output contract

```
company docs/{Company}/
├── {Company}_analysis.md          - running log; updated after every step
├── {Company}_report.html          - rendered HTML from the markdown findings
└── {Company}_aeo_dashboard.html   - AEO brand presence dashboard (render_dashboard.py)

Per-skill raw output stays in place:
skills/technical-seo-audit/output/{slug}/
skills/content-creator/output/{slug}/
... (etc.)
skills/aeo-brand-visibility-analysis/output/{slug}/
```

`{slug}` = company name lowercased, spaces replaced with hyphens (e.g. `gymshark`, `sunday-natural`).

---

## Execution protocol

### Before starting

1. Confirm company name, domain, and slug with the user if not explicit.
2. Create the company folder:
   ```bash
   mkdir -p "company docs/{Company}"
   ```
3. Initialise `{Company}_analysis.md` with the header block (see template below). This file is your checkpoint log - append to it after every step.
4. Load brand context: check for `company docs/{Company}/01-ICP.md` and `02-Brand.md`. If absent, run:
   ```bash
   python "skills/_shared/fetch_brand_context.py" https://{domain} \
       --out "company docs/{Company}/02-Brand.md"
   ```

### Step execution order

Run each step in sequence. After each step:
- Append the **Step N findings block** to `{Company}_analysis.md` (format below).
- Note the status: DONE, SKIPPED (with reason), or PARTIAL (with what failed).
- Continue to the next step - do not stop for a single step failure unless it blocks all downstream steps.

| Step | Skill | Key script | Notes |
|------|-------|-----------|-------|
| 1 | SEO-01 Technical Audit | `audit.py {url}` | Run on homepage + up to 5 key pages |
| 2 | SEO-05 Content Planner | `ingest_signals.py` → `cluster.py` → `probe_serps.py` → `plan_topic.py` | Requires SERPAPI_KEY |
| 3 | SEO-02 Content Creator | `write_article.py` for top 2 topics from Step 2 | Requires OPENAI_API_KEY |
| 4 | SEO-04 Schema Generator | `generate_schema.py` + `validate_schema.py` for each article | Run on articles from Step 3 |
| 5 | SEO-03 On-Page Optimizer | `fetch_page.py` + `fetch_serp_outlines.py` + `compare.py` | Run on 1-2 priority pages |
| 6 | SEO-06 Internal Linking | `crawl_sitemap.py` → `link_graph.py` → `suggest_links.py` | Needs sitemap URL |
| 7 | SEO-07 Search Performance | `striking_distance.py`, `decay.py`, `cannibalization.py` | Needs GSC export; SKIP if absent |
| 8 | SEO-08 Competitor Authority | `top_pages.py` → `content_gap.py` → `backlink_gap.py` | Requires APIFY_TOKEN |
| 9 | AEO-01 Brand Visibility | Phases 0-4: `fetch_brand_context.py` → `generate_queries.py` → `run_queries.py` → `analyze_response.py` | Requires at least one LLM key |
| 10 | AEO-02 Content Recommendations | `scrape_website.py` → `recommend_content.py` | Requires OPENAI_API_KEY |
| 11 | AEO-03 Social Listening | `plan_discovery.py` → `search_serp.py` → `classify_results.py` → `compile_sheet.py` | Requires APIFY_TOKEN |

### Step skipping rules

- **SEO-07**: Skip entirely if no GSC export file is provided. Note in markdown: `SKIPPED - no GSC export`.
- **SEO-08**: Skip `backlink_gap.py` if no Ahrefs/Majestic data. Run `top_pages.py` and `content_gap.py` with Apify if available.
- **Any step**: If a required API key is missing, skip that step, log the reason, and continue.
- **Never fabricate output.** If a script fails, log the error, mark PARTIAL, and move on.

---

## {Company}_analysis.md template

Initialise the file with this header, then append step blocks as each step completes.

```markdown
# {Company} - SEO / AEO Analysis
**Domain:** {domain}
**Date:** {YYYY-MM-DD}
**Analyst:** Raygency

---

## Company Overview
[2-3 sentence description of company, category, and target market - derived from brand docs or homepage crawl]

**Key competitors:** [list]
**Primary market:** [UK / US / global]
**Content maturity:** [early / developing / established]

---
```

After each step, append a block in this format:

```markdown
## Step N - [Skill Name]
**Status:** DONE | SKIPPED | PARTIAL
**Output files:** [paths to key output files]

### Findings
[3-8 bullet points. Specific numbers, named pages, real URLs. No vague generalisations.]

### Priority actions
1. [Specific, actionable fix with estimated impact]
2. ...

---
```

After all steps, append the final summary:

```markdown
## Final Priority List

| # | Action | Skill | Effort | Impact |
|---|--------|-------|--------|--------|
| 1 | ... | SEO-01 | Low | High |
| 2 | ... | AEO-01 | Medium | High |
...

## Deliverables
- [Findings report]({Company}_report.html)
- [AEO Brand Presence Dashboard]({Company}_aeo_dashboard.html)
- AEO dashboard raw data: `skills/aeo-brand-visibility-analysis/output/{slug}/scored_rows.jsonl`
```

---

## Generating the two HTML deliverables

Run both after all steps complete (or as soon as AEO-01 Phase 4 is done for the dashboard).

### 1. AEO dashboard

```bash
python3 "skills/aeo-brand-visibility-analysis/scripts/render_dashboard.py" \
    --scored  "skills/aeo-brand-visibility-analysis/output/{slug}/scored_rows.jsonl" \
    --brand-profile "skills/aeo-brand-visibility-analysis/output/{slug}/brand_profile.json" \
    --queries "skills/aeo-brand-visibility-analysis/output/{slug}/queries.json" \
    --runs-dir "skills/aeo-brand-visibility-analysis/runs/{slug}/" \
    --out "company docs/{Company}/{Company}_aeo_dashboard.html"
```

Verify the file was written:
```bash
ls -lh "company docs/{Company}/{Company}_aeo_dashboard.html"
```

### 2. Findings report (markdown to HTML)

Convert `{Company}_analysis.md` to a styled, self-contained HTML file. Use this Python script - no external dependencies:

```python
#!/usr/bin/env python3
"""Convert {Company}_analysis.md to a styled self-contained HTML report."""
import re, sys
from pathlib import Path
from html import escape

def md_to_html(md):
    lines = md.split("\n")
    html_lines = []
    in_table = False
    in_code = False
    in_list = False
    code_buf = []

    for line in lines:
        # Code blocks
        if line.startswith("```"):
            if not in_code:
                lang = line[3:].strip()
                in_code = True
                code_buf = []
            else:
                in_code = False
                code_content = escape("\n".join(code_buf))
                html_lines.append(f'<pre><code>{code_content}</code></pre>')
            continue
        if in_code:
            code_buf.append(line)
            continue

        # Close list if needed
        if in_list and not re.match(r'^(\d+\.|[-*]) ', line) and line.strip():
            html_lines.append('</ul>')
            in_list = False

        # Headings
        m = re.match(r'^(#{1,4})\s+(.*)', line)
        if m:
            level = len(m.group(1))
            text = inline_md(m.group(2))
            html_lines.append(f'<h{level}>{text}</h{level}>')
            continue

        # HR
        if re.match(r'^---+$', line.strip()):
            html_lines.append('<hr>')
            continue

        # Table
        if '|' in line and re.match(r'^\s*\|', line):
            if not in_table:
                in_table = True
                html_lines.append('<table>')
                cells = [c.strip() for c in line.strip().strip('|').split('|')]
                html_lines.append('<thead><tr>' + ''.join(f'<th>{inline_md(c)}</th>' for c in cells) + '</tr></thead><tbody>')
            elif re.match(r'^\s*\|[-| :]+\|', line):
                pass
            else:
                cells = [c.strip() for c in line.strip().strip('|').split('|')]
                html_lines.append('<tr>' + ''.join(f'<td>{inline_md(c)}</td>' for c in cells) + '</tr>')
            continue
        else:
            if in_table:
                html_lines.append('</tbody></table>')
                in_table = False

        # Lists
        m = re.match(r'^(\d+)\. (.*)', line)
        if m:
            if not in_list:
                html_lines.append('<ol>')
                in_list = 'ol'
            html_lines.append(f'<li>{inline_md(m.group(2))}</li>')
            continue
        m = re.match(r'^[-*] (.*)', line)
        if m:
            if not in_list:
                html_lines.append('<ul>')
                in_list = 'ul'
            html_lines.append(f'<li>{inline_md(m.group(1))}</li>')
            continue

        # Blank line
        if not line.strip():
            if in_list:
                html_lines.append(f'</{in_list}>')
                in_list = False
            html_lines.append('')
            continue

        # Paragraph
        html_lines.append(f'<p>{inline_md(line)}</p>')

    if in_table:
        html_lines.append('</tbody></table>')
    if in_list:
        html_lines.append(f'</{in_list}>')

    return '\n'.join(html_lines)


def inline_md(text):
    text = escape(text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)
    text = re.sub(r'`(.+?)`', r'<code>\1</code>', text)
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', text)
    return text


def build_report(md_path, html_path, company):
    md = Path(md_path).read_text(encoding='utf-8')
    body = md_to_html(md)
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{escape(company)} SEO / AEO Analysis Report</title>
<style>
  :root {{
    --ink: #1a2f2a;
    --ink-soft: #56635e;
    --bg: #faf8f4;
    --surface: #ffffff;
    --border: #e3ddd0;
    --accent: #2d6a4f;
    --accent-light: #f0f7f4;
    --warn: #bc4749;
    --honey: #f2cc8f;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif;
          background: var(--bg); color: var(--ink); font-size: 14px; line-height: 1.7; }}
  .wrapper {{ max-width: 900px; margin: 0 auto; padding: 40px 24px 80px; }}
  .cover {{ background: var(--accent); color: white; padding: 48px 40px 40px;
            border-radius: 8px; margin-bottom: 40px; }}
  .cover h1 {{ font-size: 28px; font-weight: 700; margin-bottom: 8px; }}
  .cover .meta {{ font-size: 12px; opacity: 0.75; letter-spacing: 0.04em; text-transform: uppercase; }}
  h1 {{ font-size: 24px; font-weight: 700; color: var(--accent); margin: 36px 0 12px; border-bottom: 2px solid var(--border); padding-bottom: 6px; }}
  h2 {{ font-size: 18px; font-weight: 700; color: var(--ink); margin: 28px 0 10px; }}
  h3 {{ font-size: 15px; font-weight: 700; color: var(--ink-soft); margin: 20px 0 8px; text-transform: uppercase; letter-spacing: 0.05em; }}
  h4 {{ font-size: 14px; font-weight: 700; margin: 16px 0 6px; }}
  p {{ margin: 0 0 12px; color: var(--ink); }}
  ul, ol {{ margin: 8px 0 14px 20px; }}
  li {{ margin-bottom: 5px; }}
  strong {{ font-weight: 700; }}
  em {{ font-style: italic; }}
  code {{ background: #f1ede6; border-radius: 3px; padding: 1px 5px; font-size: 12px; font-family: "SF Mono", "Fira Mono", monospace; }}
  pre {{ background: #1a2f2a; color: #c8d5cf; border-radius: 6px; padding: 16px; overflow-x: auto; margin: 12px 0 18px; }}
  pre code {{ background: none; padding: 0; font-size: 12px; color: inherit; }}
  hr {{ border: none; border-top: 1px solid var(--border); margin: 32px 0; }}
  table {{ width: 100%; border-collapse: collapse; margin: 16px 0 24px; font-size: 13px; }}
  th {{ background: var(--accent); color: white; font-weight: 700; text-align: left; padding: 8px 12px; }}
  td {{ border-bottom: 1px solid var(--border); padding: 7px 12px; vertical-align: top; }}
  tr:nth-child(even) td {{ background: var(--accent-light); }}
  a {{ color: var(--accent); text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
  .step-block {{ background: var(--surface); border: 1px solid var(--border); border-radius: 6px;
                  padding: 20px 24px; margin: 20px 0; }}
  .status-done   {{ display: inline-block; background: #d1fae5; color: #065f46; font-size: 11px; font-weight: 700;
                    padding: 2px 8px; border-radius: 12px; text-transform: uppercase; letter-spacing: 0.05em; }}
  .status-skip   {{ display: inline-block; background: #fef3c7; color: #92400e; font-size: 11px; font-weight: 700;
                    padding: 2px 8px; border-radius: 12px; text-transform: uppercase; letter-spacing: 0.05em; }}
  .status-partial {{ display: inline-block; background: #fee2e2; color: #991b1b; font-size: 11px; font-weight: 700;
                     padding: 2px 8px; border-radius: 12px; text-transform: uppercase; letter-spacing: 0.05em; }}
  footer {{ margin-top: 60px; font-size: 11px; color: var(--ink-soft); text-align: center; }}
</style>
</head>
<body>
<div class="wrapper">
<div class="cover">
  <div class="meta">SEO / AEO Analysis Report</div>
  <h1>{escape(company)}</h1>
  <div class="meta">Produced by Raygency &nbsp;|&nbsp; Powered by Claude</div>
</div>
{body}
<footer>Generated by Raygency SEO/AEO Workshop &nbsp;-&nbsp; {escape(company)} Analysis</footer>
</div>
</body>
</html>"""
    Path(html_path).write_text(html, encoding='utf-8')
    print(f"Report written: {html_path}")


if __name__ == "__main__":
    md_path  = sys.argv[1]
    html_path = sys.argv[2]
    company  = sys.argv[3] if len(sys.argv) > 3 else Path(md_path).stem.replace('_analysis', '')
    build_report(md_path, html_path, company)
```

Save this script as `scripts/build_report.py` inside the workshop root, then run:

```bash
python3 scripts/build_report.py \
    "company docs/{Company}/{Company}_analysis.md" \
    "company docs/{Company}/{Company}_report.html" \
    "{Company}"
```

Verify:
```bash
ls -lh "company docs/{Company}/{Company}_report.html"
```

---

## Final verification checklist

Before reporting complete to the user, confirm all three of these exist:

```bash
ls -lh \
  "company docs/{Company}/{Company}_analysis.md" \
  "company docs/{Company}/{Company}_report.html" \
  "company docs/{Company}/{Company}_aeo_dashboard.html"
```

If any file is missing, generate it before continuing.

Then open both HTML files:
```bash
open "company docs/{Company}/{Company}_report.html"
open "company docs/{Company}/{Company}_aeo_dashboard.html"
```

---

## Reporting to the user

After all steps and files are confirmed, present this summary:

```
CAMPAIGN COMPLETE: {Company}
==============================
Steps run:   [N]/11
Steps done:  [N]
Steps skipped: [N] ([reasons])

TOP 5 PRIORITIES
1. [action] - [skill] - [impact]
2. ...

DELIVERABLES
  Findings report:    company docs/{Company}/{Company}_report.html
  AEO dashboard:      company docs/{Company}/{Company}_aeo_dashboard.html
  Raw analysis log:   company docs/{Company}/{Company}_analysis.md
```

---

## Checkpoint discipline

- Append to `{Company}_analysis.md` **immediately** after each step completes, before starting the next.
- If the session is interrupted, the markdown file is the restart point. On resume: read it, identify the last completed step, and continue from the next one.
- Never overwrite the markdown file. Always append.
- The markdown is the source of truth. The HTML report is regenerated from it at the end.
