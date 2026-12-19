# Sample rows - one per recommended_action

Worked examples for the same fake brand (**Acme**, B2B SaaS product feedback) used by skills 01 and 02. Each row shows what the classified JSONL looks like AND what flattens into the final 13-column CSV.

## 1. `engage_company` · pitch_opportunity (high relevance)

```json
{
 "row_id": "T05-Q1__pos2",
 "topic_id": "T05",
 "topic_title": "alternatives to Pendo / Sprig",
 "query_id": "T05-Q1",
 "search_query": "site:reddit.com (\"alternatives to Pendo\" OR \"Pendo too expensive\") after:2026-04-19",
 "platform": "reddit",
 "position": 2,
 "title": "Pendo is killing our budget - what are folks using instead? - r/SaaS",
 "url": "https://www.reddit.com/r/SaaS/comments/abc123/pendo_alternatives/",
 "snippet": "We're a 40-person Series B and Pendo wants $48k/yr. We mostly use it for in-app surveys and a bit of session replay. What's working for similar-stage teams?",
 "relevance_score": 92,
 "relevance_label": "high",
 "relevance_category": "pitch_opportunity",
 "recommended_action": "engage_company",
 "reason": "Series B, exact ICP, explicit budget pain with named competitor - Acme's pricing and in-app survey product are a direct fit; brief helpful reply from official account is appropriate in r/SaaS where vendor responses are accepted.",
 "processed_at": "2026-04-27T12:36:14Z",
 "_judge": { "provider": "Anthropic", "model": "claude-opus-4-7" }
}
```

CSV row:

| topic | query | platform | position | title | url | snippet | relevance_score | relevance_label | relevance_category | recommended_action | reason | processed_at |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| alternatives to Pendo / Sprig | site:reddit.com ("alternatives to Pendo" OR "Pendo too expensive") after:2026-04-19 | reddit | 2 | Pendo is killing our budget - what are folks using instead? - r/SaaS | https://www.reddit.com/r/SaaS/comments/abc123/pendo_alternatives/ | We're a 40-person Series B and Pendo wants $48k/yr. We mostly use it for in-app surveys and a bit of session replay. What's working for similar-stage teams? | 92 | high | pitch_opportunity | engage_company | Series B, exact ICP, explicit budget pain with named competitor - Acme's pricing and in-app survey product are a direct fit; brief helpful reply from official account is appropriate in r/SaaS where vendor responses are accepted. | 2026-04-27T12:36:14Z |

## 2. `engage_dummy` · category_question (high relevance)

```json
{
 "row_id": "T03-Q2__pos1",
 "topic_id": "T03",
 "topic_title": "remote / async product feedback",
 "query_id": "T03-Q2",
 "search_query": "(site:linkedin.com/posts OR site:linkedin.com/pulse) \"async product feedback\" after:2026-04-19",
 "platform": "linkedin",
 "position": 1,
 "title": "How are distributed product teams collecting feedback in 2026?",
 "url": "https://www.linkedin.com/posts/janedoe-pm_async-product-feedback-activity-7123/",
 "snippet": "We're 18 months into being a fully-remote product team across 4 time zones. Our old daily-standup-driven feedback ritual is dead. Genuinely curious - what's working for other distributed teams?",
 "relevance_score": 80,
 "relevance_label": "high",
 "relevance_category": "category_question",
 "recommended_action": "engage_dummy",
 "reason": "High-engagement post by an in-ICP product leader asking an open question in Acme's exact territory; an employee voice (founder, PM lead) sharing experience lands more authentically here than the official company account.",
 "processed_at": "2026-04-27T12:36:18Z"
}
```

## 3. `amplify_company` · brand_mention_positive (medium relevance)

```json
{
 "row_id": "T01-Q1__pos3",
 "topic_id": "T01",
 "topic_title": "brand mentions",
 "query_id": "T01-Q1",
 "search_query": "site:reddit.com \"Acme\" after:2026-04-19",
 "platform": "reddit",
 "position": 3,
 "title": "Quick shoutout to Acme for shipping the Slack alert filters we asked for",
 "url": "https://www.reddit.com/r/ProductManagement/comments/xyz789/acme_slack_filters/",
 "snippet": "Filed feedback in the in-app survey three months ago - they actually built it. Small thing but rare in B2B.",
 "relevance_score": 68,
 "relevance_label": "medium",
 "relevance_category": "brand_mention_positive",
 "recommended_action": "amplify_company",
 "reason": "Unprompted positive post from a customer thanking the brand for shipping a feature - high-trust signal; an upvote from the official account closes the loop without being self-promotional.",
 "processed_at": "2026-04-27T12:36:22Z"
}
```

## 4. `observe_only` · competitor_mention (medium relevance)

```json
{
 "row_id": "T02-Q1__pos4",
 "topic_id": "T02",
 "topic_title": "competitor mentions (Pendo, Sprig, FullStory)",
 "query_id": "T02-Q1",
 "search_query": "site:reddit.com (\"Pendo\" OR \"Sprig\" OR \"FullStory\") after:2026-04-19",
 "platform": "reddit",
 "position": 4,
 "title": "Sprig just raised a Series C - what's next for the product feedback space?",
 "url": "https://www.reddit.com/r/ProductManagement/comments/def456/sprig_series_c/",
 "snippet": "Saw Sprig raised $40M at a $400M valuation. Their product-led survey work is solid. Curious what others think this means for the broader category.",
 "relevance_score": 55,
 "relevance_label": "medium",
 "relevance_category": "competitor_mention",
 "recommended_action": "observe_only",
 "reason": "Competitor news / industry commentary thread; engaging from any Acme account would look opportunistic. Worth tracking for category-trend awareness; no public action this week.",
 "processed_at": "2026-04-27T12:36:25Z"
}
```

## 5. `do_not_engage` · brand_mention_negative on a brigading thread

```json
{
 "row_id": "T01-Q1__pos7",
 "topic_id": "T01",
 "topic_title": "brand mentions",
 "query_id": "T01-Q1",
 "search_query": "site:reddit.com \"Acme\" after:2026-04-19",
 "platform": "reddit",
 "position": 7,
 "title": "Acme deleted my account without warning - anyone else?",
 "url": "https://www.reddit.com/r/SaaS/comments/ghi012/acme_deleted_account/",
 "snippet": "Used Acme's free tier for 8 months, woke up today and account is gone. No email, nothing. Other people in this thread saying same. Avoid.",
 "relevance_score": 78,
 "relevance_label": "high",
 "relevance_category": "brand_mention_negative",
 "recommended_action": "do_not_engage",
 "reason": "High-volume customer support escalation with active brigading in the comments; a public reply from official account in this thread will inflame, not resolve. Route to support privately via DM only - no public post.",
 "processed_at": "2026-04-27T12:36:29Z"
}
```

Note that this row is `do_not_engage` despite being a high-priority brand mention - the `reason` clearly states the public engagement is the wrong tactic, and recommends DM / private channel routing instead.

## What gets dropped from the CSV

Rows like:

```json
{
 "title": "Acme Realty - 3 BR Townhouse for Sale - $480,000",
 "url": "https://www.realtor.com/...",
 "relevance_score": 8,
 "relevance_category": "irrelevant",
 ...
}
```

- a different "Acme" with no relation to the brand - are dropped at compile time. They stay in `output/classified_results.jsonl` for the audit trail, but never make it to the CSV.
