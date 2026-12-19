# Clustering Rules

The `cluster.py` script uses token overlap as a starter. You - the model - should validate clusters using these rules.

## The "same page" test

**Two keywords belong in the same cluster if you would write the same page to satisfy both.**

If you'd write a different page for each, they're different clusters even if the words look similar.

Examples:
- "what is revops" + "revops definition" + "revops meaning" → **same cluster** (all served by one definitional page)
- "revops tools" + "revops software" → **same cluster** (one listicle covers both)
- "revops tools" + "revops tools for startups" → **different clusters** (the second wants a startup-specific filter)
- "best revops tools" + "revops tools comparison" → **same cluster** (commercial-investigation listicle)
- "revops tools" + "revops platform pricing" → **different clusters** (commercial vs transactional intent)

## Three signals to confirm

After token overlap, check:

1. **Same intent.** Informational and commercial-investigation keywords almost never belong in the same cluster, even when stems overlap heavily.
2. **Same dominant page type in the SERP.** If one keyword's top 3 are all blog posts and another's are all product pages, different clusters.
3. **Same audience.** "Revops for startups" and "revops for enterprise" share stems but require different angles - separate clusters.

## What NOT to cluster

- **Don't cluster a head term with all of its long-tails** if the long-tails want different sub-pages. Example:
 - Head: "revops"
 - Long-tail: "revops salary" - different cluster (career content)
 - Long-tail: "revops vs salesops" - different cluster (comparison content)
- **Don't cluster across query languages** ("revops" + "RevOps") - these will collapse on stem, but be aware of casing in raw output.
- **Don't cluster brand-vs-brand pages with category pages.** "Clari vs Acme" needs a dedicated comparison page; don't fold it into a "best revops tools" listicle (though they can cross-link).

## Pillar vs cluster vs supporting

After clustering, classify each cluster:

- **Pillar** - broad, high-volume, evergreen, central to your topic authority. Hosts a comprehensive guide that all related articles link up to. Usually 3–5 per topic area.
- **Cluster article** - focused supporting topic. One article, one cluster, one target query.
- **Supporting query** - a long-tail that the cluster article should *also* satisfy with a section, not its own page.

Rule of thumb:
- Pillar: 2,500–4,000 words, evergreen, links from everywhere
- Cluster article: 1,200–2,400 words, links up to its pillar
- Supporting query: a paragraph or H3 inside the cluster article

## Cluster size sanity

- A cluster with **1 member** is fine - sometimes a unique long-tail is its own cluster
- A cluster with **2–8 members** is the sweet spot - head term + supporting queries
- A cluster with **20+ members** usually means the threshold is too low or the cluster spans multiple intents - split it
- A cluster with members across **2+ intents** must be split - never merge informational with transactional

## Cannibalization check

Before finalizing a cluster as "new content", check:

- Do you already have a page targeting this head term?
- If yes, run `on-page-optimizer` on that page instead of writing new content
- If you have multiple pages already targeting this cluster, you have cannibalization - pick the canonical URL (usually the one with more backlinks or stronger commercial intent), 301 the others into it, and run `on-page-optimizer` on the survivor.

## Output formatting

For the final plan:

- **Head term** - the shortest, most-searched member (usually the head of the long-tails)
- **Supporting variants** - top 3–6 members, ordered by autocomplete depth or PAA presence
- **Intent** - single label (informational / commercial / transactional / navigational)
- **Suggested format** - guide / listicle / comparison / hub / definition / how-to
- **Suggested length** - based on top-3 SERP word counts, ±10–15%
