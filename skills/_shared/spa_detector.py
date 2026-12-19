"""Shared SPA detector.

A JavaScript-rendered marketing page typically ships a one-word HTML shell
(e.g. just "Loading..." or the brand name) that hydrates client-side. Crawlers,
schema validators, and link-graph builders silently produce nonsense on these
pages because they see only the shell.

This module exposes one function:
    detect(html: str, url: str|None = None) -> dict
returning:
    {
        "is_spa": bool,
        "confidence": "high" | "medium" | "low" | "none",
        "evidence": [list of human-readable signals that fired],
        "word_count": int,
        "p0_finding": str | None,   # one-line "deploy SSR/SSG" message when is_spa
    }

Used by Site Audit, Schema Builder, Internal Links to short-circuit follow-on findings that would
all be artifacts of the SPA shell.
"""

import re

_SPA_FRAMEWORK_HINTS = (
    "react", "next.js", "next/router", "nuxt", "vue.runtime",
    "angular", "ng-app", "ember", "svelte",
    "data-reactroot", "data-react-helmet",
    "__NEXT_DATA__", "__NUXT__", "window.__INITIAL_STATE__",
    "window.__APOLLO_STATE__", "id=\"root\"", "id='root'",
    "id=\"app\"", "id='app'",
)


def detect(html, url=None):
    if not html or not isinstance(html, str):
        return {"is_spa": False, "confidence": "none", "evidence": [],
                "word_count": 0, "p0_finding": None}

    evidence = []
    lower = html.lower()

    # 1. Word-count of visible text after stripping tags
    text = re.sub(r"<script\b[^<]*(?:(?!</script>)<[^<]*)*</script>", " ",
                  html, flags=re.IGNORECASE)
    text = re.sub(r"<style\b[^<]*(?:(?!</style>)<[^<]*)*</style>", " ",
                  text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    word_count = len(text.split())
    if word_count < 30:
        evidence.append(f"visible-text word_count={word_count} (<30 = nearly empty body)")

    # 2. Module scripts + framework markers
    n_module_scripts = lower.count('type="module"') + lower.count("type='module'")
    if n_module_scripts >= 1:
        evidence.append(f"{n_module_scripts} <script type=\"module\"> tags (modern bundler)")

    framework_hits = [h for h in _SPA_FRAMEWORK_HINTS if h.lower() in lower]
    if framework_hits:
        evidence.append(f"framework markers: {', '.join(framework_hits[:5])}")

    # 3. Empty body / single mount-point div
    body_match = re.search(r"<body[^>]*>(.*?)</body>", html, flags=re.IGNORECASE | re.DOTALL)
    if body_match:
        body = body_match.group(1)
        # Strip script/style and check what's left
        body_stripped = re.sub(r"<script\b[^<]*(?:(?!</script>)<[^<]*)*</script>", "", body,
                                flags=re.IGNORECASE)
        body_stripped = re.sub(r"<style\b[^<]*(?:(?!</style>)<[^<]*)*</style>", "", body_stripped,
                                flags=re.IGNORECASE)
        body_text_only = re.sub(r"<[^>]+>", "", body_stripped).strip()
        if len(body_text_only) < 50:
            evidence.append("body has <50 chars of static text")

    # Confidence rule
    is_spa = False
    confidence = "none"
    if word_count < 30 and (n_module_scripts >= 1 or framework_hits):
        is_spa = True
        confidence = "high"
    elif word_count < 30:
        is_spa = True
        confidence = "medium"
    elif n_module_scripts >= 2 and framework_hits and word_count < 200:
        is_spa = True
        confidence = "medium"
    elif framework_hits and word_count < 100:
        is_spa = True
        confidence = "low"

    p0 = None
    if is_spa:
        p0 = ("P0 SPA-shell detected: this URL ships a JavaScript-rendered shell with "
              "minimal static HTML. SEO crawlers, schema validators, and link graphs "
              "will see this empty shell, not the real page. Deploy SSR (Next.js, "
              "Astro, Remix) or pre-render the marketing routes before relying on "
              "any other audit findings on this URL.")

    return {
        "is_spa": is_spa,
        "confidence": confidence,
        "evidence": evidence,
        "word_count": word_count,
        "p0_finding": p0,
    }
