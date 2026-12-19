# Buyer report

- Deliver a single self-contained `report.html` in the audit directory. A buyer should immediately see what happened, which change to approve and what would count as improvement.
- Build from reviewed `results.json`, `brand.json` and saved answers. Preserve original evidence privately. Use a sanitized working copy if answers contain personal details, secret links or credentials. Every embedded answer and captured link will travel with the HTML.
- Use a short `report.json` in that directory to supply judgment. Write it for the buyer. Count only observations in the underlying records. Keep assumptions and unverified claims explicit.

## Example structure

This fictional outline illustrates the format. Replace every example with a finding from the current audit. Omit unsupported sections.

```json
{
  "scope": "Shift scheduling for US fitness studios",
  "engines": ["sample_a", "sample_b"],
  "labels": {"sample_a": "Example A", "sample_b": "Example B"},
  "examples": [
    {"id": "p02", "finding": "One answer linked to Lark’s guide but recommended Finch."}
  ],
  "actions": [
    {
      "action": "Put manager approval beside the shift swap instructions.",
      "why": "The guide leaves a key purchase condition hard to find.",
      "check": "Repeat the question and check whether each answer explains who must approve.",
      "ids": ["p02"]
    }
  ],
  "findings": [
    {"title": "Approval is required", "text": "The product notes confirm that the duty manager decides.", "ids": ["p02"]}
  ],
  "notes": ["Fictional exercise. Two saved answers cover one question."]
}
```

## Editorial choices

- Use one line for the scope. Identify the buyer, category and market. Keep each finding to one short sentence when possible.
- Select comparable discovery engines explicitly when coverage varies. Use their exact IDs. The main score uses only question IDs common to the selection. Other answers remain in the evidence and separate counts. Keep app, agent, geography and API spot checks separate. Label collection conditions, missing services, sampling and any contamination in `notes`.
- Choose examples that change a decision. Show a missed use case, a competitor choice or a disagreement with an official page. Each example needs an existing `id`. Optionally list `engines` to show specific replies.
- Prioritize actions by buyer relevance, how many affected questions were observed, and confidence. Lead with the most useful fix. State what changes, why, and the exact retest. Cite real question `ids` or a verified public `url` with a descriptive `source`. Use links on examples and findings the same way. Never imply a causal lift.
- Use `findings` for short evidence-backed notes on product errors, competitors, source gaps, untracked brands, technical issues, analytics and agent checks when measured. Include official source links for corrections. Distinguish a missing feature from a feature an answer failed to find. Keep generated claims subject to verification.
- If repeat samples exist, include their per-question counts and disagreements in the findings. Keep these runs outside the main denominator. Give a baseline and retest conditions when available.
- The renderer calculates totals, wording groups, intent, first options, losses and share from reviewed records. Never edit the rendered figures. An empty list records a reviewed answer with no picks. A null list requires review. A link alone cannot establish an endorsement.
- The optional workshop importer writes `search.json` separately. Check that its questions match the audit. Do not combine search positions with answer scores.
- Check that the downloadable CSV, source viewer and priority links work. Public pages open online. The analysis and saved responses work offline. Preserve any original report supplied by the user.
