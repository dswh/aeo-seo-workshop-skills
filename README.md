# SEO and AEO workshop skills

- **Will buyers find your product on Google, and will AI recommend it?** Run the same buyer question through both and see where the results differ.
- Use the findings to improve your own site or offer a **visibility audit** to a client. Deliver an HTML report, one proposed page edit and a way to test it.
- Start with the four prompts below. Your agent picks the skills it needs from the [15 available](#the-essential-three).

## Prerequisites

- Claude Code or Codex with access to a project folder.
- Python 3.12 and the [project dependencies](requirements.txt). Your agent can handle setup.
- Web access for research. For live answers, use a connected browser or copy the replies and source links yourself. No paid data service is required for this route.

## Getting started

Pick **one product or service** from your own business or a client’s website. Choose one buyer and one market. If the brand sells several products, use the specific product page.

Open the cloned repo or give your agent the link in Prompt 1. Replace the brackets and use the same chat for all four prompts.

### 1. Research the product and its buyers

```text
Set up https://github.com/dswh/aeo-seo-workshop-skills if needed and read ROUTING.md.
Start a fresh audit of [brand] at [product URL] for [buyer] in [market].
Research the website and competing products. Show me what buyers compare and link to your sources.
```

**Outcome** · A product summary, buyer needs and a shortlist of alternatives. Check the facts and correct any assumptions before continuing.

### 2. Choose the question and check Google

```text
Draft five questions buyers might ask without naming our brand. Pick one close to a purchase.
Check Google Search for that question and inspect our most relevant page.
Show me the results, the page’s answer and any technical issues.
```

**Outcome** · One exact question, the pages Google returned and the page to investigate. Keep the wording unchanged for Step 3.

### 3. Compare the AI answers

```text
Use OpenAEO to test that exact question in Google AI Mode and ChatGPT, each in a fresh chat.
Save the replies and source links. If you need me to collect one, give me the exact question to paste.
Show who was mentioned, whose site was cited, who was recommended and who came first.
```

**Outcome** · A side-by-side comparison for one question. An answer can cite your website and recommend a competitor. Keep Google Search separate. Mark missing answers as unknown. Collect at least one AI answer before Step 4.

### 4. Recommend one change and deliver the report

```text
Check the most important claim against its source. Should we edit our page or create a new one?
Draft one change and a plan to retest it. Use OpenAEO to save the audit as aeo/report.html.
Show me the report. Leave the live website unchanged.
```

**Outcome** · A client can inspect the evidence, approve one edit and see how you’ll check it. After publication, repeat the same question in the same market and tools. For a wider audit, repeat the process with more buyer questions.

## Which tools should I connect?

Start with browser access. Add another service only when you need the job it does.

| Job | What to use |
| --- | --- |
| Read the site and check Google, AI Mode and ChatGPT | Use the agent’s browser or connect [Playwright MCP](https://github.com/microsoft/playwright-mcp). If a site needs sign-in, open it yourself and share the result. |
| Extract text from many public pages | [Firecrawl MCP](https://docs.firecrawl.dev/mcp-server) is an optional connection for your agent. The repo’s content crawler can also run locally or use [Apify](https://docs.apify.com/integrations/api). |
| Run a larger automated comparison | AEO-01 needs Apify or [SerpApi](https://serpapi.com/search-api) for Google results and keys for the model providers you choose. Label API responses separately from browser answers. |
| Find public conversations on X, Reddit or LinkedIn | AEO-03 uses Apify and a model key to find and classify public search results. No separate X connection is required. |

Ask the agent to check access and explain costs before paid calls. Configure keys privately. Never paste them into a chat or commit them to the repo.

## The essential three

OpenAEO can deliver the audit on its own. These two editing skills help turn a finding into a page change.

| Skill | What it delivers | Prompt for your brand |
| --- | --- | --- |
| [OpenAEO](skills/openaeo/SKILL.md) | An HTML report with saved answers, source links and recommendations by question. | Which answers link to our site but recommend a competitor? |
| [Content recommendations · AEO-02](skills/aeo-content-recommendations/SKILL.md) | A decision on which pages to keep, improve or create. | For the biggest gap, should we edit an existing page or create one? |
| [On-page optimizer · SEO-03](skills/on-page-optimizer/SKILL.md) | Revised titles, headings and copy for an existing page. | Rewrite the opening to answer the buyer’s question. Show the before and after. |

## Four more skills used in the workshop

| Skill | When it helps | Prompt for your brand |
| --- | --- | --- |
| [Brand visibility analysis · AEO-01](skills/aeo-brand-visibility-analysis/SKILL.md) | Build a larger question set and run it across search and AI providers. | Draft 20 buyer questions for our product. Show me the questions before running them. |
| [Technical SEO audit · SEO-01](skills/technical-seo-audit/SKILL.md) | Find issues that block search engines from reading or indexing a page. | What could keep this page out of Google? Show the evidence. |
| [Internal linking optimizer · SEO-06](skills/internal-linking-optimizer/SKILL.md) | Find hard-to-reach pages and suggest links to them. | Which existing pages should link to our new guide? Suggest the link text. |
| [Content planner · SEO-05](skills/content-planner/SKILL.md) | Group related gaps and prioritize topics for a content brief. | Turn our top finding into a brief with a reviewer and a way to check the result. |

## Five skills for specific jobs

| Skill | When it helps | Prompt for your brand |
| --- | --- | --- |
| [Social listening · AEO-03](skills/aeo-social-listening/SKILL.md) | Find the words buyers use in public discussions. | Find public posts about the problem our product solves. Include source links. |
| [Content creator · SEO-02](skills/content-creator/SKILL.md) | Draft a new guide or article from a topic, brief and verified product facts. | Write the guide from our brief. Flag any claims we still need to verify. |
| [Schema markup generator · SEO-04](skills/schema-markup-generator/SKILL.md) | Create or validate structured data for a page. | Suggest the right schema for this guide and check it against the page. |
| [Search performance analyzer · SEO-07](skills/search-performance-analyzer/SKILL.md) | Spot missed clicks and declining pages in Search Console or Analytics exports. | Which pages appear often in Google but get few clicks? |
| [Competitor authority · SEO-08](skills/competitor-authority/SKILL.md) | Identify keywords competitors rank for and websites that link to them. | Which sites link to our competitors but skip us? Check costs first. |

## Three skills you can skip for a first audit

OpenAEO includes its own report. The two dashboard skills use the same layout for AEO-01 results. Pick one if you need it.

| Skill | When it helps | Prompt for your brand |
| --- | --- | --- |
| [Brand presence dashboard](skills/aeo-brand-presence-dashboard/SKILL.md) | Present an existing AEO-01 run as an interactive HTML dashboard. | Build a dashboard from our scored answers. Stop if the real data is missing. |
| [LLM brand dashboard](skills/aeo-llm-brand-dashboard/SKILL.md) | Explore individual questions and compare completed runs over time. | Compare our scored runs and show where our recommendations changed. |
| [SEO and AEO campaign runner](skills/run-seo-aeo-campaign/SKILL.md) | Coordinate research, site checks, writing and measurement. | Plan the campaign. Flag missing inputs and costs before starting. |

OpenAEO is adapted from [the original project](https://github.com/wespreadjam/openaeo) under its [MIT licence](skills/openaeo/LICENSE).
