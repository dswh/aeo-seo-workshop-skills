# SEO and AEO workshop skills

- Start with a buyer question. Collect the answers, inspect their sources and choose one change you can test.
- This repository contains 11 workshop skills, three campaign and dashboard helpers, and OpenAEO.
- Use [the routing guide](ROUTING.md) to pick a skill. The [OpenAEO method](knowledge/method/README.md) explains how to interpret a score.

## Run the local checks

Use Python 3.12 from the repository root. The checks use synthetic examples and a temporary localhost server.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/check.py
```

On Windows, activate with `.venv\Scripts\Activate.ps1` in PowerShell. Open the repository folder in your agent. Point it at a skill by path. On systems that support symbolic links, the project folders `.agents/skills` and `.claude/skills` also point to the same skills.

## Try an audit without provider keys

```sh
mkdir -p work
python -I skills/openaeo/scripts/score_answers.py skills/openaeo/scripts/tests/fixture/audit --out work/example.json
```

- Inspect `work/example.json`. Only p01 and p02 count towards discovery. The branded b01 checks accuracy.
- Read each saved answer. Fill its `recommended` list with positive picks in order. Use `[]` for no picks. Leave unread answers as `null`.
- Rerun the same command. The scorer preserves your reviews. Start a fresh output for new captures.
- Try this agent prompt after the first pass.

> Read skills/openaeo/SKILL.md and its scoring reference. Compare the answers in skills/openaeo/scripts/tests/fixture/audit/answers with work/example.json. For each discovery question, quote the line that supports a positive pick. Flag warnings and citations separately. Suggest ordered lists for my review. Use only local files and leave the fixtures untouched.

## Choose a skill

| Skill | Use it for |
| --- | --- |
| [AEO-01](skills/aeo-brand-visibility-analysis/SKILL.md) | Validate a buyer profile and measure brand visibility |
| [AEO-02](skills/aeo-content-recommendations/SKILL.md) | Match a gap to an existing page or justify creating one |
| [AEO-03](skills/aeo-social-listening/SKILL.md) | Find real questions in public discussions |
| [SEO-01](skills/technical-seo-audit/SKILL.md) | Check page access, metadata and headings |
| [SEO-02](skills/content-creator/SKILL.md) | Draft an article from a reviewed brief |
| [SEO-03](skills/on-page-optimizer/SKILL.md) | Improve the content of an existing page |
| [SEO-04](skills/schema-markup-generator/SKILL.md) | Generate and validate structured data |
| [SEO-05](skills/content-planner/SKILL.md) | Combine signals and prepare briefs |
| [SEO-06](skills/internal-linking-optimizer/SKILL.md) | Check paths between pages |
| [SEO-07](skills/search-performance-analyzer/SKILL.md) | Analyse search exports for click and query trends |
| [SEO-08](skills/competitor-authority/SKILL.md) | Compare authority and content gaps |
| [Brand presence dashboard](skills/aeo-brand-presence-dashboard/SKILL.md) | Refresh the dashboard from scored rows |
| [LLM brand dashboard](skills/aeo-llm-brand-dashboard/SKILL.md) | Inspect visual comparisons and trends |
| [Campaign runner](skills/run-seo-aeo-campaign/SKILL.md) | Coordinate the 11 workshop skills and log progress |
| [OpenAEO](skills/openaeo/SKILL.md) | Separate mentions, citations and recommendations, then rank fixes |

## Connect AEO-01 to OpenAEO

Use a new run directory for each capture. Place AEO-01 raw JSONL and an OpenAEO brand file under `work/`. The brand file needs a brand and a domain. Include competitors and aliases for meaningful comparisons.

```json
{"brand":"Lark","domain":"lark.example","market":"US","competitors":{"Finch":"finch.example"}}
```

```sh
python scripts/import_answers.py work/raw_responses.jsonl Q02 work/brand.json work/audit
python -I skills/openaeo/scripts/score_answers.py work/audit
```

- The importer accepts one unbranded buyer question per run. Check its type and wording tags in `prompts.md` before scoring.
- It appends captured source URLs, normalises long dashes and writes one answer per API. It separates search evidence into `search.json` and logs missing captures in `captures.json`.
- Keep API and consumer app results separate. Check the saved text and links before interpreting the score.
- For a live collection, start with the skill's input step. Review the proposed prompt set and provider costs before running queries. Some workshop steps use external APIs. Configure only the required variables in your shell.
- Keep company documents, exports and results in ignored folders. Never commit credentials. Do not publish drafts or send outreach without approval.
- Resolve paths that start with `skills/` from this repository. Resolve a skill's own `scripts/`, templates and references from its directory. The dashboard renderer uses preview data when scored rows are missing. Verify its input before presenting.

## Provenance

The workshop files use a common directory layout with adjusted paths and front matter. Both dashboards use the AEO-01 renderer. OpenAEO and its knowledge base come from [wespreadjam/openaeo at c2ceed6](https://github.com/wespreadjam/openaeo/tree/c2ceed6613c58da37aea4b5e1e4df97f8fb3d659) with punctuation normalised. The [upstream MIT licence](skills/openaeo/LICENSE) covers that material. The instructor's original client files, credentials and archived responses stay outside the package.
