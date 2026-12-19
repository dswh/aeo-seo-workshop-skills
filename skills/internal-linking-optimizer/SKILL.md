---
name: internal-linking-optimizer
description: "Use when the user wants to improve internal link structure across a site - fix orphan pages, distribute link equity, wire up pillar/cluster relationships, or audit existing internal links. Triggers on requests like \"improve internal linking\", \"find orphan pages\", \"where should I link to from X\", \"wire up pillar pages\", \"internal link audit\". Crawls a sitemap or URL list, builds a link graph, identifies orphans and weak hubs, and suggests specific links with anchor text."
---

# Internal Linking Optimizer

Internal links control how authority flows through a site and how Google understands page relationships. This skill maps the existing graph, finds gaps, and produces a concrete list of links to add - with anchor text and where to place them.

## When to use

- After publishing a new pillar or cluster (typically planned via `content-planner` and shipped via `content-creator`) to wire up the structure
- During a quarterly content-health review
- When `technical-seo-audit` flags orphan pages or weak hubs
- When the user is migrating a site or restructuring URLs and wants a fresh link plan

## Inputs

Required (one of):
- **Sitemap URL** (e.g., `https://example.com/sitemap.xml`) - preferred; full-site coverage
- **List of URLs** (one per line in a `urls.txt` file) - for partial-site or selective audits

Optional:
- **Brand / product context** - read any brand or product documentation available in the workspace to pick anchor text aligned with strategic positioning. If none is loaded, the crawl itself surfaces enough brand signal from page titles and content to make sensible anchor recommendations.
- **Existing cluster plan** from `content-planner/output/clusters.json` - to wire pillars and supporting cluster articles together
- **Crawl depth limit** (default 100 pages; raise carefully)

**Always crawl fresh.** Re-fetch every page on each run - link graphs change every time content ships. Never reason from a previous session's `crawl.json`.

## Steps

1. **Crawl the site** to extract every page's content and existing internal links:

 ```bash
 python scripts/crawl_sitemap.py <sitemap_url> --limit 100 --out crawl.json
 # OR
 python scripts/crawl_sitemap.py --urls urls.txt --out crawl.json
 ```

 Output: per-URL title, H1, body text (first 5,000 chars), existing internal links with anchor texts.

2. **Build the link graph**:

 ```bash
 python scripts/link_graph.py crawl.json --out graph.json
 ```

 Output:
 - `nodes` - every URL with: inbound link count, outbound link count, depth from homepage
 - `orphans` - URLs with zero inbound internal links (excluding homepage)
 - `weak_hubs` - URLs with high content depth but few outbound contextual links
 - `over_linked` - URLs receiving disproportionate inbound links (often a navigation-only artifact)

3. **Suggest internal links** semantically:

 ```bash
 python scripts/suggest_links.py crawl.json --pairs 50 --out suggestions.json
 ```

 The script computes term-overlap similarity between pages and outputs candidate `(source, target, suggested_anchor, evidence)` tuples. The model refines these - not every high-similarity pair is a good link.

