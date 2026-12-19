#!/usr/bin/env python3
"""
Site-wide health analysis on top of a finished crawl.

Consumes:
  - crawl.json from Internal Links crawl_sitemap.py (URL list, internal_links, canonical,
    redirects, status). After the canonical/redirect/og_url additions the
    crawler now stores everything site_health.py needs.
  - (optional) per-URL audit_*.json files from Site Audit's audit.py - only used for
    cross-checking redirect chains beyond what the crawl itself captured.

Produces 4 site-wide checks:
  1. Broken internal links (404s / 5xx) - pages that link TO a URL whose status >= 400
  2. Redirect chains + loops - chains >= 2 hops, plus loops where a URL repeats
  3. Duplicate / chained / cross-domain canonicals - pages claiming the same canonical,
     canonicals that point to a page with a different canonical, off-domain canonicals
  4. Cannibalization clusters - pages with overlapping primary signals
     (title + H1 + URL-slug tokens) that are likely competing for the same query

Usage:
    python site_health.py --crawl crawl.json [--audits-dir audits/] [--out site_health.json]
    python site_health.py --crawl crawl.json --md-out site_health.md
"""

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse, urljoin


# ---------- helpers ----------

def _norm(u: str) -> str:
    """Normalize a URL for cross-page comparison: drop fragment, single trailing
    slash (preserve root '/'), lowercase scheme+host, strip default ports."""
    if not u:
        return ""
    u = u.split("#")[0]
    p = urlparse(u)
    host = (p.netloc or "").lower()
    # Strip default port if present
    if host.endswith(":80"):  host = host[:-3]
    if host.endswith(":443"): host = host[:-4]
    path = p.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path[:-1]
    rebuilt = f"{(p.scheme or 'https').lower()}://{host}{path}"
    if p.query:
        rebuilt += f"?{p.query}"
    return rebuilt


_STOPWORDS = {
    "a", "an", "and", "or", "the", "of", "for", "to", "in", "on", "at", "by",
    "is", "are", "was", "were", "be", "been", "with", "from", "your", "you",
    "i", "we", "us", "it", "this", "that", "do", "how", "what", "why", "as",
    "but", "not", "no", "so", "if", "than", "then", "into", "out", "about",
    "have", "has", "had", "they", "them", "their", "our", "its", "his", "her",
    "can", "will", "would", "should", "may", "more", "most", "some", "any",
    "all", "each", "every", "one", "two", "also", "only", "just", "very",
    "buy", "shop", "online", "official", "site", "page", "home",
    # ecommerce / brand boilerplate (Country Bean test surfaced these)
    "free", "shipping", "delivery", "products", "product",
}


def _kw_tokens(text: str) -> set:
    if not text:
        return set()
    return {t for t in re.findall(r"[a-z][a-z0-9]+", text.lower())
            if t not in _STOPWORDS and len(t) > 3}


def _path_words(url: str) -> str:
    return re.sub(r"[/\-_]+", " ", (urlparse(url).path or ""))


# ---------- check 1: broken internal links ----------

def check_broken_internal_links(pages: list[dict]) -> dict:
    """Find every (source -> target) internal link where target's status >= 400.

    Cross-references each page's `internal_links[]` against the status map of
    every page in the crawl.
    """
    status = {}
    for p in pages:
        for u in (p.get("url"), p.get("final_url"), p.get("requested_url")):
            if u:
                status[_norm(u)] = p.get("status")

    broken = []
    for src in pages:
        if not src.get("ok"):
            continue
        for link in (src.get("internal_links") or []):
            tgt = _norm(link.get("to") or "")
            if not tgt:
                continue
            s = status.get(tgt)
            if s is not None and s >= 400:
                broken.append({
                    "from":   src.get("url"),
                    "to":     link.get("to"),
                    "anchor": link.get("anchor", ""),
                    "status": s,
                })

    # Group by target URL - N inbound links to one 404 is one fix, not N findings.
    by_target = defaultdict(list)
    for b in broken:
        by_target[_norm(b["to"])].append(b)

    targets = []
    for tgt_norm, items in sorted(by_target.items(), key=lambda kv: -len(kv[1])):
        targets.append({
            "target":       items[0]["to"],
            "status":       items[0]["status"],
            "inbound_count": len(items),
            "sample_sources": [{"from": i["from"], "anchor": i["anchor"]} for i in items[:5]],
        })

    return {
        "count":         len(broken),
        "unique_targets": len(by_target),
        "items":         targets,
    }


