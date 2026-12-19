---
name: content-creator
description: "writes the actual SEO + AEO optimized article from a topic brief. Two run modes - (A) take a brief produced by SEO-05 content-planner, or (B) take a free-form topic from the user; if the topic is vague, ask 3-5 clarifying questions on stdin, then render a brief in the same shape SEO-05 produces. Always grounds the article in the company docs (ICP for audience, brand doc for voice and things-to-avoid). Pre-flight step grounds the article in the live company website when a URL is available - fetches the homepage, an existing blog post, the about/product pages and any FAQ page, extracts voice samples, on-site image URLs, customer quotes, existing FAQ patterns, and internal-link target URLs, then injects them as ground truth for the writer. The writer also autonomously authors 5–8 high-quality FAQ Q/A pairs even when the brief lists fewer. Reuses local company assets first (logos, screenshots, product photos), falls back to free-licensed web images (Pexels / Unsplash). Output is shippable markdown with frontmatter (title, meta, slug, target_keyword, schema hint). Triggers on \"write the article\", \"draft this post\", \"create content on X\", \"turn this brief into a blog post\"."
---

# SEO Content Creator

The actual writer. Reads a topic brief (from SEO-05 or from `clarify_topic.py`) plus the company docs, and produces a publish-ready markdown article with frontmatter, a substantive body, an autonomously-authored 5–8 question FAQ section, and a schema skeleton SEO-04 can validate in one pass.

## Two run modes

### Mode A - from a SEO-05 brief (preferred)

```bash
# (SEO-05 has already produced the brief at ../content-planner/output/topics/<slug>.md)
python scripts/discover_assets.py \
 --topic "filter coffee guide" \
 --keywords "filter coffee, brewing, ratio" \
 --assets-dir "../../company assets/" \
 --out output/assets.json

python scripts/find_images.py \
 --queries "filter coffee, hario v60, pour over" \
 --per-query 2 \
 --out output/web_images.json

python scripts/write_article.py \
 --brief "../content-planner/output/topics/filter-coffee-guide.md" \
 --icp-md "../../company docs/01-ICP.md" \
 --brand-md "output/brand_md_augmented.md" \
 --sitemap output/sitemap_urls.json \
 --assets-json output/assets.json \
 --images-json output/web_images.json \
 --out output/articles/filter-coffee-guide.md
```

### Mode B - ad-hoc topic (clarify if vague)

```bash
# Convert a free-form topic into a brief (asks clarifying questions on stdin if vague)
python scripts/clarify_topic.py \
 --topic "instant coffee for offices" \
 --icp-md "../../company docs/01-ICP.md" \
 --brand-md "../../company docs/02-Brand.md" \
 --out output/topics/instant-coffee-for-offices.md

# Then write - same as Mode A from this point.
```

## Step 0 - Pre-flight: ground in the live company website (Claude Code / Codex does this)

Before invoking `write_article.py`, the orchestrating assistant should ground the writer in the brand's actual live website. This step runs entirely inside the assistant's built-in fetch / web tools - no Python needed.

### When to run it

Always, when **any** of the following is available in `company docs/02-Brand.md` or `company docs/03-Product.md`:

- A `website` / `homepage` / `domain` URL.
- A list of key product pages, blog URL, or "about" URL.

Skip the step only if the brand has no public website yet (rare).

### What to fetch

Pick 3–6 representative pages, in this priority order:

1. **Homepage** - primary voice sample, hero copy, top-of-funnel framing.
2. **One existing blog post** on a topic adjacent to the article being written (find via `/blog` or `/resources`). This gives the writer the brand's actual published voice in long-form, which is what we're imitating.
3. **About / story / "why we built this"** page - positioning vocabulary and founder voice.
4. **Product / pricing / features page** - concrete feature names, pricing language, comparison framing.
5. **FAQ / help-centre page** if one exists - existing Q/A patterns the new article should not duplicate.
6. **One customer-story or case-study page** if available - real testimonial quotes the writer can integrate verbatim.

Don't fetch more than 6 pages - the goal is grounding, not a full crawl.

### What to extract from each fetched page

For each page, capture:

- **Voice samples** - 3–5 verbatim sentences that exemplify the brand's tone (NOT marketing platitudes; pick sentences that sound human and specific). Quote them exactly; the writer will pattern-match.
- **On-site image URLs** - full URLs of any imagery on the page that's likely brand-controlled (not stock backgrounds), with the page's own `alt` text.
- **Existing FAQ Q/A** - every `<h2>`/`<h3>` followed by a paragraph that's structurally a Q/A. Capture both question and answer text.
- **Customer / testimonial quotes** - quoted strings attributed to a named customer/role/company. Capture the quote and the attribution exactly.
- **Internal-link target URLs** - relative or absolute URLs the page links to that are likely topically relevant for the new article (skip nav, footer, social).
- **Forbidden patterns** - any marketing adjectives the brand voice clearly avoids (or any it embraces); note them so the writer matches.

### Where to put the observations

Build a single markdown block titled `## Live website observations` with subsections for each of the items above, and **append it to a fresh copy of the brand doc** (do not modify the original `company docs/02-Brand.md`):

1. Read `company docs/02-Brand.md`.
2. Append a section like the one below.
3. Save as `output/brand_md_augmented.md` in the SEO-02 skill directory.
4. Pass that augmented file as `--brand-md` to `write_article.py` (instead of the original).

Example shape to append:

