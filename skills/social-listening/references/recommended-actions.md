# Recommended actions

The 5 enum values for `recommended_action`. The classifier picks exactly one per row.

## `engage_company`

**What:** reply, comment, or DM from the brand's **official** account.

**When:**
- Direct customer question or support request mentioning the brand
- Brand mention (positive or negative) where the official voice should respond
- Pitch opportunity in a community where vendor responses are welcome (e.g., r/SaaS, LinkedIn posts)
- Public correction needed (someone said something factually wrong about the brand's product)

**Tone guidance** (this gets surfaced in the `reason` field):
- Brief - 1-3 sentences max
- Helpful first, salesy never
- Link to the brand's docs / page only when it directly answers the question
- For complaints: acknowledge, take responsibility if warranted, offer to take it offline, follow through

## `engage_dummy`

**What:** reply or comment from a **personal / employee** account (NOT a fake persona - a real person who works at or knows the brand).

**When:**
- Category-level discussion where corporate voice would feel salesy
- Adjacent communities where vendor accounts are unwelcome
- Thought-leadership threads where a personal POV lands better than official messaging
- "Alternatives to X" posts where a brand mention would look opportunistic from the official account but natural from an employee

**Disclosure requirement** (enforced by the prompt - see [`safety-guardrails.md`](safety-guardrails.md)):
- The personal account must disclose their relationship to the brand if recommending or pitching the brand's product. "Disclosure: I'm a PM at Acme - biased, but here's what we built for this exact problem…"
- No fake personas, no astroturfing, no incentivized review schemes

## `amplify_company`

**What:** like / share / repost / quote-tweet from the **official** account (no original commentary required).

**When:**
- Third-party praise of the brand
- Aligned thought-leadership content from a customer / partner
- Industry news the brand wants to be associated with
- Memes / culture content that fits the brand's tone

**Why it matters:** low-effort visibility. Costs nothing, signals the brand is paying attention, and the post-author often notices and engages back.

## `observe_only`

**What:** track for trend analysis but don't engage publicly.

**When:**
- Competitor news / activity (intelligence, not engagement)
- Trends to feed into content strategy (use as `social_post_idea` inputs)
- Politically charged threads where engaging risks reputation
- Posts from outside the brand's ICP / market
- Partnership opportunities (route to BD team, not public engagement)

**Why it's not "do nothing":** the row stays in the CSV and the user can review it for context, future-quarter strategy, or to bookmark for later. It's just not a public action this week.

## `do_not_engage`

**What:** actively avoid. Skip even amplification.

**When:**
- Direct competitor attacks where engaging would look opportunistic, defensive, or vindictive
- Brigading / pile-on threads where the brand showing up would be inflammatory
- Off-brand or politically toxic content that has high downside / low upside
- Posts requesting confidential info the brand can't share
- Personal accusations / conflicts where the brand has no business taking sides

**Why this category exists:** without an explicit "do not engage" option, the classifier defaults to `observe_only` for risky content, which buries the risk in a "watch later" pile. Calling it out as `do_not_engage` makes the risk visible to the user.

## How the classifier picks

The classifier walks down this rough ladder per row:

1. Is this risky / off-brand / brigading? → `do_not_engage`
2. Is the brand directly named (positively, negatively, or as a question)? → `engage_company` (with action tone matched to sentiment)
3. Is the post in the brand's territory but not naming the brand, in a community where vendor accounts work? → `engage_company`
4. Is the post in the brand's territory in an anti-vendor community, OR is it pure thought-leadership / category discussion? → `engage_dummy`
5. Is it third-party praise / aligned content / on-brand culture moment? → `amplify_company`
6. Is it useful for tracking but not for action this week? → `observe_only`

## Account safety

- `engage_company` rows still need a human to write the actual reply - the skill recommends, doesn't auto-post.
- `engage_dummy` requires a real employee account; the brand should NOT create fake user accounts to comply.
- Both action types should be logged internally (most companies have a social media policy that requires disclosure or training before employees engage on behalf of the brand).