4. **Refine the suggestions** by reading `suggestions.json`. For each candidate:
 - Does the link belong contextually (does the source page actually mention the topic of the target)?
 - Is the anchor text descriptive and natural? (Avoid "click here", over-optimized exact-match anchors, or anchors that don't read fluently.)
 - Where on the source page should the link go? (Pull a specific paragraph or section name.)
 - Is the link bidirectional or one-way? (Pillars receive many up-links; cluster-to-cluster links are usually one-way.)

5. **If `clusters.json` is provided**, build pillar-cluster wiring:
 - Every cluster article in a topic group → links up to the pillar (anchor: pillar's primary topic)
 - Pillar → links down to every supporting cluster article in the body (anchor: cluster head term)
 - Adjacent clusters in the same pillar → can link sideways where genuinely helpful

6. **Audit anchor text patterns** for risks:
 - Over-optimized exact-match (every link to `/blog/forecast` says "sales forecast accuracy")
 - "Click here" / "read more" / "this article" - descriptive replacements needed
 - Brand-only anchors when the linked page is a category, not a brand asset

7. **Write the linking plan** using the template below.

## Output format

ALWAYS use this exact template:

```markdown
# Internal Linking Plan - [Domain]

**Pages crawled:** N · **Existing internal links:** N · **Created:** YYYY-MM-DD

## 1. Link graph summary

- **Total pages:** N
- **Orphans (0 inbound):** N - see Section 2
- **Weak hubs (long pages with <3 contextual outbound links):** N
- **Average inbound links per page:** N
- **Average depth from homepage:** N (target: ≤ 3 for important pages)

## 2. Orphan pages - fix first

Pages no other page links to. They will not rank.

| URL | Page type | Suggested inbound links (source → anchor) |
|---|---|---|
| /blog/x | Blog post | /blog/related-1 → "specific anchor"; /blog/related-2 → "anchor" |
| ... | ... | ... |

## 3. Weak hubs - add outbound contextual links

Long pages that aren't sending readers anywhere.

| URL | Word count | Existing outbound | Suggested additions |
|---|---|---|---|
| /blog/pillar-1 | 3,200 | 2 | Add 6: → /blog/cluster-1 (anchor "X"), → /blog/cluster-2 (anchor "Y"), ... |

## 4. Pillar-cluster wiring (if cluster data provided)

For each pillar, list the up-links and down-links to add.

### Pillar: /blog/revenue-operations

**Up-links to add (cluster → pillar):**
| Source | Anchor text | Where on the source |
|---|---|---|
| /blog/revops-tools | "revenue operations" | First mention in intro paragraph |
| /blog/what-is-revops | "RevOps platform" | "How modern teams use it" section |

**Down-links to add (pillar → cluster):**
| Target | Anchor text | Where on the source |
|---|---|---|
| /blog/revops-tools | "the best RevOps automation tools" | "Tooling" H2 section |
| /blog/what-is-revops | "what RevOps is" | First section, line 2 |

## 5. New contextual links (semantic suggestions)

Top N suggestions outside pillar-cluster wiring. Each has a source, target, anchor, and reason.

| # | Source → Target | Anchor | Why |
|---|---|---|---|
| 1 | /blog/forecast-accuracy → /product/forecast | "Acme's forecasting module" | Source mentions "tools that automate this" in §3 |
| 2 | /customers/notion → /blog/forecast-accuracy | "5% forecast variance" | Customer story references the metric |
| ... | ... | ... | ... |

## 6. Anchor text health audit

Flagged patterns:

- **Over-optimized exact-match** - `/blog/x` is targeted by 12 links all using "exact keyword". Diversify to natural variants.
- **Generic anchors** - `/blog/y` has 6 inbound links with anchor "click here" or "read more". Rewrite for descriptiveness.
- **Brand-only on category** - `/category/forecasting` has all-brand anchors; mix in topic anchors.

## 7. Internal links to remove

| Link | Source → Target | Why |
|---|---|---|
| /blog/x → /blog/old-2022 | Target returns 404 | Remove or 301 |
| /blog/x → /pricing | Anchor "click here" + 7 other links to same target | Demote the redundant link or fix anchor |

## 8. Implementation order

1. **This week:** Fix orphan pages (Section 2) - biggest immediate impact
2. **Next:** Wire pillar-cluster links (Section 4) - strategic structure
3. **Sprint:** Add contextual semantic links (Section 5) and clean up anchor text (Section 6)
4. **Ongoing:** When publishing new content, add 3–5 contextual links inbound during the week of launch

## Appendix - data

- `crawl.json` - full page-by-page data
- `graph.json` - link graph with metrics
- `suggestions.json` - raw semantic suggestions
```

## Anchor text rules

When generating anchor text, follow these rules:

- **Be specific and descriptive.** "How to forecast accurately" beats "this guide".
- **Vary the phrasing across links to the same target.** If `/blog/forecast-accuracy` is linked from 10 places, you should see 8–10 different anchors, not the same "sales forecast accuracy" repeated.
- **Use natural language fragments**, not just keywords. Anchor that reads like a phrase in a sentence will outperform a stuffed exact-match.
- **Mix exact-match, partial-match, and branded.** A healthy distribution looks roughly: 30–40% partial match, 20% exact match, 20% branded, 20% generic-but-descriptive ("the playbook we use").
- **Never use "click here" / "read more" / "learn more"** as the *only* anchor text for a contextual link. They're fine for nav buttons, not for body links.

## Output guarantees

- Every suggestion has a source page, a target page (both real, both 200), an anchor, and a *placement reason* (the section or paragraph where it makes sense).
- Orphans are listed exhaustively; pillar-cluster wiring is exhaustive within the provided cluster data.
- The plan never recommends linking to a 404 or a redirect - the crawler verifies status.
- The plan respects the brand voice: anchor text aligns with any brand style rules available in the workspace.

## References

- `references/anchor-text-rules.md` - full anchor text best practices with examples
- `references/link-equity-101.md` - primer on how internal linking distributes authority
- `examples/sample-plan.md` - a complete sample plan
