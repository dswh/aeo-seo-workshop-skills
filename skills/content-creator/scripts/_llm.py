"""LLM helper for the content creator. Tries Anthropic -> OpenAI -> Gemini
based on which API key is set.

    text = llm.complete(system_prompt, user_prompt, max_tokens=4000, temperature=0.4)
    text = llm.complete(prompt, max_tokens=...)        # single-shot variant
"""

import json
import os
import sys
import time

import requests


def _available_providers():
    """Return a list of provider keys in cascade order: anthropic > openai > gemini.
    Only includes those with a configured API key."""
    out = []
    if os.environ.get("ANTHROPIC_API_KEY"): out.append("anthropic")
    if os.environ.get("OPENAI_API_KEY"):    out.append("openai")
    if os.environ.get("GEMINI_API_KEY"):    out.append("gemini")
    return out


def _provider_name():
    """First-available provider (back-compat)."""
    p = _available_providers()
    return p[0] if p else None


def is_available():
    return bool(_available_providers())


def complete(system_or_prompt, user_prompt=None, *,
             max_tokens=4000, temperature=0.4, model=None):
    """Call the LLM. Cascades across configured providers on quota / rate-limit /
    transient failures so a single provider issue doesn't kill the call."""
    if user_prompt is None:
        system, user = "", system_or_prompt
    else:
        system, user = system_or_prompt, user_prompt

    providers = _available_providers()
    if not providers:
        raise RuntimeError("no LLM API key set "
                           "(ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY)")

    last_err = None
    for p in providers:
        for attempt in range(2):
            try:
                if p == "anthropic":
                    return _call_anthropic(system, user, max_tokens, temperature, model)
                elif p == "openai":
                    return _call_openai(system, user, max_tokens, temperature, model)
                else:
                    return _call_gemini(system, user, max_tokens, temperature, model)
            except Exception as e:
                last_err = e
                if attempt == 0:
                    time.sleep(1.5)
                    continue
                # Both attempts failed for this provider; fall through to next
                print(f"[_llm] {p} failed ({type(e).__name__}: {str(e)[:120]}); "
                      f"trying next provider", file=sys.stderr)
                break
    raise RuntimeError(f"all LLM providers failed; last error: {last_err}")


def _call_anthropic(system, user, max_tokens, temperature, model):
    body = {
        "model":       model or "claude-sonnet-4-5",
        "max_tokens":  max_tokens,
        "temperature": temperature,
        "system":      system or None,
        "messages":    [{"role": "user", "content": user}],
    }
    if not body["system"]:
        del body["system"]
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key":         os.environ["ANTHROPIC_API_KEY"],
            "anthropic-version": "2023-06-01",
            "content-type":      "application/json",
        },
        data=json.dumps(body), timeout=180,
    )
    r.raise_for_status()
    data = r.json()
    return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")


def _call_openai(system, user, max_tokens, temperature, model):
    msgs = []
    if system:
        msgs.append({"role": "system", "content": system})
    msgs.append({"role": "user", "content": user})
    model = model or "gpt-5.4-nano"
    body = {
        "model":    model,
        "messages": msgs,
    }
    # GPT-5 family rejects `max_tokens` and custom `temperature` overrides.
    # Detect by prefix and emit the modern shape; fall back to legacy for older models.
    is_gpt5 = model.startswith("gpt-5")
    if is_gpt5:
        body["max_completion_tokens"] = max_tokens
        # Skip temperature entirely - only the default (1) is accepted.
    else:
        body["max_tokens"] = max_tokens
        body["temperature"] = temperature
    r = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
            "Content-Type":  "application/json",
        },
        data=json.dumps(body),
        timeout=180,
    )
    r.raise_for_status()
    data = r.json()
    return data["choices"][0]["message"]["content"]


def _call_gemini(system, user, max_tokens, temperature, model):
    model = model or "gemini-3-flash-preview"
    parts = []
    if system:
        parts.append({"text": "SYSTEM:\n" + system + "\n\nUSER:\n" + user})
    else:
        parts.append({"text": user})
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        params={"key": os.environ["GEMINI_API_KEY"]},
        headers={"Content-Type": "application/json"},
        data=json.dumps({
            "contents":         [{"parts": parts}],
            "generationConfig": {
                "temperature":     temperature,
                "maxOutputTokens": max_tokens,
                "thinkingConfig":  {"thinkingBudget": 0},
            },
        }),
        timeout=180,
    )
    r.raise_for_status()
    data = r.json()
    cands = data.get("candidates") or []
    if not cands:
        return ""
    return "".join(p.get("text", "") for p in (cands[0].get("content") or {}).get("parts", []))


if __name__ == "__main__":
    print(f"provider: {_provider_name() or '(none)'}", file=sys.stderr)
