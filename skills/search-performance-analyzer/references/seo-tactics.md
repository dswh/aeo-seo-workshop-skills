# SEO tactics this skill encodes

The four reports operationalize patterns repeated across SEO communities. Each section below explains the *why* in case you need to argue for the work or tune the thresholds for your case.

## 1. Striking distance is the highest-ROI move
A keyword at position 8 with 2,400 monthly impressions and 1.2% CTR yields ~29 clicks/month. Move it to position 3 (~7% CTR) and it becomes ~168 clicks/month - a 5× jump from the SAME page. Standard play: rewrite title to start with the query (or its closest natural variant), tighten the meta to a 155-char promise, add the query to H1, add 1–2 internal links from authority pages with the keyword as anchor. Pick **5–10 per cycle, not 50** - quality of the rewrite matters more than count. Movement appears in 2–4 weeks; full stabilization 6–8 weeks.

## 2. Prioritize by revenue, not traffic
A page with 200 clicks and 5% conversion is worth more attention than a page with 2,000 clicks and 0.1% conversion. The decay report sorts by `lost_revenue_estimate` (when GA4 is supplied) for exactly this reason.

## 3. Content decay is a slope, not a cliff
In GSC, decaying URLs show a steady downward slope in clicks over months while impressions stay flat or rise (you're being shown but trusted less). High-revenue pages should be reviewed every ~90 days; informational blogs every 6–12 months. AI engines cite content updated within the last 30 days at materially higher rates - refresh, don't rewrite. Replace outdated stats/examples, fix broken links, re-publish `dateModified`.

## 4. CTR vs position baseline
Comparing actual CTR to expected CTR for a position surfaces title/meta opportunities the rank-tracker mindset misses. Rule-of-thumb baselines:

| Position | Expected CTR |
|---|---|
| 1 | 30% |
| 2 | 16% |
| 3 | 10% |
| 4 | 7% |
| 5 | 5% |
| 6 | 4% |
| 7 | 3% |
| 8 | 2.5% |
| 9 | 2.2% |
| 10 | 2.0% |

A page ranking 5 with 1.8% CTR (vs 5% expected) is a title/meta rewrite job - content is fine, listing isn't earning the click.

## 5. Cannibalization in GSC vs in BigQuery
GSC anonymizes ~46% of query data, which means cannibalization conflicts are partly invisible at the dashboard level. The two patterns this skill detects from the public CSV export are:
- **Rank swap** - two URLs both rank in the top-10 for the same query, often trading positions over time.
- **Device split** - mobile and desktop rank different URLs for the same query (the GSC UI does not cross-reference these dimensions automatically).

For a third pattern (session-level cannibalization, where a single user encounters multiple competing pages from your domain in one journey), you need BigQuery-level GA4 event data. Not in scope for this skill but referenced in `data-sources.md`.

## 6. Backlinks (out of scope here)
Striking-distance work alone often suffices to move from page-2 to page-1. When it doesn't, the blocker is usually domain authority - and the next move is link building. That's what skill 08 (`competitor-authority`) is for.