# ---------- check 2: redirect chains + loops ----------

def _norm_url(u):
    """Normalize for loop-equality: lowercase host, strip trailing slash, drop fragment."""
    if not u:
        return ""
    try:
        from urllib.parse import urlparse, urlunparse
        p = urlparse(u)
        path = (p.path or "").rstrip("/")
        return urlunparse((p.scheme.lower(), p.netloc.lower(), path, p.params, p.query, ""))
    except Exception:
        return u.lower().rstrip("/")


def check_redirect_chains(pages: list[dict]) -> dict:
    """Inspect each page's `redirects` chain. Flag chains >= 2 hops AND loops.

    A loop is detected only when the SAME normalized URL appears in two
    non-adjacent positions of the chain (e.g. A -> B -> A). A simple deduplication
    between `requested_url` and the first redirect history entry (which `requests`
    emits as the same URL) is NOT a loop. Cross-host redirects with trailing-slash
    differences (e.g. `glued.me/mcp -> app.glued.me/mcp/`) are NOT loops.
    """
    chains = []
    loops = 0
    for p in pages:
        hops = p.get("redirects") or []
        if len(hops) < 2:
            continue
        chain_seq = [p.get("requested_url") or p.get("url")] + hops + [p.get("final_url") or p.get("url")]
        # Normalize and remove consecutive duplicates (an artifact of how requests
        # records the originating URL as the first history entry).
        normalized = [_norm_url(u) for u in chain_seq if u]
        deduped = []
        for u in normalized:
            if not deduped or deduped[-1] != u:
                deduped.append(u)
        loop = len(set(deduped)) < len(deduped)  # any non-adjacent repeat -> loop
        if loop:
            loops += 1
        chains.append({
            "start":      p.get("requested_url") or p.get("url"),
            "final":      p.get("final_url") or p.get("url"),
            "hops":       hops,
            "depth":      len(hops),
            "loop":       loop,
        })

    chains.sort(key=lambda c: -c["depth"])
    return {
        "count":          len(chains),
        "loops":          loops,
        "longest_depth":  chains[0]["depth"] if chains else 0,
        "items":          chains,
    }


# ---------- check 3: duplicate / chained / foreign canonicals ----------

def check_canonicals(pages: list[dict]) -> dict:
    """Three sub-checks:
      a. duplicate canonicals - N pages claim the same canonical URL
      b. chained canonicals - page A canonical -> B, but B's canonical -> C (depth >= 2)
      c. foreign canonicals - canonical points to a different domain
    """
    by_url = {_norm(p["url"]): p for p in pages if p.get("ok")}

    # a. duplicate canonicals
    claimants = defaultdict(list)
    for p in pages:
        if not p.get("ok"):
            continue
        canon = _norm(p.get("canonical") or "")
        page_url = _norm(p.get("url") or "")
        if canon and canon != page_url:                    # self-canonical doesn't count
            claimants[canon].append(p.get("url"))
    duplicates = [
        {"canonical": c, "claimants": cs, "count": len(cs)}
        for c, cs in claimants.items()
        if len(set(cs)) > 1
    ]

    # b. chained canonicals - walk one hop from each page
    chained = []
    for p in pages:
        if not p.get("ok"):
            continue
        canon_a = _norm(p.get("canonical") or "")
        url_a = _norm(p.get("url") or "")
        if not canon_a or canon_a == url_a:
            continue
        target_page = by_url.get(canon_a)
        if target_page is None:
            continue
        canon_b = _norm(target_page.get("canonical") or "")
        if canon_b and canon_b != canon_a:
            chained.append({
                "page_a":    p.get("url"),
                "canon_a":   p.get("canonical"),
                "canon_b":   target_page.get("canonical"),
                "fix":       f"set page_a's canonical directly to {target_page.get('canonical')}",
            })

    # c. foreign canonicals (off-domain)
    foreign = []
    for p in pages:
        if not p.get("ok"):
            continue
        canon = p.get("canonical")
        if not canon:
            continue
        page_host = urlparse(p.get("url", "")).netloc.lower().replace("www.", "")
        canon_host = urlparse(canon).netloc.lower().replace("www.", "")
        if canon_host and page_host and canon_host != page_host:
            foreign.append({"page": p.get("url"), "canonical": canon,
                            "page_host": page_host, "canonical_host": canon_host})

    # d. self-canonical missing entirely (the page has a canonical-eligible content
    # type but no <link rel=canonical> at all). Flag as info - Google synthesizes one
    # but it's a missed control point.
    missing_canonical = [
        p.get("url") for p in pages
        if p.get("ok") and not p.get("canonical")
    ]

    return {
        "duplicates":          {"count": len(duplicates),       "items": duplicates},
        "chained":             {"count": len(chained),          "items": chained},
        "foreign":             {"count": len(foreign),          "items": foreign},
        "missing_canonical":   {"count": len(missing_canonical), "sample": missing_canonical[:10]},
    }


