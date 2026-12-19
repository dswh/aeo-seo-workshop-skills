"""Thin client for the `pro100chok/ahrefs-seo-tools` Apify actor.

Auth: APIFY_TOKEN environment variable.
Build pin (optional): set AHREFS_APIFY_BUILD to a build tag (e.g. "0.1.42") so
schema drift in newer builds doesn't break production runs. Recommended after
the dry-run validates the schema you wrote against.

Cost ceiling: this module tracks running cost across all calls in a process.
Set BUDGET_USD before the first call (or via `set_budget(...)`) to make the
client raise `BudgetExceededError` once the running estimate crosses the cap.
"""

import json
import os
from pathlib import Path
from urllib.parse import urlencode

import requests

ACTOR_ID = os.environ.get("AHREFS_APIFY_ACTOR", "pro100chok~ahrefs-seo-tools")
ACTOR_BUILD = os.environ.get("AHREFS_APIFY_BUILD")  # e.g. "0.1.42"; None = "latest"
TIMEOUT_S = 600

# Per actor docs: ~$5 per 1000 results.
PRICE_PER_1K_RESULTS_USD = 5.0


class ApifyError(RuntimeError):
    pass


class BudgetExceededError(ApifyError):
    """Raised when the running cost estimate exceeds the configured budget cap."""


# Process-wide budget tracking
_BUDGET_USD = float(os.environ.get("APIFY_BUDGET_USD", "0") or 0)  # 0 = no cap
_SPENT_USD = 0.0


def set_budget(budget_usd):
    """Configure the spend cap for this process. 0 disables the cap."""
    global _BUDGET_USD
    _BUDGET_USD = max(0.0, float(budget_usd or 0))


def get_spend():
    """Returns (spent_usd, budget_usd). budget_usd=0 means no cap."""
    return _SPENT_USD, _BUDGET_USD


def _token():
    t = os.environ.get("APIFY_TOKEN")
    if not t:
        raise ApifyError("APIFY_TOKEN env var not set; cannot call the Ahrefs actor")
    return t


def _check_budget(projected_results):
    """Block the call if the projected cost would exceed the configured cap."""
    if _BUDGET_USD <= 0:
        return
    projected_cost = (projected_results / 1000.0) * PRICE_PER_1K_RESULTS_USD
    if (_SPENT_USD + projected_cost) > _BUDGET_USD:
        raise BudgetExceededError(
            f"refusing to fire actor call: projected cost "
            f"${projected_cost:.2f} would push running spend "
            f"${_SPENT_USD:.2f} -> ${_SPENT_USD + projected_cost:.2f} past the "
            f"${_BUDGET_USD:.2f} cap. Raise the cap with set_budget() / "
            f"$APIFY_BUDGET_USD if intentional.")


def _record_spend(n_results):
    global _SPENT_USD
    _SPENT_USD += (n_results / 1000.0) * PRICE_PER_1K_RESULTS_USD


class DomainMismatchError(ApifyError):
    """Raised when website_details returns a record for a different domain
    than the one requested. Observed in test runs against glued.me where
    every call returned github.com data - fail closed instead of silently
    shipping the wrong report."""


def _post_actor(input_payload, timeout_s, memory_mbytes):
    qs = {"token": _token()}
    if memory_mbytes:
        qs["memory"] = memory_mbytes
    if ACTOR_BUILD:
        qs["build"] = ACTOR_BUILD
    url = f"https://api.apify.com/v2/acts/{ACTOR_ID}/run-sync-get-dataset-items?{urlencode(qs)}"
    try:
        r = requests.post(url, json=input_payload, timeout=timeout_s)
    except requests.RequestException as e:
        raise ApifyError(f"network error calling actor: {e}") from e
    if r.status_code >= 400:
        raise ApifyError(f"actor returned HTTP {r.status_code}: {r.text[:500]}")
    try:
        return r.json()
    except ValueError as e:
        raise ApifyError(f"could not parse actor response as JSON: {e}; "
                         f"first 500 chars: {r.text[:500]}") from e


def _normalize_domain(d):
    if not d:
        return ""
    s = str(d).strip().lower()
    s = s.replace("https://", "").replace("http://", "").lstrip("www.")
    return s.split("/")[0].rstrip(".")


def _assert_domain_match(data, requested_domain, search_type):
    """Verify website_details/top_websites results came back for the requested
    domain. Returns the (possibly empty) list unchanged on success; raises
    DomainMismatchError if ANY returned record reports a different domain."""
    if search_type not in ("website_details", "top_websites"):
        return
    if not requested_domain:
        return
    want = _normalize_domain(requested_domain)
    records = data if isinstance(data, list) else [data]
    for rec in records:
        if not isinstance(rec, dict):
            continue
        got = _normalize_domain(rec.get("domain") or rec.get("websiteUrl") or "")
        if got and got != want:
            raise DomainMismatchError(
                f"actor returned domain '{got}' for requested '{want}' "
                f"(searchType={search_type}). The actor likely expects a "
                f"different input field name (try `websiteUrl` instead of "
                f"`domain`) or is broken in this build. Refusing to ship "
                f"misleading report rows.")


def run_actor_sync(input_payload, *, timeout_s=TIMEOUT_S, memory_mbytes=None,
                    expected_results=1):
    """POST to /run-sync-get-dataset-items and return the parsed JSON response.

    The synchronous endpoint blocks until the run finishes. Honors the
    process-wide budget set by `set_budget()` / $APIFY_BUDGET_USD.

    When the payload's searchType is website_details / top_websites and the
    `domain` input is set, the response is verified to be FOR that domain;
    a known actor bug substitutes github.com for some inputs. On mismatch we
    retry once using `websiteUrl` as the input field; if that still doesn't
    match, raise DomainMismatchError.
    """
    _check_budget(expected_results)

    requested = (input_payload.get("domain") or input_payload.get("websiteUrl"))
    search_type = input_payload.get("searchType")

    data = _post_actor(input_payload, timeout_s, memory_mbytes)
    n = len(data) if isinstance(data, list) else 1
    _record_spend(n)

    # Domain guard with one retry that flips `domain` <-> `websiteUrl`.
    if search_type in ("website_details", "top_websites") and requested:
        try:
            _assert_domain_match(data, requested, search_type)
        except DomainMismatchError:
            retry_payload = dict(input_payload)
            if "domain" in retry_payload and "websiteUrl" not in retry_payload:
                retry_payload["websiteUrl"] = retry_payload.pop("domain")
            elif "websiteUrl" in retry_payload and "domain" not in retry_payload:
                retry_payload["domain"] = retry_payload.pop("websiteUrl")
            else:
                raise
            _check_budget(expected_results)
            data = _post_actor(retry_payload, timeout_s, memory_mbytes)
            n = len(data) if isinstance(data, list) else 1
            _record_spend(n)
            _assert_domain_match(data, requested, search_type)

    return data


def cached_run(input_payload, *, cache_path, expected_results=1):
    """Run the actor unless a cached result exists at cache_path."""
    cache_path = Path(cache_path)
    if cache_path.exists():
        try:
            return json.loads(cache_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    data = run_actor_sync(input_payload, expected_results=expected_results)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return data
