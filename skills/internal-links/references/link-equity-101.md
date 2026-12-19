# Internal Link Equity - A Quick Primer

Internal linking does two things at once:

1. **Distributes authority** (PageRank-like signals) across the site
2. **Signals topical relationships** to search engines (this page is about X, and these other pages are also about X)

Get the two right and you're punching above your domain authority weight class. Get them wrong and even a strong site under-performs.

## Three principles

### 1. Authority flows from linked-to pages

Every page on your site has some authority (some more than others - your homepage and any pages with strong backlinks have the most). Each internal link passes a fraction of that authority to its target.

Implication: pages with no internal links from *anywhere* on your site receive zero authority and won't rank. Orphans = traffic-zero.

### 2. The link graph mirrors the topic graph

Search engines understand what a page is "about" partly from the pages that link to it and the anchor text used. If 30 pages on your site link to `/blog/forecasting` with anchors like "forecasting", "sales forecasting", "forecast accuracy", that page *is* about forecasting in Google's model.

Implication: link from the right places with the right anchors and search engines learn the page's topic from your site structure alone.

### 3. Depth from homepage matters

Pages that are 4+ clicks from the homepage get crawled less often and rank worse, on average. Pages 1–3 clicks deep get crawled regularly.

Implication: important pages should be reachable in ≤ 3 clicks from the homepage. Use pillar/cluster wiring + nav links to keep depth low.

## The pillar/cluster model

The dominant internal-linking pattern for SEO content sites:

```
 Homepage
 │
 ┌────────┴────────┐
 │ │
 Pillar 1 Pillar 2
 (broad term) (broad term)
 /blog/revops /blog/forecasting
 │ │
 ┌────┼────┐ ┌────┼────┐
 │ │ │ │ │ │
 Cluster Cluster Cluster Cluster
 article article article article
```

- **Every cluster article links UP to its pillar** (with anchor describing the pillar)
- **The pillar links DOWN to every cluster article** in its body
- **Adjacent clusters can link sideways** when contextually useful

Effect:
- Authority flows from the homepage → pillar → clusters
- Clusters reinforce the pillar's topical authority
- Search engines see a tightly themed group

## What "weak hub" means

A page that has strong content (long, informative) but doesn't link out to related pages on the site is a "weak hub". It hoards authority instead of distributing it. Open up these pages with 4–8 contextual outbound links.

## What "over-linked" means

A page receiving disproportionately many inbound links (often a homepage, a generic "About" page, or a sitewide CTA target) doesn't necessarily benefit from more authority - there's diminishing returns. Sometimes those links are nav-only artifacts, not genuine contextual recommendations. Strip the redundant ones if they're cluttering the link graph.

## How many internal links per page?

Rough guidance:

- **Short post (< 1,000 words):** 3–6 internal links
- **Medium (1,000–2,500):** 6–12
- **Long-form / pillar (2,500+):** 10–20

These are body links (contextual). Nav and footer links don't count toward this budget.

## The first-link rule (mostly a myth, with one caveat)

Old wisdom: only the first link to a target on a page passes anchor-text signal.

Modern reality: this is largely no longer true, but it's still a good practice to put the most important contextual link to a target as the first occurrence on the page (with descriptive anchor) - and use plainer or shorter anchors for repeat references.

## When NOT to link

- The link is forced - no natural fit in the surrounding sentence
- The target is a 404, redirect chain, or noindexed page
- The target competes with the source (you're already cannibalizing - don't strengthen the bad pattern)
- The link is just for keyword stuffing (5+ exact-match anchors to the same page in one article)

## When to *remove* links

- Target page no longer exists or has been deindexed
- Target is on a different topic now (the page changed under us)
- The anchor is overoptimized and the link is the lowest-traffic source - easy place to diversify

## Beyond on-page

Internal linking is the layer you control completely. External links (backlinks) require outreach, PR, content gravity. Get internal linking right *first* - it's the foundation that makes external-link gains compound.
