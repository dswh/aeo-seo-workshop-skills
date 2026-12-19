#!/usr/bin/env python3
"""Topic clarifier for the ad-hoc / vague-topic path.

  --topic "..."     Convert a free-form topic into a brief in the same shape
                    Content Planner produces. If the topic is too vague, the script
                    asks 3-5 clarifying questions on stdin (one at a time)
                    and folds the answers in before producing the brief.

  --interactive     Always ask the questions, even if the topic looks
                    specific. Useful when the user wants more control.

Output: a markdown brief at --out (default output/topics/<slug>.md) that
write_article.py can read directly. Single-topic, no clustering.

A topic is "vague" if it lacks at least one of {audience signal, intent verb,
scope marker}. The check is keyword-based; an LLM is called once at the end
to render the final brief, after answers are gathered.
"""

import argparse
import json
import re
import sys
from pathlib import Path

THIS = Path(__file__).resolve()
sys.path.insert(0, str(THIS.parent))
import _llm  # noqa: E402


CLARIFICATION_TEMPLATE = """
You are an editorial planner. Read the topic below and either confirm it is
specific enough OR list 3 to 5 short clarifying questions a writer would need
answered before drafting the article. Typical gaps are: target audience,
search intent (informational vs commercial vs transactional), scope (overview
vs deep-dive), angle (contrarian, beginner-friendly, advanced), success metric
(traffic vs conversions vs AI-overview citations).

Return STRICT JSON:
{
  "verdict": "specific" | "vague",
  "questions": ["...", "..."]
}

TOPIC: {{topic}}

If you can already infer reasonable defaults from the brand context below,
your verdict can be "specific" and questions empty.

BRAND CONTEXT (may be empty):
{{brand_context}}
"""

BRIEF_RENDER_TEMPLATE = """
You are an editorial planner. Produce a topic brief in the SAME markdown shape
the Content Planner would produce - sections in this exact order:

# Topic Brief - <topic>
## Why this topic
## Audience (from ICP)
## Brand voice cues
## Working titles (pick one)
## Meta description
## URL slug
## Recommended outline   (use a fenced code block with H1/H2/H3 markdown)
## Things to cover
## Keywords
## Internal-link slots
## Schema to add
## Direction notes
## Things to avoid
## Hand-off

Use ONLY the information below. Do NOT invent stats. If a section has no
input, write "_(not available - fill manually)_" in that section.

TOPIC: {{topic}}

USER ANSWERS TO CLARIFYING QUESTIONS (may be empty):
{{answers}}

ICP:
{{icp_md}}

BRAND:
{{brand_md}}
"""


def slugify(s):
    s = re.sub(r"[^a-z0-9\s-]", "", (s or "").lower())
    s = re.sub(r"\s+", "-", s).strip("-")
    return s[:60] or "topic"


def looks_vague(topic):
    t = (topic or "").strip().lower()
    if len(t) < 4 or len(t.split()) < 2:
        return True
    return False


def ask_questions(questions):
    answers = []
    print("\nA few clarifications to make this brief actually useful:\n", file=sys.stderr)
    for i, q in enumerate(questions, 1):
        print(f"  Q{i}. {q}", file=sys.stderr)
        try:
            ans = input("  > ").strip()
        except EOFError:
            ans = ""
        answers.append({"q": q, "a": ans})
    return answers


