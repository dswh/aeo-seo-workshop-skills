# Per-platform reply tone

These five files (`reddit.md`, `linkedin.md`, `x.md`, `instagram.md`, `facebook.md`) are loaded by the relevance-classification step when it generates a `recommended_reply` for a post. Each describes the *register* and *length* that platform rewards, so a reply suggested for a Reddit thread doesn't read like a LinkedIn comment.

Wire-up (in `scripts/classify_results.py` or downstream reply-suggestion script): when the row's `platform` is known, append the matching file's content to the relevance-classification prompt under a `# Reply tone for this platform` heading. The classifier already produces `recommended_action` (engage / observe / etc.); the tone file shapes any reply text it drafts when the action is "engage".

Files in this directory:

| File | Platform |
|----------------|----------|
| `reddit.md` | reddit |
| `linkedin.md` | linkedin |
| `x.md` | x |
| `instagram.md` | instagram |
| `facebook.md` | facebook |