# ---------- check 4: cannibalization clusters ----------

def _build_idf(pages: list[dict]) -> dict:
    df = Counter()
    n = 0
    for p in pages:
        if not p.get("ok"):
            continue
        toks = _kw_tokens(p.get("title", "")) | _kw_tokens(p.get("h1", "")) | _kw_tokens(_path_words(p.get("url", "")))
        for t in toks:
            df[t] += 1
        n += 1
    return {t: math.log((1 + n) / (1 + d)) + 1.0 for t, d in df.items()}


def _primary_signal(p: dict, idf: dict, n: int = 4) -> frozenset:
    """Top-N most distinctive tokens across title + H1 + URL slug, weighted by IDF."""
    toks = _kw_tokens(p.get("title", "")) | _kw_tokens(p.get("h1", "")) | _kw_tokens(_path_words(p.get("url", "")))
    if not toks:
        return frozenset()
    scored = sorted(toks, key=lambda t: -idf.get(t, 1.0))
    return frozenset(scored[:n])


def check_cannibalization(pages: list[dict]) -> dict:
    """Cluster pages by primary IDF signal. Two+ pages sharing a signal compete."""
    idf = _build_idf(pages)
    buckets = defaultdict(list)
    for p in pages:
        if not p.get("ok"):
            continue
        # Skip pages that aren't ranking targets (legal, robots-noindex, redirected)
        if (p.get("meta_robots") or "").find("noindex") >= 0:
            continue
        sig = _primary_signal(p, idf)
        if len(sig) >= 3:                                   # need real signal to cluster on
            buckets[sig].append(p)

    clusters = []
    for sig, group in buckets.items():
        if len(group) < 2:
            continue
        # Same canonical = pages already canonicalized to one → not cannibalization
        canons = {_norm(g.get("canonical") or g.get("url")) for g in group}
        if len(canons) <= 1:
            continue

        # Score the strength of overlap (Jaccard between full token sets)
        token_sets = [
            _kw_tokens(g.get("title", "")) | _kw_tokens(g.get("h1", ""))
            for g in group
        ]
        union = set().union(*token_sets) if token_sets else set()
        intersection = set(token_sets[0]).intersection(*token_sets[1:]) if len(token_sets) > 1 else set()
        overlap_pct = round(100 * len(intersection) / len(union), 1) if union else 0

        clusters.append({
            "signal":          sorted(sig),
            "page_count":      len(group),
            "overlap_pct":     overlap_pct,
            "pages": [
                {"url": g.get("url"), "title": g.get("title"), "h1": g.get("h1"),
                 "canonical": g.get("canonical")}
                for g in group
            ],
            "fix_suggestion": (
                "Consolidate to one canonical and 301-redirect the others, OR "
                "differentiate the page intents (e.g., one targets a comparison "
                "query, the other a how-to query)."
            ),
        })

    clusters.sort(key=lambda c: (-c["page_count"], -c["overlap_pct"]))
    return {
        "count":  len(clusters),
        "items":  clusters,
    }


# ---------- severity rollup ----------

