# Relevance categories

The 13 enum values for `relevance_category`. The classifier picks exactly one per result (most actionable wins when multiple fit).

| Enum | When it applies | Default action |
|---|---|---|
| `brand_mention_positive` | Someone said something nice about the brand (review, recommendation, "I've been using X and it's great"). | `amplify_company` (like / repost from official) |
| `brand_mention_negative` | Complaint, bug report, criticism, churn announcement that names the brand. | `engage_company` (acknowledge, respond, take it offline) |
| `brand_mention_neutral` | Brand named in passing - listed alongside competitors, included in a roundup, mentioned in a comparison without strong sentiment. | `engage_company` if the listing is wrong / incomplete; `observe_only` if accurate |
| `customer_question` | An existing or prospective customer is asking a question that the brand can directly answer ("how do I do X in Acme", "does Acme support Y", "Acme vs Pendo for our use case"). | `engage_company` (helpful, brief, link to docs / pricing if appropriate) |
| `category_question` | Someone asking about the broader category without naming a specific tool ("what's the best in-app feedback tool for B2B SaaS"). | `engage_dummy` if the brand has a personal voice (founder, employee) ready; `engage_company` only if the question is the brand's core value prop. |
| `competitor_mention` | Discussion of a named competitor (no specific question; just talking about them). Includes "alternatives to X" threads - these are the highest-leverage subset. | `observe_only` for general discussion; `engage_dummy` for "alternatives to X" with a soft mention; **never** `engage_company` for a direct attack - see [`safety-guardrails.md`](safety-guardrails.md). |
| `pitch_opportunity` | Someone explicitly asking for solutions in the brand's space, fits ICP, has stated unmet need. The most direct sales opportunity but easy to over-classify. | `engage_company` if the audience clearly wants vendor responses (e.g., r/SaaS); `engage_dummy` if the audience is anti-vendor (e.g., niche subreddits where corporate accounts are unwelcome). |
| `thought_leadership` | High-engagement discussion in the brand's expertise area where the brand can establish credibility (industry trend, methodology debate, war story). | `engage_dummy` (a personal voice from the brand's expert lands better than corporate); `engage_company` only if the brand has a known thought-leadership account. |
| `social_post_idea` | Viral post / meme / hot take that the brand could ride or recreate as their own content (not engage with directly - use as inspiration). | `observe_only` (this is content fuel, not an engagement) |
| `community_meme` | Humor / culture moment in the brand's community (not always relevant; sometimes worth a quick like / retweet to show the brand "gets it"). | `amplify_company` if light + on-brand; `observe_only` otherwise |
| `industry_news` | Industry news, funding announcement, M&A, product launch from a player in the brand's space. | `amplify_company` if neutral / positive industry news; `engage_dummy` for hot takes; `do_not_engage` for sensitive / controversial news. |
| `partnership_opportunity` | A potential partner, complementary product, or influencer that the brand could collaborate with. | `observe_only` (route to BD / partnerships team - engagement is a separate workflow) |
| `irrelevant` | Off-topic noise, name collision, real-estate listing, the post mentions the brand's term in an unrelated context. | n/a - these rows are dropped from the CSV regardless of score |

## How to pick one when multiple fit

Priority order (most actionable → least):

1. `pitch_opportunity` - explicit unmet need, ICP fit, ready buyer
2. `customer_question` - direct question about the brand
3. `brand_mention_negative` - risk to reputation, must respond
4. `brand_mention_positive` - easy win, amplify
5. `competitor_mention` - opportunity, but tread carefully
6. `category_question` - broader; pick this over thought_leadership if a specific question is being asked
7. `thought_leadership` - value-add, slower payoff
8. `partnership_opportunity` - pass to BD, not weekly engagement
9. `social_post_idea` - content fuel, not engagement
10. `community_meme` - easy amplify if on-brand
11. `industry_news` - one-shot relevance
12. `brand_mention_neutral` - usually observe
13. `irrelevant` - drop

## Common misclassifications to prevent

- **"alternatives to [competitor]" tagged as `competitor_mention` instead of `pitch_opportunity`** - these are explicit asks for solutions in the space; the post-author is in-market. Tag as `pitch_opportunity`.
- **`pitch_opportunity` for every post that vaguely mentions a problem** - too broad. The post must include explicit unmet need + ICP fit signal (team size, industry, role, budget hint).
- **`thought_leadership` everywhere** - convenient catch-all when the classifier doesn't know what else to pick. The bar should be: there's a debate/discussion the brand has a credible take on, not just any content the brand could comment on.
- **`brand_mention_*` when the brand name is a generic word** - many brands have names that overlap with English nouns ("Notion", "Linear", "Stripe"). Watch for false positives via title + snippet context.