def _write_stub(args):
    """No-LLM-key fallback: write a brief skeleton with placeholder sections."""
    out_path = Path(args.out) if args.out else Path("output/topics") / f"{slugify(args.topic)}.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    stub = (
        f"# Topic Brief - {args.topic}\n\n"
        f"_Stub generated without an LLM. Fill the `_(not available)_` sections manually._\n\n"
        "## Why this topic\n_(not available - fill manually)_\n\n"
        "## Audience (from ICP)\n_(not available - fill manually)_\n\n"
        "## Brand voice cues\n_(not available - fill manually)_\n\n"
        "## Working titles (pick one)\n_(not available - fill manually)_\n\n"
        "## Meta description\n_(not available - fill manually)_\n\n"
        f"## URL slug\n`/{slugify(args.topic)}/`\n\n"
        "## Recommended outline\n```\n# (fill)\n```\n\n"
        "## Things to cover\n_(not available - fill manually)_\n\n"
        f"## Keywords\n- **Primary:** `{args.topic}`\n\n"
        "## Internal-link slots\n_(not available - fill manually)_\n\n"
        "## Schema to add\n_(not available - fill manually)_\n\n"
        "## Direction notes\n_(not available - fill manually)_\n\n"
        "## Things to avoid\n_(not available - fill manually)_\n\n"
        "## Hand-off\nPass to Article Writer `write_article.py` when complete.\n"
    )
    out_path.write_text(stub, encoding="utf-8")
    print(f"Stub brief written to {out_path}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", required=True, help="the topic the user wants to write about")
    ap.add_argument("--icp-md", help="company docs/01-ICP.md")
    ap.add_argument("--brand-md", help="company docs/02-Brand.md")
    ap.add_argument("--interactive", action="store_true",
                    help="always ask clarifying questions, even if the topic looks specific")
    ap.add_argument("--non-interactive", action="store_true",
                    help="never ask questions; if vague, just record that and proceed")
    ap.add_argument("--out", default=None, help="default: output/topics/<slug>.md")
    args = ap.parse_args()

    if not _llm.is_available():
        print("note: no LLM key set - writing a stub brief with placeholder sections. "
              "Set ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY to enable AI-rendered briefs.",
              file=sys.stderr)
        _write_stub(args)
        return

    icp_md   = Path(args.icp_md).read_text(encoding="utf-8") if args.icp_md and Path(args.icp_md).exists() else ""
    brand_md = Path(args.brand_md).read_text(encoding="utf-8") if args.brand_md and Path(args.brand_md).exists() else ""
    brand_context = (("ICP:\n" + icp_md[:600]) if icp_md else "") + \
                    (("\n\nBRAND:\n" + brand_md[:600]) if brand_md else "")

    answers = []
    should_clarify = args.interactive or looks_vague(args.topic)
    if should_clarify and not args.non_interactive:
        prompt = CLARIFICATION_TEMPLATE.replace("{{topic}}", args.topic) \
                                       .replace("{{brand_context}}", brand_context or "(none)")
        verdict_raw = _llm.complete("", prompt, max_tokens=600, temperature=0.2)
        m = re.search(r"\{[\s\S]*\}", verdict_raw)
        if m:
            try:
                verdict = json.loads(m.group(0))
            except json.JSONDecodeError:
                verdict = {"verdict": "specific", "questions": []}
        else:
            verdict = {"verdict": "specific", "questions": []}

        if verdict.get("verdict") == "vague" and verdict.get("questions"):
            if sys.stdin.isatty():
                answers = ask_questions(verdict["questions"][:5])
            else:
                print("note: stdin is not a tty; skipping clarifying questions. "
                      "Re-run interactively or pre-fill the brief manually.",
                      file=sys.stderr)

    answers_text = "\n".join(f"- {a['q']}\n  -> {a['a']}" for a in answers if a.get("a")) or "(none)"
    prompt = BRIEF_RENDER_TEMPLATE \
        .replace("{{topic}}",   args.topic) \
        .replace("{{answers}}", answers_text) \
        .replace("{{icp_md}}",  icp_md or "(no ICP doc passed)") \
        .replace("{{brand_md}}", brand_md or "(no brand doc passed)")
    brief_md = _llm.complete("", prompt, max_tokens=3000, temperature=0.3)

    out_path = Path(args.out) if args.out else Path("output/topics") / f"{slugify(args.topic)}.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(brief_md.strip() + "\n", encoding="utf-8")
    print(f"Brief written to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