def _classify(broken: dict, chains: dict, canonicals: dict, cannibal: dict) -> list:
    findings = []

    # Broken internal links - each unique 404 target with inbound links is P0
    for item in broken.get("items", []):
        sev = "P0" if item.get("inbound_count", 0) >= 1 else "P1"
        findings.append({
            "severity": sev,
            "check":    "broken_internal_link",
            "evidence": f"{item['inbound_count']} internal link(s) point to {item['target']} (HTTP {item['status']})",
        })

    # Redirect chains - loops are P0, depth >= 4 is P0, 2-3 hops is P1
    for c in chains.get("items", []):
        if c.get("loop"):
            findings.append({"severity": "P0", "check": "redirect_loop",
                             "evidence": f"Loop in chain starting at {c['start']}"})
        elif c["depth"] >= 4:
            findings.append({"severity": "P0", "check": "redirect_chain_long",
                             "evidence": f"{c['depth']}-hop chain {c['start']} -> {c['final']}"})
        else:
            findings.append({"severity": "P1", "check": "redirect_chain",
                             "evidence": f"{c['depth']}-hop chain {c['start']} -> {c['final']}"})

    # Canonicals
    for d in canonicals.get("duplicates", {}).get("items", []):
        findings.append({
            "severity": "P0",
            "check":    "duplicate_canonical",
            "evidence": f"{d['count']} pages claim canonical={d['canonical']}",
        })
    for c in canonicals.get("chained", {}).get("items", []):
        findings.append({
            "severity": "P1",
            "check":    "canonical_chain",
            "evidence": f"{c['page_a']} canonical->{c['canon_a']} which canonical->{c['canon_b']}",
        })
    for f in canonicals.get("foreign", {}).get("items", []):
        findings.append({
            "severity": "P1",
            "check":    "foreign_canonical",
            "evidence": f"{f['page']} has canonical on different domain ({f['canonical_host']})",
        })

    # Cannibalization - always P1
    for c in cannibal.get("items", []):
        findings.append({
            "severity": "P1",
            "check":    "cannibalization_cluster",
            "evidence": f"{c['page_count']} pages share signal {c['signal']} (overlap {c['overlap_pct']}%)",
        })

    # Sort: P0 first, then P1, then P2
    rank = {"P0": 0, "P1": 1, "P2": 2}
    findings.sort(key=lambda f: rank.get(f["severity"], 99))
    return findings


# ---------- markdown summary ----------

