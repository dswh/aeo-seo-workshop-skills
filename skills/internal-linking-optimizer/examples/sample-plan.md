# Internal Linking Plan - example.com

**Pages crawled:** 124 · **Existing internal links:** 1,820 · **Created:** 2026-04-27

## 1. Link graph summary

- **Total pages:** 124
- **Orphans (0 inbound):** 8
- **Weak hubs (long pages with <3 contextual outbound links):** 5
- **Average inbound links per page:** 14.7
- **Average depth from homepage:** 2.8 (target: ≤ 3)

The site is reasonably connected, but eight blog posts and product pages have zero inbound links - they cannot rank in their current state. The pillar pages have decent inbound but aren't linking out enough; their authority is "stuck" instead of flowing to the cluster articles that need it.

## 2. Orphan pages - fix first

| URL | Page type | Suggested inbound links (source → anchor) |
|---|---|---|
| /blog/weighted-forecast | Blog post | /blog/forecast-accuracy → "weighted forecast formula"; /blog/revops-tools → "weighted forecasting" |
| /blog/pipeline-coverage | Blog post | /blog/forecast-accuracy → "healthy pipeline coverage ratio"; /blog/revops-metrics → "pipeline coverage" |
| /customers/linear | Customer story | /blog/forecast-accuracy → "Linear's RevOps team cut variance to 4%"; /blog/data-warehouse-crm → "see how Linear connects their warehouse" |
| /product/copilot | Product page | /blog/revops-tools → "Acme's Copilot for sales managers"; /pricing → reference Copilot tier |
| /blog/territory-planning | Blog post | /blog/quota-attainment → "territory design"; /blog/revops-metrics → "territory health" |
| /blog/sales-cycle-length | Blog post | /blog/forecast-accuracy → "sales cycle length" (when discussing inputs); /blog/quota-attainment → "average cycle benchmarks" |
| /resources/revops-template | Lead magnet | /blog/revops-tools → "free RevOps audit template"; /blog/what-is-revops → "RevOps starter template" |
| /authors/maya-patel | Author page | /blog/forecast-accuracy → byline; every Maya post should link author name |

## 3. Weak hubs - add outbound contextual links

| URL | Word count | Existing outbound | Suggested additions |
|---|---|---|---|
| /blog/what-is-revops | 2,800 | 1 | Add 6: → /blog/revops-tools (anchor "RevOps automation tools"), → /blog/revops-metrics ("KPIs to measure"), → /product/forecast ("Acme's forecasting module"), → /customers/notion ("Notion's RevOps story"), → /blog/forecast-accuracy ("forecast accuracy"), → /resources/revops-template ("RevOps starter template") |
| /blog/revops-tools | 2,400 | 2 | Add 6: → /product/forecast, → /product/copilot, → /blog/forecast-accuracy ("if forecast accuracy is your bottleneck"), → /blog/pipeline-coverage, → /customers/notion, → /pricing ("see Acme's pricing") |
| /pricing | 1,800 | 0 | Add 4: → /product/forecast, → /product/copilot, → /product/pipeline-sync, → /customers (gallery) |
| /blog/quota-attainment | 1,900 | 1 | Add 5: → /blog/territory-planning, → /blog/revops-metrics, → /blog/sales-cycle-length, → /product/forecast, → /customers/ramp |
| /resources/revops-template | 1,600 | 0 | Add 3: → /blog/what-is-revops ("learn the basics first"), → /blog/revops-tools ("see the tools that automate this"), → /pricing |

## 4. Pillar-cluster wiring

### Pillar: /blog/what-is-revops

**Up-links to add (cluster → pillar):**
| Source | Anchor text | Where on the source |
|---|---|---|
| /blog/revops-tools | "What is RevOps?" | First mention in intro paragraph (replace existing generic phrase) |
| /blog/revops-metrics | "RevOps fundamentals" | Section "Why these metrics matter" |
| /blog/quota-attainment | "the role of RevOps" | First mention of "RevOps" in body |
| /blog/forecast-accuracy | "what RevOps owns" | First mention of "RevOps" in body |

**Down-links to add (pillar → cluster):**
| Target | Anchor text | Where on the source |
|---|---|---|
| /blog/revops-tools | "the best RevOps automation tools" | "Tooling" H2 section |
| /blog/revops-metrics | "the KPIs that matter most" | "Measuring success" H2 |
| /blog/forecast-accuracy | "forecast accuracy" | First mention in "Common challenges" |
| /resources/revops-template | "free starter template" | Conclusion CTA |

