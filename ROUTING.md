# Choosing a workshop skill

### SEO (skills/)

| Sub-skill | SKILL.md path | When to route here |
|---|---|---|
| **SEO-01** technical-seo-audit | `skills/technical-seo-audit/SKILL.md` | "audit my site", "SEO issues on page", "is my page indexable / crawlable / fast", "run an SEO check" |
| **SEO-02** content-creator | `skills/content-creator/SKILL.md` | "write the article", "draft this post", "create content on X", "turn this brief into a blog post" |
| **SEO-03** on-page-optimizer | `skills/on-page-optimizer/SKILL.md` | "optimize this page for [keyword]", "rewrite the title/meta", "this page isn't ranking", "rank this for X" |
| **SEO-04** schema-markup-generator | `skills/schema-markup-generator/SKILL.md` | "add schema to this page", "generate JSON-LD", "validate this schema", "what schema should this page have" |
| **SEO-05** content-planner | `skills/content-planner/SKILL.md` | "what should we write next", "build a content plan", "turn these signals into briefs" |
| **SEO-06** internal-linking-optimizer | `skills/internal-linking-optimizer/SKILL.md` | "improve internal linking", "find orphan pages", "wire up pillar pages", "internal link audit" |
| **SEO-07** search-performance-analyzer | `skills/search-performance-analyzer/SKILL.md` | "striking-distance keywords", "CTR-gap pages", "content decay", "cannibalization", GSC/GA4 analysis |
| **SEO-08** competitor-authority | `skills/competitor-authority/SKILL.md` | "competitor authority", "keyword volume + KD", "backlink gap", "content gap", "AI-visibility cross-check" |

### AEO (skills/)

| Sub-skill | SKILL.md path | When to route here |
|---|---|---|
| **AEO-01** aeo-brand-visibility-analysis | `skills/aeo-brand-visibility-analysis/SKILL.md` | "AEO audit", "AI visibility report", "share of voice in AI answers", "how does my brand show up in ChatGPT/Perplexity/Gemini" |
| **AEO-02** aeo-content-recommendations | `skills/aeo-content-recommendations/SKILL.md` | "turn the AEO report into a content roadmap", "page-by-page AEO recommendations", "what content do we need to add or change" |
| **AEO-03** aeo-social-listening | `skills/aeo-social-listening/SKILL.md` | "find Reddit posts about us this week", "social-listening report", "weekly community-engagement opportunities" |

## The full workshop chain (when the user wants the whole pass)

If the user asks for "the whole thing", "full SEO+AEO audit", "run the workshop", or anything implying multi-skill execution, follow this chain in order:

1. **Understand** - read `company docs/` (ICP, brand voice, product, marketing). Every sub-skill depends on these for voice and audience consistency.
2. **Measure** - AEO-01 (AI visibility baseline) + SEO-01 (technical audit) + SEO-07 (GSC/GA4 reports) + SEO-08 (competitor authority).
3. **Plan** - AEO-02 (turns AEO scorecard into recommendations) + SEO-05 (single planner: clusters all signals into briefs).
4. **Ship** - SEO-02 (writes the article from a SEO-05 brief) → SEO-04 (schema) → SEO-03 (on-page polish for existing pages) → SEO-06 (internal links).
5. **Monitor** - AEO-03 (weekly social sweep) + SEO-07 decay watch + AEO-01 re-baseline next quarter.


## Additional routes

- For an answer audit that separates mentions, citations and recommendations, use `skills/openaeo/SKILL.md`.
- For an existing score file, use `skills/aeo-brand-presence-dashboard/SKILL.md` or `skills/aeo-llm-brand-dashboard/SKILL.md`.
- For the complete campaign, use `skills/run-seo-aeo-campaign/SKILL.md`. Check the inputs, provider costs and intended outputs first.
