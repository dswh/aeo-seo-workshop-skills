# Choosing a workshop skill

## First audit from the README

Follow the four prompts in sequence. Stop after the requested step. Use only the chosen product and the current run. Keep client files in a fresh folder under `work/`, with an `aeo/` directory inside. Tell the learner where you saved it. Never overwrite an earlier run.

1. **Research.** Read the product page and relevant pricing, help and competitor pages. Save the source links and separate confirmed facts from assumptions. Follow OpenAEO Step 0 for `aeo/brand.json`. Check browser access. Get approval before paid calls.
2. **Search.** Draft five unbranded questions using Brand Visibility guidance. Save only the chosen question as `p01` in `aeo/prompts.md`. Use Site Audit to inspect the relevant page. Save organic Google links in order in `aeo/search.json` as a list of records with `query_id` set to `Q01`, `query_tested` set to the exact question, `engine` set to `Google Search` and `serp_results` as a list of objects with a `url` field.
3. **Answers.** Use [OpenAEO](skills/openaeo/SKILL.md) for just that question. Open Google AI Mode and ChatGPT separately. Send only the exact question, without the brand brief. Save replies with their links under `aeo/answers/<engine>/p01.md` using `google-ai-mode` and `chatgpt`. If blocked, ask for the pasted result. Record missing coverage in notes and exclude it from scoring. Score, review recommendations in order and rescore. Never substitute a model simulation or a different search engine.
4. **Decision.** Verify a claim. Use Content Gaps guidance for the page decision and Page Editor or Article Writer for the draft. Save it in `aeo/fixes/`. Follow the [report fields](skills/openaeo/references/report.md) and render `aeo/report.html`. Include the proposed wording, source, check and sample limits. Require at least one reviewed AI answer. Check the report, CSV and evidence links. Leave publishing to the user.

Use the skills as guidance for this small audit. Run the full campaign or additional engines only on request.

## Choose a skill by the job

Use the plain names below in conversation. Open the linked instructions when a learner asks for that job.

| Skill | When to use it |
| --- | --- |
| [Article Writer](skills/article-writer/SKILL.md) | Draft a new article from a topic or brief. |
| [Brand Visibility](skills/brand-visibility/SKILL.md) | Compare brand mentions across many buyer questions. |
| [Campaign Runner](skills/campaign-runner/SKILL.md) | Coordinate a full search and AI campaign. |
| [Competitor Research](skills/competitor-research/SKILL.md) | Find competitor keywords and backlink opportunities. |
| [Content Gaps](skills/content-gaps/SKILL.md) | Decide which pages to improve or create. |
| [Content Planner](skills/content-planner/SKILL.md) | Group related questions and build writing briefs. |
| [Internal Links](skills/internal-links/SKILL.md) | Find isolated pages and suggest useful links. |
| [OpenAEO](skills/openaeo/SKILL.md) | Turn AI answers into an HTML visibility audit. |
| [Page Editor](skills/page-editor/SKILL.md) | Improve the copy on an existing page. |
| [Schema Builder](skills/schema-builder/SKILL.md) | Create or check structured data for a page. |
| [Search Performance](skills/search-performance/SKILL.md) | Find missed clicks and declining search traffic. |
| [Site Audit](skills/site-audit/SKILL.md) | Find issues that keep pages out of search. |
| [Social Listening](skills/social-listening/SKILL.md) | Find buyer questions in public conversations. |
| [Trend Dashboard](skills/trend-dashboard/SKILL.md) | Compare saved runs and inspect changes over time. |
| [Visibility Dashboard](skills/visibility-dashboard/SKILL.md) | View scored brand results in a single dashboard. |

For a first audit, start with OpenAEO. For a larger automated measurement, use Brand Visibility. Content Gaps decides which page needs work. Page Editor revises that page. Article Writer drafts a new one.

For a full campaign, use Campaign Runner. Check the required inputs, provider costs and intended outputs before running it.
