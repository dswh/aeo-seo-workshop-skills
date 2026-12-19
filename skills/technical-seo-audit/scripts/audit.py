#!/usr/bin/env python3
"""
Technical SEO audit script.

Fetches a URL, runs deterministic SEO checks, and writes a JSON report.
Optionally calls PageSpeed Insights API for performance data.

Usage:
    python audit.py <url> [--psi-key KEY] [--out report.json]
    python audit.py --urls urls.txt [--psi-key KEY] [--out reports/]

Dependencies:
    pip install requests beautifulsoup4 lxml
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

DEFAULT_UA = (
    "Mozilla/5.0 (compatible; SEOAuditBot/1.0; "
    "+https://example.com/bot)"
)
TIMEOUT = 20


def fetch(url: str, ua: str = DEFAULT_UA) -> dict:
    start = time.time()
    try:
        r = requests.get(url, headers={"User-Agent": ua}, timeout=TIMEOUT, allow_redirects=True)
        elapsed_ms = int((time.time() - start) * 1000)
        return {
            "ok": True,
            "status": r.status_code,
            "final_url": r.url,
            "redirects": [h.url for h in r.history],
            "elapsed_ms": elapsed_ms,
            "content_length": len(r.content),
            "content_type": r.headers.get("content-type", ""),
            "headers": dict(r.headers),
            "html": r.text,
        }
    except requests.RequestException as e:
        return {"ok": False, "error": str(e), "elapsed_ms": int((time.time() - start) * 1000)}


def check_robots_txt(url: str, ua: str = DEFAULT_UA) -> dict:
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        r = requests.get(robots_url, headers={"User-Agent": ua}, timeout=TIMEOUT)
        body = r.text or ""
        return {
            "url": robots_url,
            "status": r.status_code,
            "byte_length": len(body),
            "parsed": _parse_robots(body),
            # body trimmed to 600 chars - full content rarely needed, was 7KB+ noise
            "body_excerpt": body[:600],
        }
    except requests.RequestException as e:
        return {"url": robots_url, "error": str(e)}


def _parse_robots(body: str) -> dict:
    """Parse robots.txt into structured sections (per-user-agent disallow lists +
    sitemap URLs). Replaces the raw-body dump that was eating 7KB+ in every JSON."""
    sitemaps = []
    sections = {}
    current_uas = []
    for line in body.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        # Sitemaps are global (not under any user-agent)
        if s.lower().startswith("sitemap:"):
            sitemaps.append(s.split(":", 1)[1].strip())
            continue
        if s.lower().startswith("user-agent:"):
            ua = s.split(":", 1)[1].strip()
            current_uas = [ua]
            sections.setdefault(ua, {"disallow": [], "allow": [], "crawl_delay": None})
            continue
        if s.lower().startswith("disallow:"):
            v = s.split(":", 1)[1].strip()
            for ua in current_uas or ["*"]:
                sections.setdefault(ua, {"disallow": [], "allow": [], "crawl_delay": None})
                sections[ua]["disallow"].append(v)
        elif s.lower().startswith("allow:"):
            v = s.split(":", 1)[1].strip()
            for ua in current_uas or ["*"]:
                sections.setdefault(ua, {"disallow": [], "allow": [], "crawl_delay": None})
                sections[ua]["allow"].append(v)
        elif s.lower().startswith("crawl-delay:"):
            v = s.split(":", 1)[1].strip()
            for ua in current_uas or ["*"]:
                sections.setdefault(ua, {"disallow": [], "allow": [], "crawl_delay": None})
                sections[ua]["crawl_delay"] = v
    return {"sitemaps": sitemaps, "user_agents": sections}


def discover_urls_from_sitemap(site_url: str, ua: str = DEFAULT_UA, max_urls: int = 25,
                                _depth: int = 0, _seen: set | None = None) -> list[str]:
    """Walk sitemap.xml (and nested sitemapindex) and return the first `max_urls`
    URLs found. Recurses through sitemap-index files. Returns [] on any failure."""
    if _seen is None:
        _seen = set()
    if _depth > 3:
        return []
    parsed = urlparse(site_url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    if _depth == 0:
        candidates = [f"{base}/sitemap.xml", f"{base}/sitemap_index.xml"]
    else:
        candidates = [site_url]
    found = []
    from xml.etree import ElementTree as ET
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    for sm_url in candidates:
        if sm_url in _seen:
            continue
        _seen.add(sm_url)
        try:
            r = requests.get(sm_url, headers={"User-Agent": ua}, timeout=TIMEOUT)
            if r.status_code != 200:
                continue
            ctype = r.headers.get("content-type", "").lower()
            if "xml" not in ctype and not r.text.lstrip().startswith(("<?xml", "<urlset", "<sitemapindex")):
                continue
            try:
                root = ET.fromstring(r.text)
            except ET.ParseError:
                continue
            # Sitemap-index: recurse (up to 3 levels deep)
            for sub in root.findall("sm:sitemap/sm:loc", ns):
                if not sub.text:
                    continue
                # Recurse so nested sitemapindex (sitemap-of-sitemaps) is followed.
                sub_urls = discover_urls_from_sitemap(
                    sub.text, ua=ua, max_urls=max_urls - len(found),
                    _depth=_depth + 1, _seen=_seen)
                found.extend(sub_urls)
                if len(found) >= max_urls:
                    return found[:max_urls]
            # Direct urlset
            for u in root.findall("sm:url/sm:loc", ns):
                if u.text:
                    found.append(u.text)
                if len(found) >= max_urls:
                    return found[:max_urls]
        except requests.RequestException:
            continue
    return found[:max_urls]


# ---------- severity classifier (machine-readable P0/P1/P2 in the JSON itself) ----------

def _classify_severity(report: dict) -> list[dict]:
    """Walk a single audit report and emit a list of {severity, check, evidence}.

    Severity rules (mirror references/severity-rubric.md):
      - P0 - blocks indexing or rendering: status >= 400, X-Robots-Tag noindex,
        meta robots noindex, robots.txt blocks the path
      - P1 - degrades ranking / AI extraction: missing title or H1,
        empty H1 (Shopify image-replaces-text default), no schema on PDP/article,
        non-https
      - P2 - quality / best practice: missing alt coverage, OG tags, slow PSI score
    """
    findings = []
    http = report.get("http") or {}
    html = report.get("html") or {}

    # --- P0
    status = http.get("status")
    if status and status >= 400:
        findings.append({"severity": "P0", "check": "http_status",
                         "evidence": f"HTTP {status} on {report.get('url')}"})
    if (http.get("x_robots_tag") or "").lower().find("noindex") >= 0:
        findings.append({"severity": "P0", "check": "x_robots_tag_noindex",
                         "evidence": http.get("x_robots_tag")})
    if html.get("robots_meta") and "noindex" in (html["robots_meta"] or "").lower():
        findings.append({"severity": "P0", "check": "meta_robots_noindex",
                         "evidence": html["robots_meta"]})

    # --- P1
    if html.get("title", {}).get("present") is False:
        findings.append({"severity": "P1", "check": "title_missing", "evidence": "<title> empty/missing"})
    h1 = html.get("h1") or {}
    if h1.get("count", 0) == 0:
        findings.append({"severity": "P1", "check": "h1_missing", "evidence": "No <h1> on page"})
    elif h1.get("first_h1_empty"):
        findings.append({"severity": "P1", "check": "h1_empty",
                         "evidence": "First <h1> has no text (Shopify image-replaces-text default)"})
    if not http.get("https"):
        findings.append({"severity": "P1", "check": "non_https",
                         "evidence": http.get("final_url")})
    schema_block = html.get("schema") or {}
    # The collector emits `json_ld_blocks` (line ~333); legacy `count` was a typo
    # that made every audit report `schema_missing` even when JSON-LD existed.
    schema_count = (schema_block.get("json_ld_blocks")
                    or schema_block.get("count") or 0)
    if schema_count == 0:
        findings.append({"severity": "P1", "check": "schema_missing",
                         "evidence": "No JSON-LD blocks detected"})

    # --- P2
    md = html.get("meta_description") or {}
    if md.get("present") is False:
        findings.append({"severity": "P2", "check": "meta_description_missing",
                         "evidence": "<meta name=description> empty/missing"})
    img = html.get("images") or {}
    total_imgs = img.get("count", 0)
    missing_alt = img.get("missing_alt", 0)
    if total_imgs > 0 and missing_alt / total_imgs > 0.3:
        findings.append({"severity": "P2", "check": "image_alt_coverage_low",
                         "evidence": f"{missing_alt}/{total_imgs} images missing alt"})

    return findings


def parse_html(html: str, base_url: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    findings = {}

    # Title
    title = soup.find("title")
    findings["title"] = {
        "present": bool(title and title.text.strip()),
        "text": title.text.strip() if title else None,
        "length": len(title.text.strip()) if title else 0,
    }

    # Meta description
    md = soup.find("meta", attrs={"name": "description"})
    md_text = md.get("content", "").strip() if md else ""
    findings["meta_description"] = {
        "present": bool(md_text),
        "text": md_text or None,
        "length": len(md_text),
    }

    # Meta robots
    mr = soup.find("meta", attrs={"name": "robots"})
    mr_value = mr.get("content", "").lower().strip() if mr else ""
    findings["meta_robots"] = {
        "present": bool(mr),
        "value": mr_value or None,
        "noindex": "noindex" in mr_value,
        "nofollow": "nofollow" in mr_value,
    }

    # Canonical - normalize both sides before comparing (strip trailing slash, query-only diffs)
    def _norm(u: str) -> str:
        u = u.split("#")[0]
        # Strip a single trailing slash (but preserve "/" root)
        if len(u) > 1 and u.endswith("/"):
            u = u[:-1]
        return u.lower()

    canon = soup.find("link", rel="canonical")
    canon_href = canon.get("href") if canon else None
    canon_abs = urljoin(base_url, canon_href) if canon_href else None
    findings["canonical"] = {
        "present": bool(canon and canon_href),
        "href": canon_href,
        "resolved": canon_abs,
        "self_referencing": bool(canon_abs and _norm(canon_abs) == _norm(base_url)),
    }

    # Headings
    headings = {f"h{i}": [h.get_text(strip=True) for h in soup.find_all(f"h{i}")] for i in range(1, 7)}
    findings["headings"] = {
        "h1_count": len(headings["h1"]),
        "h1_texts": headings["h1"][:5],
        "counts": {k: len(v) for k, v in headings.items()},
        "first_h1_empty": bool(headings["h1"] and not headings["h1"][0]),
    }

    # Images & alt text
    imgs = soup.find_all("img")
    missing_alt = [img.get("src", "") for img in imgs if not img.get("alt", "").strip()]
    findings["images"] = {
        "total": len(imgs),
        "missing_alt": len(missing_alt),
        "missing_alt_examples": missing_alt[:5],
        "coverage_pct": round(100 * (len(imgs) - len(missing_alt)) / len(imgs), 1) if imgs else None,
    }

    # Links (internal vs external)
    parsed_base = urlparse(base_url)
    links = soup.find_all("a", href=True)
    internal, external = [], []
    for a in links:
        href = a["href"]
        if href.startswith("#") or href.startswith("mailto:") or href.startswith("tel:"):
            continue
        full = urljoin(base_url, href)
        if urlparse(full).netloc == parsed_base.netloc:
            internal.append(full)
        else:
            external.append(full)
    findings["links"] = {
        "internal_count": len(internal),
        "external_count": len(external),
        "internal_unique": len(set(internal)),
        "external_unique": len(set(external)),
    }

    # Schema (JSON-LD)
    ld_blocks = soup.find_all("script", type="application/ld+json")
    schema_types = []
    schema_errors = []
    for s in ld_blocks:
        try:
            data = json.loads(s.string or "")
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and "@type" in item:
                        schema_types.append(item["@type"])
            elif isinstance(data, dict):
                if "@graph" in data and isinstance(data["@graph"], list):
                    for item in data["@graph"]:
                        if isinstance(item, dict) and "@type" in item:
                            schema_types.append(item["@type"])
                elif "@type" in data:
                    schema_types.append(data["@type"])
        except json.JSONDecodeError as e:
            schema_errors.append(str(e))
    findings["schema"] = {
        "json_ld_blocks": len(ld_blocks),
        "types": schema_types,
        "parse_errors": schema_errors,
    }

    # Open Graph & Twitter
    og = {m["property"]: m.get("content", "") for m in soup.find_all("meta", attrs={"property": True}) if m.get("property", "").startswith("og:")}
    tw = {m["name"]: m.get("content", "") for m in soup.find_all("meta", attrs={"name": True}) if m.get("name", "").startswith("twitter:")}
    findings["open_graph"] = {"present": bool(og), "tags": og}
    findings["twitter_card"] = {"present": bool(tw), "tags": tw}

    # Viewport (mobile)
    vp = soup.find("meta", attrs={"name": "viewport"})
    findings["viewport"] = {
        "present": bool(vp),
        "content": vp.get("content") if vp else None,
    }

    # Lang
    html_tag = soup.find("html")
    findings["lang"] = html_tag.get("lang") if html_tag else None

    # Word count (rough - strip script/style/nav)
    for s in soup(["script", "style", "noscript"]):
        s.decompose()
    text = soup.get_text(separator=" ", strip=True)
    findings["content"] = {
        "word_count": len(text.split()),
        "char_count": len(text),
    }

    # Hreflang
    hreflang = [{"lang": l.get("hreflang"), "href": l.get("href")} for l in soup.find_all("link", rel="alternate") if l.get("hreflang")]
    findings["hreflang"] = hreflang

    return findings


def call_pagespeed(url: str, api_key: str, strategy: str = "mobile") -> dict:
    api = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
    params = {"url": url, "key": api_key, "strategy": strategy, "category": ["performance", "seo", "accessibility", "best-practices"]}
    try:
        r = requests.get(api, params=params, timeout=60)
        if r.status_code != 200:
            return {"ok": False, "status": r.status_code, "error": r.text[:500]}
        data = r.json()
        lighthouse = data.get("lighthouseResult", {})
        categories = {k: v.get("score") for k, v in lighthouse.get("categories", {}).items()}
        audits = lighthouse.get("audits", {})
        cwv = {
            "lcp_ms": audits.get("largest-contentful-paint", {}).get("numericValue"),
            "cls": audits.get("cumulative-layout-shift", {}).get("numericValue"),
            "tbt_ms": audits.get("total-blocking-time", {}).get("numericValue"),
            "fcp_ms": audits.get("first-contentful-paint", {}).get("numericValue"),
            "inp_ms": audits.get("interaction-to-next-paint", {}).get("numericValue"),
        }
        return {"ok": True, "categories": categories, "core_web_vitals": cwv, "strategy": strategy}
    except requests.RequestException as e:
        return {"ok": False, "error": str(e)}


def audit_url(url: str, psi_key: str | None = None) -> dict:
    report = {"url": url, "checked_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    fetch_result = fetch(url)
    if not fetch_result.get("ok"):
        report["fetch_error"] = fetch_result.get("error")
        return report

    report["http"] = {
        "status": fetch_result["status"],
        "final_url": fetch_result["final_url"],
        "redirects": fetch_result["redirects"],
        "elapsed_ms": fetch_result["elapsed_ms"],
        "content_length": fetch_result["content_length"],
        "content_type": fetch_result["content_type"],
        "https": fetch_result["final_url"].startswith("https://"),
        "x_robots_tag": fetch_result["headers"].get("x-robots-tag"),
    }

    if "html" in fetch_result.get("content_type", "").lower():
        report["html"] = parse_html(fetch_result["html"], fetch_result["final_url"])
        # SPA detection: short-circuits findings that would all be artifacts of
        # a JS-rendered shell.
        try:
            from pathlib import Path as _P
            import sys as _sys
            _sys.path.insert(0, str(_P(__file__).resolve().parents[2]))
            from _shared.spa_detector import detect as _spa_detect
            report["spa"] = _spa_detect(fetch_result["html"], url)
        except Exception:
            report["spa"] = {"is_spa": False}

    report["robots_txt"] = check_robots_txt(url)

    if psi_key:
        report["pagespeed_mobile"] = call_pagespeed(url, psi_key, "mobile")
        report["pagespeed_desktop"] = call_pagespeed(url, psi_key, "desktop")

    # Pre-classify severity so the model just paraphrases instead of judging.
    report["severity_findings"] = _classify_severity(report)

    # If we detected an SPA, prepend a P0 finding and tag downstream findings
    # as low-confidence so the model doesn't surface them as separate problems.
    spa = report.get("spa") or {}
    if spa.get("is_spa") and spa.get("p0_finding"):
        report["severity_findings"] = (
            [{"severity": "P0", "check": "spa_shell_detected",
              "evidence": spa["p0_finding"],
              "confidence": spa.get("confidence")}]
            + [dict(f, confidence="low_due_to_spa")
               for f in (report["severity_findings"] or [])]
        )
    return report


def main():
    p = argparse.ArgumentParser()
    p.add_argument("url", nargs="?")
    p.add_argument("--urls", help="Path to a file with one URL per line")
    p.add_argument("--site", help="Auto-discover URLs from <SITE>/sitemap.xml "
                                  "(samples up to --max-sample URLs).")
    p.add_argument("--max-sample", type=int, default=25,
                   help="when --site is given, cap the number of URLs sampled (default 25)")
    p.add_argument("--psi-key", help="PageSpeed Insights API key (free at "
                                     "https://developers.google.com/speed/docs/insights/v5/get-started)")
    p.add_argument("--out", default="report.json")
    args = p.parse_args()

    targets = []
    if args.site:
        print(f"Discovering URLs from {args.site} sitemap (max {args.max_sample}) ...",
              file=sys.stderr)
        targets = discover_urls_from_sitemap(args.site, max_urls=args.max_sample)
        if not targets:
            print(f"WARN: no URLs discovered from {args.site} sitemap.xml - "
                  f"falling back to homepage only.", file=sys.stderr)
            targets = [args.site]
    elif args.urls:
        targets = [line.strip() for line in Path(args.urls).read_text().splitlines() if line.strip() and not line.startswith("#")]
    elif args.url:
        targets = [args.url]
    else:
        p.error("Provide a URL, --urls FILE, or --site SITE-URL")

    if not args.psi_key:
        print("Note: --psi-key not set; performance section will be skipped. "
              "Get a free key at https://developers.google.com/speed/docs/insights/v5/get-started",
              file=sys.stderr)

    out_path = Path(args.out)
    # Multi-URL runs need a directory, not a file. If the user passed a file
    # path with a suffix (e.g. `--out audit_report.json` plus `--site ...`),
    # auto-derive a sibling directory by stripping the suffix and warn loudly
    # rather than crashing on `f.write_text(...)` later.
    if len(targets) > 1:
        if out_path.suffix:
            derived = out_path.with_suffix("")
            print(f"warn: --out '{out_path}' has a file suffix but {len(targets)} URLs were "
                  f"requested. Writing per-URL JSONs into directory '{derived}/' instead.",
                  file=sys.stderr)
            out_path = derived
        out_path.mkdir(parents=True, exist_ok=True)
    else:
        # Single URL: ensure parent dir exists for nested --out paths.
        if out_path.parent and str(out_path.parent) not in (".", ""):
            out_path.parent.mkdir(parents=True, exist_ok=True)

    results = []
    for u in targets:
        print(f"Auditing {u} ...", file=sys.stderr)
        r = audit_url(u, args.psi_key)
        results.append(r)

    if len(targets) == 1:
        out_path.write_text(json.dumps(results[0], indent=2))
        print(f"Wrote {out_path}")
    else:
        for r in results:
            slug = re.sub(r"[^a-z0-9]+", "-", r["url"].lower()).strip("-")[:80]
            f = out_path / f"{slug}.json"
            f.write_text(json.dumps(r, indent=2))
        print(f"Wrote {len(results)} files to {out_path}/")


if __name__ == "__main__":
    main()