def _render_md(report: dict) -> str:
    lines = ["# Site-wide health audit", ""]
    lines.append(f"**Site:** {report['site']}  &middot;  "
                 f"**Pages analyzed:** {report['pages_analyzed']}  &middot;  "
                 f"**Audited:** {report['audited']}")
    lines.append("")

    sf = report.get("severity_findings") or []
    p0 = [f for f in sf if f["severity"] == "P0"]
    p1 = [f for f in sf if f["severity"] == "P1"]
    lines += [
        "## Severity counts",
        f"- **P0 (must-fix):** {len(p0)}",
        f"- **P1 (should-fix):** {len(p1)}",
        "",
    ]

    # Section per check
    b = report["broken_internal_links"]
    if b["count"]:
        lines += [
            "## Broken internal links",
            f"{b['count']} broken link(s) pointing to {b['unique_targets']} unique 404/5xx target(s).",
            "",
            "| Target | Status | Inbound | Sample anchors |",
            "|---|---|---|---|",
        ]
        for it in b["items"][:20]:
            anchors = ", ".join(s["anchor"][:30] for s in it["sample_sources"][:3]) or "-"
            lines.append(f"| {it['target']} | {it['status']} | {it['inbound_count']} | {anchors} |")
        if len(b["items"]) > 20:
            lines.append(f"_(+{len(b['items']) - 20} more in JSON)_")
        lines.append("")

    rc = report["redirect_chains"]
    if rc["count"]:
        lines += [
            "## Redirect chains",
            f"{rc['count']} chain(s) of 2+ hops; longest = {rc['longest_depth']} hops; "
            f"{rc['loops']} loop(s) detected.",
            "",
            "| Start | Final | Hops | Loop? |",
            "|---|---|---|---|",
        ]
        for c in rc["items"][:15]:
            lines.append(f"| {c['start']} | {c['final']} | {c['depth']} | "
                         f"{'**YES**' if c['loop'] else 'no'} |")
        lines.append("")

    cn = report["canonicals"]
    if cn["duplicates"]["count"] or cn["chained"]["count"] or cn["foreign"]["count"]:
        lines += ["## Canonical issues", ""]
        if cn["duplicates"]["count"]:
            lines.append(f"### Duplicate canonicals ({cn['duplicates']['count']})")
            lines.append("")
            for d in cn["duplicates"]["items"][:10]:
                lines.append(f"- **{d['canonical']}** is claimed by {d['count']} page(s):")
                for url in d["claimants"][:6]:
                    lines.append(f"  - {url}")
                lines.append("")
        if cn["chained"]["count"]:
            lines.append(f"### Canonical chains ({cn['chained']['count']})")
            lines.append("")
            for c in cn["chained"]["items"][:10]:
                lines.append(f"- {c['page_a']}  &rarr; {c['canon_a']}  &rarr; {c['canon_b']}")
                lines.append(f"  _Fix: {c['fix']}_")
            lines.append("")
        if cn["foreign"]["count"]:
            lines.append(f"### Foreign canonicals ({cn['foreign']['count']})")
            lines.append("")
            for f in cn["foreign"]["items"][:10]:
                lines.append(f"- {f['page']}  &rarr; off-domain canonical at {f['canonical_host']}")
            lines.append("")

    cb = report["cannibalization"]
    if cb["count"]:
        lines += [
            "## Cannibalization clusters",
            f"{cb['count']} cluster(s) of pages competing for the same primary signal.",
            "",
        ]
        for c in cb["items"][:15]:
            lines.append(f"### Signal: `{', '.join(c['signal'])}`  ({c['page_count']} pages, "
                         f"{c['overlap_pct']}% token overlap)")
            for p in c["pages"]:
                lines.append(f"- {p['url']}  _(title: {p['title'] or '-'})_")
            lines.append(f"_Fix: {c['fix_suggestion']}_")
            lines.append("")

    return "\n".join(lines) + "\n"


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--crawl", required=True, help="Path to crawl.json (from Internal Links crawl_sitemap.py)")
    ap.add_argument("--out", default="site_health.json", help="JSON output path")
    ap.add_argument("--md-out", default=None, help="Also write a markdown summary here")
    ap.add_argument("--site", default=None, help="Override the site URL in the report header "
                                                  "(otherwise inferred from the first page in crawl.json)")
    args = ap.parse_args()

    with open(args.crawl, encoding="utf-8") as f:
        crawl = json.load(f)
    pages = crawl.get("pages") or []
    if not pages:
        print("ERROR: crawl.json has no pages.", file=sys.stderr); sys.exit(1)

    site = args.site
    if not site:
        first_url = next((p.get("url") for p in pages if p.get("url")), None)
        if first_url:
            p = urlparse(first_url)
            site = f"{p.scheme}://{p.netloc}"

    print(f"Analyzing {len(pages)} pages from {site} ...", file=sys.stderr)

    broken = check_broken_internal_links(pages)
    chains = check_redirect_chains(pages)
    canon = check_canonicals(pages)
    cannibal = check_cannibalization(pages)

    severity = _classify(broken, chains, canon, cannibal)

    report = {
        "site":              site,
        "pages_analyzed":    len(pages),
        "audited":           crawl.get("crawled_at") or "n/a",
        "broken_internal_links": broken,
        "redirect_chains":   chains,
        "canonicals":        canon,
        "cannibalization":   cannibal,
        "severity_findings": severity,
    }

    Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Wrote {args.out}", file=sys.stderr)
    print(f"  P0: {sum(1 for s in severity if s['severity'] == 'P0')}  "
          f"P1: {sum(1 for s in severity if s['severity'] == 'P1')}", file=sys.stderr)
    print(f"  Broken internal links: {broken['count']} ({broken['unique_targets']} unique targets)", file=sys.stderr)
    print(f"  Redirect chains: {chains['count']} (longest {chains['longest_depth']}, loops {chains['loops']})", file=sys.stderr)
    print(f"  Canonical issues: dup={canon['duplicates']['count']}, "
          f"chained={canon['chained']['count']}, foreign={canon['foreign']['count']}", file=sys.stderr)
    print(f"  Cannibalization clusters: {cannibal['count']}", file=sys.stderr)

    if args.md_out:
        Path(args.md_out).write_text(_render_md(report), encoding="utf-8")
        print(f"Wrote markdown summary -> {args.md_out}", file=sys.stderr)


if __name__ == "__main__":
    main()
