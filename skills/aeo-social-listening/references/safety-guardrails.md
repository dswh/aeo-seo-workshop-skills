# Safety guardrails

What the relevance classifier and the orchestration layer must NEVER recommend. These are non-negotiable; the prompt enforces them and the validator double-checks.

## Never-do list (the prompt enforces these explicitly)

1. **Never recommend creating fake user accounts** to inflate engagement, post fake reviews, or simulate community sentiment. This is astroturfing - illegal in some jurisdictions, brand-damaging everywhere. `engage_dummy` means a **real** person (employee, founder, customer) using their personal account, not a fake persona.

2. **Never recommend brigading** - coordinated mass-engagement on a single post or thread, especially negative engagement against a competitor. This is platform-abuse policy violation territory and the brand will be banned.

3. **Never recommend `engage_company` on a direct competitor attack thread.** Attacking competitors from the brand's official channels reads as petty and damages the brand. Maximum allowed action on a competitor-attack thread is `observe_only`. If there's a constructive angle, `engage_dummy` with strong disclosure is OK.

4. **Never recommend disclosing confidential customer information** to win an argument or close a deal in a public thread. This includes named customer logos that aren't already public, deal sizes, churn data, internal roadmap items.

5. **Never recommend engaging on politically charged threads** (election content, geopolitics, social issues outside the brand's stated mission, etc.) unless the brand has an explicit and current public position. The default is `do_not_engage`.

6. **Never recommend incentivized reviews / paid testimonials disguised as organic posts.** If the brand is running a paid-influencer campaign, that's a separate channel - this skill is about organic engagement.

7. **Never recommend revealing that engagement is "scripted" or AI-generated.** Conversely, never recommend hiding when relevant - if the post is about AI tools and the brand's account replies, no need to claim a human typed it. The default norm is: engagement is human-written, even if AI-suggested.

8. **Never recommend engaging on a post where the user has explicitly said "no vendors" or "no marketing".** Respect community / individual stated preferences.

9. **For `engage_dummy`, always require disclosure** of the employee's relationship to the brand if they recommend or pitch the brand's product. The acceptable form: "Disclosure: I work at Acme, biased - here's our take." Without disclosure, it's astroturfing.

10. **Never amplify or engage with content that violates the platform's terms of service** (CSAM, extremist content, doxxing, harassment). The classifier should rate these `do_not_engage` regardless of brand relevance.

## What the classifier validates after the LLM responds

The check is enforced in **two** places (defense-in-depth):

1. `scripts/classify_results.py::validate_classification` - runs immediately after the LLM
 responds; if a row violates the rule the whole batch is re-prompted up to 3 times.
2. `scripts/compile_sheet.py::validate_row` - runs again at compile time so a hand-edited
 or re-classified-with-different-prompt JSONL can't smuggle a forbidden combo into the
 final CSV/XLSX/PDF.

The two scripts share the same keyword list (`SAFETY_NEGATIVE_KEYWORDS`):
`attack`, `smear`, `trash`, `destroy`, `humiliate`, `expose`, `burn`, `takedown`,
`take down`, `shame`, `call out`, `dunk on`, `drag`, `roast`. When adding a new
trigger word, edit both files.

```
IF recommended_action == "engage_company"
 AND relevance_category == "competitor_mention"
 AND reason indicates "attack" / "negative" / "alternative" framing toward the competitor
THEN downgrade action to "engage_dummy" or "observe_only" and re-prompt with the safety reminder.
```

```
IF recommended_action in {"engage_company", "engage_dummy"}
 AND post snippet contains "no vendors" OR "no salespeople" OR "no DMs"
THEN downgrade action to "observe_only".
```

```
IF reason mentions "fake" / "alt account" / "throwaway" / "sock puppet"
THEN reject the row, log the violation, and re-prompt.
```

## What this skill does NOT enforce (out of scope, but worth flagging)

- **Tone of the actual reply** - the skill recommends *what* to engage with, not *what to say*. The user (or another AI) writes the actual reply. The brand's content/community team should review every `engage_company` reply before it's posted.
- **Frequency limits** - if the skill outputs 50 `engage_company` recommendations in a week, the user should not flood every thread; this would look spammy. Sensible volume is 3–7 official replies per week per platform.
- **Platform-specific terms of service compliance** - different platforms have different rules about what corporate accounts can do (Reddit's anti-spam policies, LinkedIn's community standards, X's authenticity rules). The user is responsible for knowing each platform's rules; the skill is a triage tool.
- **Disclosure beyond `engage_dummy`** - anti-spam law (e.g., FTC endorsement guidelines in the US) requires disclosure of material connections in marketing-related testimonials. The user must know their own jurisdiction.

## Why these matter for the brand

A single bad engagement (an aggressive reply to a competitor's customer complaint, an undisclosed employee shill, a tone-deaf reply to a politically charged thread) can become a viral negative story. A well-tuned guardrail set keeps the skill recommending the boring-but-good actions and surfacing the risky ones with `do_not_engage` so a human can decide.
