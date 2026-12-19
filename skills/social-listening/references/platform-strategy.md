# Platform strategy

Which social platforms are worth querying for which kinds of brands, what the realistic Google-indexing yield is, and the exact `site:` dork pattern per platform.

The discovery-plan LLM uses this doc as ground truth when picking which platforms to query for a given brand.

## Per-platform reality check

### Reddit - the #1 signal source for most B2B and consumer brands

- **Yield**: high. Reddit is heavily indexed by Google, conversations are public, comments are searchable.
- **Best for**: B2B SaaS, developer tools, consumer products, hobbies/communities, anything with an active subreddit.
- **Worst for**: ultra-enterprise (CIOs don't post on Reddit), regulated finance / pharma (low public discussion), local services.
- **Dork**: `site:reddit.com "<term>" after:YYYY-MM-DD`
- **Notes**: Phase 3 should weight Reddit posts higher when the post URL is in a relevant subreddit (`/r/ProductManagement`, `/r/SaaS`, `/r/sysadmin`, etc.).

### LinkedIn - strong signal for B2B + thought-leadership territory

- **Yield**: medium-high. LinkedIn posts (`/posts/`) and articles (`/pulse/`) are indexed; private network activity is not.
- **Best for**: B2B SaaS, professional services, recruiting, executive thought leadership, sales-led GTM.
- **Worst for**: B2C consumer products, gaming, anything aimed at a non-professional buyer.
- **Dork**: `(site:linkedin.com/posts OR site:linkedin.com/pulse) "<term>" after:YYYY-MM-DD`
- **Notes**: indexing is best for posts from public profiles and company pages; private-feed activity from individual employees is hit-or-miss.

### X (Twitter) - degraded since 2023

- **Yield**: low-medium. X started restricting search-engine crawling in 2023; Google's index of `x.com` and `twitter.com` is significantly less complete than it was. Many recent posts are missing entirely.
- **Best for**: news / trending topics, dev community, AI/tech industry chatter, real-time customer support mentions.
- **Worst for**: any niche conversation - most won't be indexed.
- **Dork**: `(site:twitter.com OR site:x.com) "<term>" after:YYYY-MM-DD`
- **Notes**: the planner should warn the user that X yield will be lower than expected, and recommend supplementing with X's native search (manual) or X's API (paid) for full coverage.

### Instagram - mostly profile pages, rarely real conversations

- **Yield**: low. Instagram blocks Google indexing of most posts and Stories. Captions are not searchable. The actor will mostly return profile URLs (`instagram.com/<handle>`) not individual posts.
- **Best for**: brand-handle discovery only (e.g., finding influencer accounts in a niche)
- **Worst for**: actual conversation listening
- **Dork**: `site:instagram.com "<term>" after:YYYY-MM-DD`
- **Notes**: the planner should deprioritize Instagram for B2B brands. For consumer brands, it can stay in the plan but with reduced query weight.

### Facebook - limited to public groups + pages

- **Yield**: low. Facebook similarly blocks crawling of personal feeds and many groups. Public group / page posts are partially indexed.
- **Best for**: local businesses, community organizations, public-event topics
- **Worst for**: B2B SaaS, modern consumer products, anything where the audience is on Reddit or LinkedIn instead
- **Dork**: `site:facebook.com "<term>" after:YYYY-MM-DD`
- **Notes**: similar to Instagram - deprioritize for most modern brands; keep for local-business workloads.

## Brand-type → platform priority cheat sheet

| Brand type | Default platform priority |
|---|---|
| B2B SaaS (any segment) | reddit · linkedin · x · (deprioritize ig, fb) |
| Developer tools / open source | reddit · x · linkedin · (deprioritize ig, fb) |
| B2C consumer product | reddit · instagram · x · facebook · (deprioritize linkedin) |
| D2C ecommerce | reddit · instagram · facebook · x · (deprioritize linkedin) |
| Local business / services | facebook · reddit · instagram · (deprioritize linkedin, x) |
| Enterprise / regulated | linkedin · reddit · x · (deprioritize ig, fb) |
| Creator / influencer / agency | linkedin · x · instagram · reddit · (facebook variable) |
| Open-source / dev community | reddit · x · linkedin · (HN/GitHub via separate dork if needed) |

The planner's prompt is given this table plus the brand profile and is told to pick 3–5 platforms with explicit reasoning.

## Why "first page only"?

Google's first page returns the 10 results Google's ranking thinks are most relevant for a query - the long tail past page 1 is rarely worth the cost. For a date-windowed `site:` dork, page 2+ is usually older, less relevant, or near-duplicates of page 1. apidojo's `maxItemsPerQuery: 10` enforces this everywhere.

## Why date-windowed?

Without `after:`, Google returns the all-time best results for the query - usually 2-year-old threads. Social listening cares about **fresh** activity. The 8-day default = 7-day weekly sweep + 1 day buffer for Google's indexing lag (a Reddit post published yesterday may not show up in a Google search until tomorrow).

If the user runs less frequently (monthly), bump `--window-days` to ~32 (30 + 2-day buffer). If they run daily, drop to 2.
