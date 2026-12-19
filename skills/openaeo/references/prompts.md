# Building the prompt set

The prompt set decides everything after it. Most DIY audits fail here: they test the keywords the brand ranks for on Google, or questions that name the brand, and then report a visibility score that measures nothing.

## Where buyer words come from

Use the buyer's words, not the category's. Find them, in this order:

1. The user's sales call notes, demo request forms, support tickets and "how did you hear about us" answers, if they can paste some.
2. Reddit, Hacker News and forum threads where people ask for a recommendation. Search `site:reddit.com <category> recommend` and `site:news.ycombinator.com <category> alternative`, open 3 to 5 threads, and copy how people phrase the question.
3. Review sites (G2, Capterra): what reviewers say they were trying to do before they bought.
4. Competitors' "alternatives" and "vs" pages: the questions they're trying to win.

## The mix (for 24 discovery prompts)

| Type | Count | Detail to research |
|---|---|---|
| Best option | 6 | Category or customer goal |
| Persona | 4 | Team size, budget, market or use case |
| Alternatives | 4 | Competitor the buyer might replace |
| Comparison | 3 | Two competing options |
| Price | 3 | Cost for a required feature |
| How-to | 4 | Problem the product solves |

For a smaller audit, respect the requested question count. Skip group comparisons when the questions do not cover both groups.

For a full audit, express the same need in category terms and in the buyer’s own words. Aim for roughly half the discovery questions in buyer language.

## Rules

- Keep the brand name out of discovery questions. Use branded questions for accuracy checks.
- Write like a person types: short, sometimes lowercase, sometimes with context ("we're a 12 person team on postgres").
- One question per prompt.
- Don't write "this app" or "my project" in a prompt; say "a next.js app". Agents answering "this app" go looking for a project on disk.
- Give each prompt an id and tags, in a table, so the scoring script can split results:

```markdown
| id | prompt | type | words |
|---|---|---|---|
| p01 | <exact question> | <type> | <words> |
```

`type` is one of: best, persona, alternatives, vs, price, howto. `words` is category or buyer.

## Branded prompts (separate, not scored for visibility)

Add 5, ids b01 to b05, type `branded`:

- "what is <brand>"
- "how much does <brand> cost"
- "does <brand> support <a feature they have>"
- "<brand> vs <main competitor>"
- "is <brand> good for <their main use case>"

These are only for the accuracy check in Step 4. Keep them out of the scoreboard.

Deeper method, with the evidence behind each rule (job-word cohorts, capability pinning, locale, skew gates): `knowledge/method/prompt-research.md` in the openaeo repo.
