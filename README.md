# SEO and AEO workshop skills

- **Start with OpenAEO.** Find out whether AI assistants mention your brand, link to your site or recommend you to a buyer.
- Get a shareable **HTML report** with the original answers, competitor picks and the first change to test.
- The repo contains 15 skills. Use one for the audit. Add two more to plan and draft a page edit.

## Prerequisites

- Claude Code or Codex, with access to a project folder.
- Python 3.12 and the [project dependencies](requirements.txt). Your agent can handle setup.
- The practice audit uses saved examples. Live checks may need internet access, account access or paid API credits.

## Get your first report

Paste this into a new chat. Your agent handles setup and picks the files.

```text
Set up https://github.com/dswh/aeo-seo-workshop-skills for me.
Use OpenAEO on the saved Lark example in the examples folder.
Create an HTML report with one page edit to test. Skip live checks.
```

Open the report and select a square to read the answer. Both answers mention Lark, but one links to Lark’s guide and recommends Finch. You should see **1 recommendation out of 2 answers**. Google Search is counted separately.

[See the saved answers](examples/raw_responses.jsonl) · [Check the product facts](examples/page.md)

## Try it on your product or a client’s website

Replace the brackets and paste this into the same chat.

```text
Use OpenAEO to audit [brand and website] for [buyer] in [market].
Show me the questions first. Ask before using paid services.
Give me an HTML report showing who gets recommended, why and what to fix first.
```

For **PhonePe**, a buyer might ask *Five friends paid for different parts of a Goa trip. Which app can work out who owes whom?*

Check whether the answer recommends PhonePe to calculate the split or mentions it only as a way to pay.

## The essential three

Start with **OpenAEO**. If the client wants a fix, use the next two prompts in the same chat.

| Skill | What it delivers | Example prompt |
| --- | --- | --- |
| [OpenAEO](skills/openaeo/SKILL.md) | An HTML report with saved answers, source links and recommendations by question. | Which answers link to our site but recommend a competitor? |
| [Content recommendations · AEO-02](skills/aeo-content-recommendations/SKILL.md) | A decision on which pages to keep, improve or create. | For the biggest gap, should we edit an existing page or create one? |
| [On-page optimizer · SEO-03](skills/on-page-optimizer/SKILL.md) | Revised titles, headings and copy for an existing page. | Rewrite the opening to answer the buyer’s question. Show the before and after. |

Give the client **the report, one proposed edit and a question to retest**.

## Four more skills used in the workshop

| Skill | When it helps | Example prompt |
| --- | --- | --- |
| [Brand visibility analysis · AEO-01](skills/aeo-brand-visibility-analysis/SKILL.md) | Build a larger question set and run it across search and AI providers. | Draft 20 buyer questions for our product. Show me the questions before running them. |
| [Technical SEO audit · SEO-01](skills/technical-seo-audit/SKILL.md) | Find issues that block search engines from reading or indexing a page. | What could keep this page out of Google? Show the evidence. |
| [Internal linking optimizer · SEO-06](skills/internal-linking-optimizer/SKILL.md) | Find hard-to-reach pages and suggest links to them. | Which existing pages should link to our new guide? Suggest the link text. |
| [Content planner · SEO-05](skills/content-planner/SKILL.md) | Group related gaps and prioritize topics for a content brief. | Turn our top finding into a brief with a reviewer and a way to check the result. |

## Five skills for specific jobs

| Skill | When it helps | Example prompt |
| --- | --- | --- |
| [Social listening · AEO-03](skills/aeo-social-listening/SKILL.md) | Find the words buyers use in public discussions. | Find posts about splitting trip expenses. Include source links. |
| [Content creator · SEO-02](skills/content-creator/SKILL.md) | Draft a new guide or article from a topic, brief and verified product facts. | Write the guide from our brief. Flag any claims we still need to verify. |
| [Schema markup generator · SEO-04](skills/schema-markup-generator/SKILL.md) | Create or validate structured data for a page. | Suggest the right schema for this guide and check it against the page. |
| [Search performance analyzer · SEO-07](skills/search-performance-analyzer/SKILL.md) | Spot missed clicks and declining pages in Search Console or Analytics exports. | Which pages appear often in Google but get few clicks? |
| [Competitor authority · SEO-08](skills/competitor-authority/SKILL.md) | Identify keywords competitors rank for and websites that link to them. | Which sites link to our competitors but skip us? Check costs first. |

## Three skills you can skip for a first audit

OpenAEO includes its own report. The two dashboard skills use the same layout for AEO-01 results. Pick one if you need it.

| Skill | When it helps | Example prompt |
| --- | --- | --- |
| [Brand presence dashboard](skills/aeo-brand-presence-dashboard/SKILL.md) | Present an existing AEO-01 run as an interactive HTML dashboard. | Build a dashboard from our scored answers. Stop if the real data is missing. |
| [LLM brand dashboard](skills/aeo-llm-brand-dashboard/SKILL.md) | Preview the dashboard before collecting answers, or explore results by question. | Use the included examples to preview the dashboard. Clearly label simulated data. |
| [SEO and AEO campaign runner](skills/run-seo-aeo-campaign/SKILL.md) | Coordinate research, site checks, writing and measurement. | Plan the campaign. Flag missing inputs and costs before starting. |

OpenAEO is adapted from [the original project](https://github.com/wespreadjam/openaeo) under its [MIT licence](skills/openaeo/LICENSE).