```markdown
## Live website observations

_Auto-collected from <homepage URL> + <N> other pages on <date>._

### Voice samples
- "We don't do dashboards. We do answers." (homepage hero, https://...)
- "The 9am Slack reports your team actually opens." (blog post H1, https://...)
- "Built by ad ops people who got tired of waiting for engineering." (about page, https://...)

### On-site image URLs
- https://example.com/img/dashboard-screenshot-1.png - alt: "Glued unified ad-spend dashboard showing Meta + Google Ads side-by-side"
- https://example.com/img/team-photo.jpg - alt: "The Glued founding team"

### Existing FAQ patterns (DO NOT duplicate; write the next-layer follow-ups)
- Q: How is Glued different from Triple Whale?
  A: <verbatim existing answer>
- Q: Does Glued support TikTok Ads?
  A: <verbatim existing answer>

### Customer / testimonial quotes (use verbatim with attribution)
- "Cut our reporting time from 6 hours a week to 20 minutes." - Aisha Patel, Head of Growth, BrandX (case study)

### Internal-link target URLs (highest-priority anchors for the new article)
- https://example.com/features/meta-ads
- https://example.com/blog/how-we-built-the-mcp-server
- https://example.com/pricing

### Voice notes
- Avoids: "powerful", "seamless", "best-in-class", any "we believe…" framings.
- Embraces: short sentences, contractions, named tools, specific numbers.
```

### Why this matters

The writer prompt explicitly looks for the `## Live website observations` section. When present, it treats it as ground truth, which produces:

- Articles that sound like the brand's *actual* published copy (not generic SaaS prose).
- Real internal links to pages that exist (not invented URLs).
- FAQ blocks that complement the existing on-site FAQ instead of duplicating it.
- Real customer quotes with real attribution, instead of invented examples.

If you skip this step, the writer falls back to baseline `02-Brand.md` only - still works, but the output will be visibly more generic.

## What goes into the article

The writer LLM is given (in one call):
- **The full brief** - single source of truth for what to write.
- **Full ICP doc** - to ground the audience-language deeper than the brief's audience summary.
- **Full brand doc** - for voice, tone, things to avoid. Augmented with `## Live website observations` when Step 0 ran.
- **Sitemap URLs** - every URL on the live site, so internal links resolve to real pages.
- **Local assets** - `matched_assets[]` from `discover_assets.py`. The writer prefers these.
- **Brand assets** - logos / brandmarks (used at most once, in the header).
- **Web images** - Pexels / Unsplash candidates from `find_images.py`. Used only when local assets and on-site images don't cover a section. Attribution rendered inline per license.

Hard rules baked into the writer prompt:

- **TL;DR opening (40–80 words)** - what AI Overviews lift.
- **No marketing-style adjectives** unless the brand voice explicitly allows them.
- **Em-dash rule** - never use ` - ` as a comma replacement.
- **Concrete over abstract** - every claim rides on a number, comparison, worked example, or step-by-step.
- **Enrichment requirements (non-negotiable)** - original framing the SERP top-10 isn't already doing, ≥3 specific data points, ≥1 worked example/scenario, comparison table when topic invites it, step-by-step list when intent is how-to, ≥1 honest "when this doesn't work" caveat. No filler intros.
- **5–8 autonomously-authored FAQ Q/As** - each 40–80 words, standing alone, covering definitional + comparative + procedural + edge-case + commercial flavours; no duplicates of body content or of the brand's existing on-site FAQ.
- **Primary keyword** appears in H1, first 100 words, and one subhead. No stuffing.
- **Internal links** drawn only from `sitemap_urls[]` (or the live observations' internal-link list). Anchor text must be a meaningful noun phrase.
- **Schema skeleton** appended at the end with the FAQPage entries populated (not `REPLACE_ME`) so SEO-04 can validate in one pass.
- **10-point self-review** before output (TL;DR quality, data points, examples, FAQ count + quality, no placeholders, real internal links, schema completeness, no fabricated quotes).

## Required env vars

| Var | Why |
|---|---|
| `ANTHROPIC_API_KEY` *or* `OPENAI_API_KEY` *or* `GEMINI_API_KEY` | Article writing. The script auto-picks (Anthropic → OpenAI → Gemini). |

Optional:

| Var | Effect |
|---|---|
| `PEXELS_API_KEY` | `find_images.py` uses Pexels (free tier, ~200 req/hr) |
| `UNSPLASH_ACCESS_KEY` | `find_images.py` uses Unsplash (free tier, ~50 req/hr) |
| (none of the above) | `find_images.py` emits manual-browse URLs; writer omits web images |

## Hand-off downstream

1. Editor reviews the markdown article in `output/articles/<slug>.md`. The frontmatter has `title`, `meta_description`, `slug`, `target_keyword`, `recommended_schema`, `last_updated`, `estimated_reading_time_min`.
2. Once published:
   - Add the URL to **AEO-02 `output/shipped.csv`** so future AEO baselines exclude already-shipped queries.
   - Run **SEO-04 schema-markup-generator** on the published URL - it picks up the JSON skeleton from the article footer and validates / completes it. Because the writer populates the FAQPage entries, SEO-04 normally validates in one pass.
   - Run **SEO-06 internal-linking-optimizer** (after the next sitemap crawl) to wire the article into the link graph.
   - At the next AEO-01 re-baseline (4–8 weeks), the article should appear in the trend report as a coverage improvement.

## What this skill does NOT do

- It does NOT plan topics. SEO-05 does.
- It does NOT crawl SERPs. SEO-05's `probe_serps.py` does.
- It does NOT publish. The output is markdown + frontmatter; the editor / CMS handles publishing.
- It does NOT generate images itself. It only uses local company assets, on-site image URLs surfaced by Step 0, or fetches free-licensed photos via Pexels / Unsplash.
- It does NOT invent customer quotes, statistics, or studies. Numbers and quotes either come from the brief, the live website observations, or are hedged ranges ("typically 4–6 weeks", "around 15–25%").