### Pillar: /blog/forecast-accuracy

**Up-links to add:**
| Source | Anchor text | Where |
|---|---|---|
| /blog/weighted-forecast | "improving forecast accuracy" | Intro |
| /blog/pipeline-coverage | "forecast accuracy depends on coverage too" | Section "How coverage affects forecast" |
| /blog/sales-cycle-length | "forecast accuracy" | Section on inputs |

**Down-links to add:**
| Target | Anchor text | Where |
|---|---|---|
| /blog/weighted-forecast | "weighted forecast formula" | Section "Calculating accuracy" |
| /blog/pipeline-coverage | "pipeline coverage ratio" | Section on inputs |
| /customers/notion | "Notion's RevOps team cut variance to 4%" | Section "Real-world results" |

## 5. New contextual links (semantic suggestions, top 10)

| # | Source → Target | Anchor | Why |
|---|---|---|---|
| 1 | /blog/data-warehouse-crm → /product/pipeline-sync | "Pipeline Sync, our two-way connector" | Source mentions warehouse-CRM sync extensively |
| 2 | /blog/revops-metrics → /blog/forecast-accuracy | "the 5% rule for forecast accuracy" | Source's "Forecasting" KPI section |
| 3 | /customers/notion → /blog/forecast-accuracy | "5% forecast variance" | Customer quote references the metric |
| 4 | /customers/ramp → /blog/data-warehouse-crm | "warehouse-CRM sync" | Story mentions Ramp's data architecture |
| 5 | /blog/forecast-accuracy → /product/forecast | "Acme's forecasting module" | Source mentions automation tooling |
| 6 | /blog/pipeline-coverage → /blog/quota-attainment | "quota attainment" | Source discusses target-setting |
| 7 | /blog/revops-tools → /pricing | "see Acme's pricing" | Source includes Acme as #11; missing a CTA |
| 8 | /blog/quota-attainment → /blog/territory-planning | "territory design choices" | Section on quota distribution |
| 9 | /blog/sales-cycle-length → /blog/forecast-accuracy | "forecast accuracy depends on cycle data" | Source mentions cycle as a forecast input |
| 10 | /about → /authors/maya-patel | "Maya Patel" | Maya is mentioned but not linked |

## 6. Anchor text health audit

- **Over-optimized exact-match:** /blog/forecast-accuracy is targeted by 12 links, 8 with anchor "sales forecast accuracy" (67% concentration). Diversify: rewrite 3 of those to "improving forecast accuracy", "the forecast accuracy playbook", "forecast variance basics".
- **Generic anchors:** /pricing receives 6 inbound links with anchor "click here" or "this page". Rewrite the 4 worst-performing source pages first.
- **Brand-only on category:** /blog/revops-tools receives 9 inbound anchors all reading "Acme blog" or "Acme tools roundup". Mix in topic anchors: "the RevOps tools comparison", "RevOps automation tools".

## 7. Internal links to remove

| Source → Target | Reason |
|---|---|
| /blog/old-pipeline-2022 → /blog/pipeline-coverage | Source URL returns 404; remove the page or 301 it; the link itself can stay if 301'd |
| /blog/forecast-accuracy → /blog/old-2024-survey | Target is being sunset (see decay report); replace with → /resources/revops-template |
| /blog/revops-tools → /blog/quota-attainment (×3) | Three identical links to the same target on one page; keep the first contextual one, remove the other two |

## 8. Implementation order

1. **This week:** Fix the 8 orphans (Section 2). 1 day of editorial work, biggest immediate impact.
2. **This sprint:** Wire pillar-cluster links (Section 4). Adds the strategic structure for the topic plan.
3. **Next sprint:** Add the top 10 semantic links (Section 5) and clean up anchor concentration on /blog/forecast-accuracy.
4. **Ongoing:** Every new article gets 3–5 contextual inbound links during launch week. Add this as a checklist item to the editorial process.

## Appendix - data

- `crawl.json` - 124 pages crawled
- `graph.json` - link graph (1,820 internal links across 124 nodes; 8 orphans, 5 weak hubs, 1 over-optimized target)
- `suggestions.json` - top 50 semantic candidates (top 10 promoted to Section 5)
