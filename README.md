# SEO and AEO workshop skills

- A buyer asks an AI assistant what to buy. Your brand appears in the answer. **Did the assistant actually recommend it?**
- Start with two fictional answers. Learn to distinguish a mention, a citation and a recommendation. Then turn the evidence into a page edit you can test.
- This kit includes **15 skills** for Claude Code and Codex. The first exercise uses local files and Python. It needs no provider keys, live website or customer data.

[Install the kit](#install-the-kit) · [Claude Code](#use-the-skills-in-claude-code) · [Codex](#use-the-skills-in-codex) · [First audit](#run-your-first-audit) · [15 example prompts](#choose-a-skill-and-try-a-prompt) · [Troubleshooting](#troubleshooting)

## What will you build?

Imagine you run **Lark**, a fictional shift planner for fitness studios. A studio manager wants instructors to swap classes while keeping final approval.

| Buyer question | Evidence to collect | Decision |
| --- | --- | --- |
| Can search engines access our guide? | Response status, page title, headings and indexing directives | Fix a technical obstacle or keep investigating |
| Does an AI answer use our site? | Full answer and the URLs it actually links | Identify which claims the page supports |
| Does the answer recommend us? | The sentence that names a positive pick | Decide what evidence the buyer still needs |
| Did the change help? | Comparable answers before and after the edit, plus clicks or enquiries | Keep the edit, revise it or collect more observations |

**SEO** means search engine optimisation. **AEO** means answer engine optimisation. **GEO** means generative engine optimisation. In this workshop, you inspect both the page that can be found and the answer the buyer sees.

## Install the kit

### 1. Choose a coding agent

Use either tool. Skip the installer if your tool already works.

**Claude Code on macOS or Linux**

```sh
curl -fsSL https://claude.ai/install.sh | bash
```

**Claude Code on Windows PowerShell**

```powershell
irm https://claude.ai/install.ps1 | iex
```

**Codex CLI on macOS, Linux or Windows with Node.js and npm installed**

```sh
npm install -g @openai/codex
```

- Review the [Claude Code quickstart](https://code.claude.com/docs/en/quickstart) or [Codex CLI installation guide](https://developers.openai.com/codex/cli/) for the latest installer options. The npm command needs [Node.js and npm](https://nodejs.org/).
- If you already use the Codex desktop app, open the cloned folder as a local project. You can skip the Codex CLI installation.
- For the commands below, install [Git](https://git-scm.com/downloads) and [Python 3.12](https://www.python.org/downloads/). On Windows, install Git for Windows and the Python launcher. Reopen your terminal after installation.

### 2. Download the repository

Run these commands in **Terminal** or **PowerShell**. Paste agent prompts inside Claude Code or Codex later.

```sh
git --version
git clone https://github.com/dswh/aeo-seo-workshop-skills.git
cd aeo-seo-workshop-skills
```

The folder containing `README.md`, `requirements.txt`, `skills/` and `scripts/` is the **repository root**. Start every example there.

### 3. Set up Python

A virtual environment keeps these libraries separate from other projects. Choose one block.

**macOS or Linux**

```sh
python3.12 --version
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/check.py
mkdir -p work
```

**Windows PowerShell**

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/check.py
New-Item -ItemType Directory -Force -Path work | Out-Null
```

If activation is blocked, keep your current PowerShell policy. Use `.\.venv\Scripts\python.exe` in place of `python` for the installation, checks and examples.

**Check your result.** The last line of the check should begin with `15 skill manifests` and end with `passed.` The test uses synthetic files and a temporary local web server. It does not check paid provider accounts.

When you reopen the project, activate the environment again. You only need to reinstall dependencies if they change.

### 4. Check how the skills are installed

Every skill has a folder containing a `SKILL.md` instruction file. Some also have Python scripts, templates and examples.

| Project location | Purpose |
| --- | --- |
| [skills/](skills/) | One copy of each skill plus utilities in `_shared/` |
| `.claude/skills` | Project link to the same skills for Claude Code |
| `.agents/skills` | Project link to the same skills for Codex |
| [examples/](examples/) | Fictional Lark profile, questions, answers and product notes |
| `work/` | Your local inputs, decisions and outputs. Git ignores this directory. |

Cloning the project brings both links with it. Keep the whole repository together. Some skills import code from a neighbouring folder. No global skill install is needed for this workflow.

Some Windows checkouts and ZIP extractors turn links into text files. If the menus are empty, use the explicit file-path prompt below. It works from the repository root even without those links.

## Use the skills in Claude Code

1. Activate the Python environment. From the repository root, run `claude --version`, then `claude`.
2. Complete sign-in if prompted. Review the project before accepting a trust prompt.
3. Type `/` and search for `openaeo`. Select the project skill if it appears.
4. Paste this command **inside Claude Code**. The first request only reads the example files.

```text
/openaeo Use only examples/brand.json and examples/raw_responses.jsonl. Identify the buyer question, the two AI answers and the search result. Explain which records belong in the AI score. Stop before running tools that contact a provider.
```

Expect two AI answers and one separate search record. If Claude cannot find the command, use the file-path prompt below. See [Claude Code project skills](https://code.claude.com/docs/en/skills) for command discovery and scope.

## Use the skills in Codex

1. **Desktop** users can open the local `aeo-seo-workshop-skills` folder as a project and start a new chat there. **CLI** users can run `codex --version` and then `codex` in the activated terminal.
2. Sign in when prompted. Confirm that the working directory contains this README.
3. In the CLI, run `/skills` or type `$` and select `openaeo`. In a desktop chat, you can always use the file-path prompt below.
4. Paste this message **inside Codex CLI**. A shell can interpret the dollar sign as a variable.

```text
$openaeo Use only examples/brand.json and examples/raw_responses.jsonl. Identify the buyer question, the two AI answers and the search result. Explain which records belong in the AI score. Stop before running tools that contact a provider.
```

See [OpenAI’s skill guide](https://developers.openai.com/codex/skills/) for discovery and explicit invocation.

### A prompt that works in either tool

Use the full file path when two installed skills have similar names or the project shortcut is missing.

```text
Read skills/openaeo/SKILL.md and skills/openaeo/references/scoring.md.
For this exercise, use only examples/brand.json and examples/raw_responses.jsonl.
Show the buyer question. Separate the two answers from the search result.
Give me your proposed scoring rules before doing anything else.
Use local files only. Do not send data, use provider APIs or edit the examples.
```

For agent-run scripts, tell the agent to use `.venv/bin/python` on macOS or Linux, or `.venv\Scripts\python.exe` on Windows. A desktop chat can use a different environment from your terminal.

## Run your first audit

**Use the terminal for the Python commands.** Keep the agent open beside it. You can complete the scoring exercise without an AI account.

### Step 1. Read the buyer question

> Which scheduling tools let US fitness instructors swap shifts with manager approval?

Open [the saved answers](examples/raw_responses.jsonl). Each line is one record. Both answers name Lark. One recommends Finch and links to Lark’s guide. The other recommends Lark and cites a review.

### Step 2. Convert the workshop records into OpenAEO files

```sh
python scripts/import_answers.py examples/raw_responses.jsonl Q02 examples/brand.json work/audit
```

- Expect `p02 | 2 AI answers | 1 search row kept separate`. The importer converts the workshop ID `Q02` to the OpenAEO ID `p02`.
- Inspect `work/audit/answers/`, `prompts.md`, `captures.json` and `search.json`. The search listing stays outside the AI score.
- The importer accepts one unbranded question and one successful answer per engine. It keeps failed captures out of the score. It appends captured URLs and normalises long dashes.
- If you already imported the example, skip this step. For new data, choose a fresh destination and use it throughout.

### Step 3. Count names and links

```sh
python -I skills/openaeo/scripts/score_answers.py work/audit
```

Open `work/audit/results.json`. Look for **2/2 named** and **1/2 own site cited**. A `null` recommendation means a human still needs to read the answer.

### Step 4. Judge the recommendations

| Answer | Named Lark? | Linked to Lark? | Recommended brand | Reason |
| --- | --- | --- | --- | --- |
| `sample_a` | Yes | Yes | Finch | “Try Finch” makes the pick. Lark supplies a guide. |
| `sample_b` | Yes | No | Lark | “I would choose Lark” is a positive recommendation. |

In the `answers` array, change only the `recommended` field for each engine. Use `["Finch"]` for `sample_a` and `["Lark"]` for `sample_b`. Save the file. Use `[]` only when you have read the answer and found no positive picks.

Alternatively, paste this into either agent after reviewing the table.

```text
Read work/audit/results.json and both answers under work/audit/answers.
Check my proposed picks against the actual wording.
If supported, set recommended to ["Finch"] for sample_a and ["Lark"] for sample_b.
Change only those two fields. If the evidence differs, stop and explain why.
Show me the changes. Use no external services.
```

### Step 5. Score the same folder again

```sh
python -I skills/openaeo/scripts/score_answers.py work/audit
```

The scorer keeps the reviewed lists. You should now see **1/2 recommended** and **50% share of voice**. Here, one of two positive picks went to Lark. This is a fictional exercise. Two answers cannot establish market share or future performance.

### Step 6. Decide what to change

Read [the product notes](examples/page.md). The manager must approve the swap, yet that fact is easy to miss. Draft a clearer sentence, then check it against the notes.

> The swap appears on the rota only after the duty manager approves it.

Save the original question and evidence. For a live project, repeat the question under comparable conditions before and after the change. Record the date, engine, market, mode and sample count. Keep API and consumer-app answers separate.

## Choose a skill and try a prompt

Each example below works as a **file-path prompt** in either agent. Paste one block at a time. To use a shortcut, replace the first sentence with `/skill-name` in Claude Code or `$skill-name` in Codex CLI. Use the exact folder name in the linked path.

| Your task | Start here |
| --- | --- |
| Measure brand visibility | AEO-01 and OpenAEO |
| Improve an existing page | AEO-02, SEO-03 and SEO-06 |
| Plan and draft a new resource | SEO-05, SEO-02 and SEO-04 |
| Investigate traffic or competitors | SEO-01, SEO-07 and SEO-08 |
| Find customer language | AEO-03 |
| Report or coordinate a campaign | The two dashboard skills and the campaign runner |

The examples default to local practice or planning. A full provider-based run needs the inputs listed in the skill. If you skip the first audit, start with AEO-01, SEO-05 or SEO-07.

### 1. [AEO-01 · Brand visibility analysis](skills/aeo-brand-visibility-analysis/SKILL.md)

Claude Code `/aeo-brand-visibility-analysis` · Codex CLI `$aeo-brand-visibility-analysis`

Build a question set that gives every brand a fair chance. Check that the target name stays out of discovery questions.

```text
Read skills/aeo-brand-visibility-analysis/SKILL.md.
Use examples/brand_profile.json and examples/page.md for a US fitness studio manager.
Show me the buyer profile first. After I confirm, draft six unbranded questions.
Pair three category terms with three everyday descriptions of the same problems.
Save a practice set to work/questions.md. Stop before any API calls.
```

### 2. [AEO-02 · Content recommendations](skills/aeo-content-recommendations/SKILL.md)

Claude Code `/aeo-content-recommendations` · Codex CLI `$aeo-content-recommendations`

Decide whether the buyer needs a new page or a clearer section. Use the scored exercise and product notes.

```text
Read skills/aeo-content-recommendations/SKILL.md.
Use work/audit/results.json, examples/page.md and the Q02 question.
Assess only the supplied page. Choose maintain, minor_optimization, section_addition or new_article.
Justify your choice with one existing passage and one unanswered buyer question.
Save work/recommendation.md. State the limits of this single-page review. Do not crawl.
```

### 3. [AEO-03 · Social listening](skills/aeo-social-listening/SKILL.md)

Claude Code `/aeo-social-listening` · Codex CLI `$aeo-social-listening`

Find the words potential customers use before they know a product name.

```text
Read skills/aeo-social-listening/SKILL.md.
Plan a weekly search for public discussions about last-minute fitness instructor cover.
Draft five search queries, three exclusion rules and a table for URL, date, problem and relevance.
Save work/listening-plan.md. Do not collect posts, invent quotes or contact anyone.
```

### 4. [SEO-01 · Technical SEO audit](skills/technical-seo-audit/SKILL.md)

Claude Code `/technical-seo-audit` · Codex CLI `$technical-seo-audit`

Check one public page you manage. Supply its real URL when asked. This example needs internet access.

```text
Read skills/technical-seo-audit/SKILL.md.
Ask me for one public page URL that I manage. Run the single-page audit only.
Report HTTP status, index directives, canonical URL and H1 with evidence from the saved JSON.
Save work/page-audit.json and explain the highest-priority finding.
Skip paid services. If access fails, describe the failure and leave indexing status unknown.
```

### 5. [SEO-02 · Content creator](skills/content-creator/SKILL.md)

Claude Code `/content-creator` · Codex CLI `$content-creator`

Draft useful copy from confirmed facts. Try SEO-05 first if you want a full brief.

```text
Read skills/content-creator/SKILL.md.
Use examples/page.md and work/brief.md if it exists.
Draft a short guide for a studio manager handling a shift swap.
Cover the request, acceptance, approval and what happens if nobody accepts.
Use only supplied facts. Save work/guide.md and list missing details separately.
Draft in this chat without invoking an external writing API or publishing.
```

### 6. [SEO-03 · On-page optimizer](skills/on-page-optimizer/SKILL.md)

Claude Code `/on-page-optimizer` · Codex CLI `$on-page-optimizer`

Make the answer easier to find on an existing page.

```text
Read skills/on-page-optimizer/SKILL.md.
Review examples/page.md for the phrase “fitness instructor shift swaps”.
Suggest a title, H1 and opening paragraph that answer who approves the change.
Show the original and proposed wording with a reason for each edit in work/on-page.md.
Use the supplied text only. Mark competitor comparisons unavailable.
```

### 7. [SEO-04 · Schema markup generator](skills/schema-markup-generator/SKILL.md)

Claude Code `/schema-markup-generator` · Codex CLI `$schema-markup-generator`

Keep machine-readable structured data consistent with the visible page.

```text
Read skills/schema-markup-generator/SKILL.md.
Use examples/page.md and the Article template in this skill.
Draft an Article JSON-LD example using supported facts only. Save work/article.json.
List missing author, publication date and image information separately.
Check the JSON locally. Explain what still needs verification before publication.
```

### 8. [SEO-05 · Content planner](skills/content-planner/SKILL.md)

Claude Code `/content-planner` · Codex CLI `$content-planner`

Turn related questions into a brief. Check that overlapping questions do not become duplicate pages.

```text
Read skills/content-planner/SKILL.md.
Use examples/queries.json to create work/topics.txt with one question per line.
Run the local ingest_signals.py script with --manual-txt work/topics.txt --out work/signals.json.
Group the questions by decision. Draft one brief in work/brief.md using examples/page.md.
Include audience, proposed heading, proof needed and a next action. Skip live search providers.
```

### 9. [SEO-06 · Internal linking optimizer](skills/internal-linking-optimizer/SKILL.md)

Claude Code `/internal-linking-optimizer` · Codex CLI `$internal-linking-optimizer`

Give the reader a useful next step without duplicating links.

```text
Read skills/internal-linking-optimizer/SKILL.md.
Use examples/page.md as the source. Assume a hypothetical destination /help/manager-approval.
Check whether the source already links there. Suggest one anchor and its exact placement.
Save work/link-plan.md. Flag the destination as unverified. Do not infer site-wide orphan status.
```

### 10. [SEO-07 · Search performance analyzer](skills/search-performance-analyzer/SKILL.md)

Claude Code `/search-performance-analyzer` · Codex CLI `$search-performance-analyzer`

Interpret a Google Search Console export. The included coffee example is a separate dataset.

```text
Read skills/search-performance-analyzer/SKILL.md.
Run its local striking_distance.py with --gsc-csv skills/on-page-optimizer/examples/sample_gsc.csv --out-dir work/search.
Explain the difference between impressions, clicks, click-through rate and average position.
Show which query has the largest click-through gap and one title change to test.
Use only the sample export. Label estimated gains as estimates.
```

The sample produces two rows in `striking_distance.csv` and one in `ctr_gap.csv`. The latter is “how to brew filter coffee”.

### 11. [SEO-08 · Competitor authority](skills/competitor-authority/SKILL.md)

Claude Code `/competitor-authority` · Codex CLI `$competitor-authority`

Plan a competitor comparison and understand its costs before collecting data.

```text
Read skills/competitor-authority/SKILL.md.
Use the fictional Lark and Finch profiles in examples/brand.json.
Prepare work/competitor-plan.md with the inputs for a keyword gap and a backlink gap.
Explain which evidence each comparison needs and where results may be missing.
Stop before any provider call, including dry_run.py. Do not invent volumes or links.
```

### 12. [Brand presence dashboard](skills/aeo-brand-presence-dashboard/SKILL.md)

Claude Code `/aeo-brand-presence-dashboard` · Codex CLI `$aeo-brand-presence-dashboard`

Learn how to present a real audit without mixing in generated preview numbers.

```text
Read skills/aeo-brand-presence-dashboard/SKILL.md.
Check work/real-run for brand_profile.json, queries.json and scored_rows.jsonl.
If any are missing, list the missing files and stop. Never substitute preview data.
Otherwise run the AEO-01 dashboard renderer using those files and write work/presence.html.
Report how many scored rows were loaded and which engines they represent.
```

On a fresh clone, expect a missing-files report. Use the next skill to explore a working preview.

### 13. [LLM brand dashboard](skills/aeo-llm-brand-dashboard/SKILL.md)

Claude Code `/aeo-llm-brand-dashboard` · Codex CLI `$aeo-llm-brand-dashboard`

Explore the same renderer with deliberately synthetic data.

```text
Read skills/aeo-llm-brand-dashboard/SKILL.md.
Run skills/aeo-brand-visibility-analysis/scripts/render_dashboard.py with --brand-profile examples/brand_profile.json --queries examples/queries.json --scored work/preview-only/missing.jsonl --out work/preview.html.
The missing scored file is intentional. Confirm the renderer generated demo rows.
Explain how to use Query Browser. Label all numbers and historical trends as synthetic.
```

Open `work/preview.html` in a browser. The preview uses an illustrative brand and simulated results. It does not measure Lark or your website.

### 14. [Full SEO and AEO campaign runner](skills/run-seo-aeo-campaign/SKILL.md)

Claude Code `/run-seo-aeo-campaign` · Codex CLI `$run-seo-aeo-campaign`

See how all 11 workshop skills fit together before running a campaign.

```text
Read skills/run-seo-aeo-campaign/SKILL.md and ROUTING.md.
Plan a campaign for the fictional studio scheduling product in examples/brand_profile.json.
Map each of the 11 workshop skills to its input, output, dependencies and review point.
Mark missing data, provider costs and steps we can practise locally.
Save work/campaign-plan.md. Stop at the plan. Do not execute the campaign.
```

### 15. [OpenAEO](skills/openaeo/SKILL.md)

Claude Code `/openaeo` · Codex CLI `$openaeo`

OpenAEO produces a standalone **HTML audit report**. The first screen shows how often the brand was recommended, which services were tested and the first change to consider. Select a square for the saved answer and sources. The report works offline and includes print and CSV controls.

For a new audit, use this prompt in Claude Code or Codex.

```text
Use OpenAEO to audit [brand and website] for [buyer and market].
Show me the questions first. Deliver the findings in a buyer-ready HTML report.
Show what to change first, the evidence and how to check the result.
```

For the local exercise, reuse the reviewed scores from Step 5.

```text
Read skills/openaeo/SKILL.md and its references/scoring.md.
Use work/audit/answers and work/audit/results.json from the first exercise.
Turn this fictional example into work/audit/report.html.
Use examples/page.md to suggest one fix and a way to retest it.
Keep the search result separate and label the demo data.
Do not change the scores, upload the answers or contact a service.
```

## Move from practice to a live audit

1. Create a new folder under `work/` for each brand and capture date. Keep the examples intact.
2. Replace fictional inputs with approved public product facts. [AEO-01](skills/aeo-brand-visibility-analysis/SKILL.md) uses the workshop profile format. [OpenAEO](skills/openaeo/SKILL.md) uses a separate brand and domain file. Compare [the workshop profile](examples/brand_profile.json) with [the OpenAEO input](examples/brand.json).
3. Agree on the buyer, country and decision. Review discovery prompts before collection. Keep questions that name the brand separate for factual checks.
4. Choose manual collection or provider APIs. For a manual pass, ask OpenAEO for a paste pack. Use a fresh conversation for each buyer question. Save the full reply and source URLs under `answers/<engine>/<id>.md` inside your audit folder.
5. For a workshop API run, use the [AEO-01 procedure](skills/aeo-brand-visibility-analysis/SKILL.md) to create `raw_responses.jsonl`. Adapt the importer command from step 2 above to your file, question ID, brand file and a fresh output folder.
6. Review the answer text before grading recommendations. Check product claims on the cited pages. Record what remains unknown.
7. Change one page at a time. For an important query, try three fresh samples per engine before and after the edit. Keep the prompt, market and mode consistent. Report small differences as uncertain.

### Which steps need credentials?

| Task | What you need |
| --- | --- |
| Local scoring, example dashboard, sample search analysis | Installed Python environment. No provider keys. |
| Asking Claude Code or Codex to help | Access to the coding agent you choose. Its sign-in is separate from provider credentials for Python scripts. |
| Single public page check | Network access. Optional services may need additional credentials. |
| AEO-01 automated search | A search results provider, `SERPAPI_KEY` or `APIFY_TOKEN`. Configure the model providers you intend to call. |
| Model-backed workshop steps | The applicable script may use `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` or `PERPLEXITY_API_KEY`. Check each skill before running it. |
| Social listening and competitor collection | Apify access for those workflows. The competitor skill’s dry run can spend credits. Review the provider settings and budget first. |

Set credentials privately in the shell or environment running the scripts. Never paste secrets into a prompt, issue, screenshot or shared file. The following check reports configured AEO-01 providers. It does not verify billing or account access.

```sh
python skills/aeo-brand-visibility-analysis/scripts/run_queries.py --check-providers
```

If you are doing the local exercise, skip the provider check. It reports an error when no search provider is configured. Before any live run, ask what data will leave your machine and what it could cost. Review drafts before sending, publishing or changing a site.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| A skill is missing from the menu | Open the repository root, restart the agent and try the explicit file-path prompt. Confirm `skills/openaeo/SKILL.md` exists. |
| The agent picks the wrong skill | Provide its exact `skills/<folder>/SKILL.md` path and name the input files. |
| Python reports a missing module | Run `python -c "import sys; print(sys.executable)"`. Confirm the path includes this project’s `.venv`, then reinstall from `requirements.txt`. |
| A command cannot find a file | Start in the repository root. Resolve a skill’s own relative script paths inside its skill folder.  |
| The importer says the destination exists | Reuse the current folder for rescoring. Choose a new folder for new answers so you keep earlier reviews. |
| Recommendation count is missing | Check for `null` lists, review the saved replies and run the scorer again against the same output. |
| The dashboard says demo data | Check the scored file path. A missing input can trigger generated data. Keep this preview separate from any client report. |
| Search data produces zero rows | Check the CSV headers, date range and minimum impressions. Use the included sample first. |

## Further reading and credits

- [Routing guide](ROUTING.md) maps requests to workshop skills.
- [OpenAEO method](knowledge/method/README.md) explains prompt design and measurement. [Playbooks](knowledge/playbooks/README.md) cover fixes.
- The workshop skills share a common folder layout. Both dashboards use the AEO-01 renderer.
- OpenAEO and its knowledge base come from [wespreadjam/openaeo at c2ceed6](https://github.com/wespreadjam/openaeo/tree/c2ceed6613c58da37aea4b5e1e4df97f8fb3d659) with punctuation normalised. The workshop edition adds a [portable HTML report](skills/openaeo/references/report.md) and a [local renderer](skills/openaeo/scripts/render_report.py). The [upstream MIT licence](skills/openaeo/LICENSE) applies to that material.
