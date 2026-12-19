#!/usr/bin/env python3
"""Generate one rich topic brief per cluster.

Reads:
  output/clusters.json     (from cluster.py)
  output/probed.json       (from probe_serps.py)
  output/candidates.json   (from ingest_signals.py)

Writes:
  output/topics/<slug>.md  - one rich topic brief per cluster
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path


def slugify(s):
    s = re.sub(r"[^a-z0-9\s-]", "", (s or "").lower())
    s = re.sub(r"\s+", "-", s).strip("-")
    return s[:60] or "topic"


def detect_intent(head_term, members):
    text = " ".join([head_term] + (members or [])).lower()
    if any(t in text for t in (" vs ", " comparison", " best ", " review", " alternative")):
        return "commercial_investigation"
    if any(text.startswith(t) for t in ("how ", "what ", "why ", "when ", "where ", "who ")):
        return "informational"
    if any(t in text for t in ("buy", "price", "for sale", "deal", "discount")):
        return "transactional"
    if any(t in text for t in ("login", "official", "homepage", "download")):
        return "navigational"
    return "informational"


def extract_voice_cues(brand_md):
    """Pull a few signal-rich sentences from the brand doc."""
    if not brand_md:
        return []
    cues = []
    for header in re.finditer(r"^#+\s*(.*?)\s*$", brand_md, re.MULTILINE):
        title = header.group(1).lower()
        if not any(t in title for t in ("voice", "tone", "personality", "principles", "avoid", "messaging")):
            continue
        start = header.end()
        nxt = re.search(r"^#+\s", brand_md[start:], re.MULTILINE)
        end = start + (nxt.start() if nxt else len(brand_md) - start)
        section = brand_md[start:end].strip()
        bullets = re.findall(r"^[\s]*[-*]\s+(.+)$", section, re.MULTILINE)
        if bullets:
            cues.extend([f"({header.group(1).strip()}) {b.strip()}" for b in bullets[:6]])
    return cues[:8]


def extract_audience_summary(icp_md):
    """First paragraph under an Audience / ICP / Target / Customer heading.
    Iterates over every matching heading and returns the first one whose body
    is non-whitespace."""
    if not icp_md:
        return None
    # Allow optional numbering like "## 2. Audience" or "### 1.1 ICP profile",
    # which the company-doc ICP template uses. The previous regex `^#+\s*aud..`
    # only matched headings where the keyword was the *first* token after `#`.
    pattern = re.compile(
        r"^#+\s*(?:\d+(?:\.\d+)*\.?\s+)?"
        r"(?:audience|icp|target|customer|buyer|persona)s?\b.*?$([\s\S]*?)(?=^#+\s|\Z)",
        re.IGNORECASE | re.MULTILINE,
    )
    heading_metadata_re = re.compile(
        r"^\s*(?:>\s*)?(?:_+\s*)?"
        r"(last\s+updated|updated|version|status|owner|reviewed|template|date)\s*[:\-]",
        re.IGNORECASE,
    )
    for m in pattern.finditer(icp_md):
        body = (m.group(1) or "").strip()
        if not body:
            continue
        # Skip bodies that are nothing but a metadata line. The doc title
        # `# 01 ICP` matches the keyword pattern, but its body is just the
        # `_Last updated: ..._` line and not a real audience description.
        non_meta = [ln for ln in body.splitlines()
                    if ln.strip() and not heading_metadata_re.match(ln.strip("_*> "))]
        if not non_meta:
            continue
        body = "\n".join(non_meta).strip()
        return (body[:400] + "...") if len(body) > 400 else body
    # Last-resort fallback: first paragraph that isn't a heading or a metadata
    # line. Filter out version/update lines like "Last updated: 2026-05-01"
    # which sit at the top of the company doc templates and were being
    # mistakenly returned as the audience summary.
    metadata_re = re.compile(
        r"^\s*(?:>\s*)?(?:_+\s*)?"
        r"(last\s+updated|updated|version|status|owner|reviewed|template|"
        r"see also|\*\*last updated|date)\s*[:\-]",
        re.IGNORECASE,
    )
    for p in icp_md.split("\n\n"):
        p = p.strip()
        if not p or p.startswith("#"):
            continue
        if metadata_re.match(p):
            continue
        # Strip simple emphasis wrappers so a line like "_Last updated: ..._"
        # the metadata filter missed still gets a chance to be skipped.
        cleaned = p.strip("_*> ")
        if metadata_re.match(cleaned):
            continue
        return (p[:400] + "...") if len(p) > 400 else p
    return None


def synthesize_why(head_term, members, candidate_meta):
    """One-paragraph synthesis of upstream signals."""
    sources = set()
    notes = []
    ahrefs_vol = ahrefs_kd = None
    gsc_pos = gsc_impr = None
    aeo_priority = None
    decay_url = None
    cannibal = None

    for kw in [head_term] + (members or []):
        m = candidate_meta.get(" ".join((kw or "").split()).lower()) or {}
        for s in m.get("sources") or []:
            sources.add({"aeo_01": "brand_visibility", "aeo_02": "content_gaps"}.get(s, s))
        if ahrefs_vol is None and m.get("ahrefs_volume") is not None:
            ahrefs_vol = m["ahrefs_volume"]
        if ahrefs_kd is None and m.get("ahrefs_kd") is not None:
            ahrefs_kd = m["ahrefs_kd"]
        if gsc_pos is None and m.get("gsc_position") is not None:
            gsc_pos = m["gsc_position"]
        if gsc_impr is None and m.get("gsc_impressions") is not None:
            gsc_impr = m["gsc_impressions"]
        if not aeo_priority and m.get("aeo_priority"):
            aeo_priority = m["aeo_priority"]
        if not decay_url and m.get("decay_url"):
            decay_url = m["decay_url"]
        if not cannibal and m.get("cannibal_urls"):
            cannibal = m["cannibal_urls"]

    if "gsc_decay" in sources and decay_url:
        notes.append(f"**Refresh, don't rewrite.** `{decay_url}` is decaying. "
                     f"AI engines cite content updated <30 days far more often.")
    if "gsc_striking" in sources and gsc_pos is not None:
        impr_str = f"{int(gsc_impr)} impressions" if gsc_impr else "healthy impressions"
        notes.append(f"**Striking distance:** ranks position **{gsc_pos:g}** with {impr_str}; "
                     f"a focused rewrite typically converts ~5x more clicks.")
    if "gsc_cannibal" in sources and cannibal:
        notes.append(f"**Cannibalization:** two URLs compete (`{cannibal}`). "
                     f"Consolidate into one canonical page or differentiate intent.")
    if "brand_visibility" in sources and (aeo_priority in ("Critical", "High")):
        notes.append(f"**AEO gap (priority: {aeo_priority}):** brand is invisible or weak in "
                     f"AI-engine answers; high citation-uplift potential.")
    if "content_gaps" in sources:
        notes.append(f"**AEO content recommendation flagged this query** "
                     f"({aeo_priority or 'Medium'} priority).")
    if "ahrefs_content_gap" in sources:
        vol_str = f"~{int(ahrefs_vol)}/mo" if ahrefs_vol is not None else "unknown volume"
        kd_str = f"KD {int(ahrefs_kd)}" if ahrefs_kd is not None else "KD unknown"
        notes.append(f"**Content gap vs competitors:** {vol_str}, {kd_str}. "
                     f">=1 competitor ranks top-10, we don't.")
    if not notes:
        notes.append("Surfaced via manual seed / keyword list.")
    return "\n".join(f"- {n}" for n in notes)


def build_brief(cluster, probed_index, candidate_meta, icp_md, brand_md):
    head = cluster["head_term"]
    members = cluster.get("members") or []

    paa = []
    common_h2 = Counter()
    competing_domains = Counter()
    word_counts = []
    stale_top_count = 0
    oldest_age_days = None
    for kw in [head] + members:
        p = probed_index.get(kw) or {}
        for q in p.get("people_also_ask") or []:
            if q and q not in paa:
                paa.append(q)
        for h in p.get("common_h2") or []:
            common_h2[h] += 1
        for d in p.get("top_domains") or []:
            competing_domains[d] += 1
        if p.get("avg_word_count"):
            word_counts.append(p["avg_word_count"])
        if p.get("stale_top_count"):
            stale_top_count = max(stale_top_count, p["stale_top_count"])
        if p.get("oldest_top_age_days") is not None:
            oldest_age_days = (max(oldest_age_days, p["oldest_top_age_days"])
                               if oldest_age_days is not None else p["oldest_top_age_days"])

    target_words = (int(max(800, (sum(word_counts) / len(word_counts)) * 1.1))
                    if word_counts else 1200)
    intent = detect_intent(head, members)
    voice_cues = extract_voice_cues(brand_md)
    audience = extract_audience_summary(icp_md)

    if paa and intent == "informational":
        schema = "`Article` + `FAQPage` (wire each PAA question as Question/Answer)"
    elif intent == "transactional":
        schema = "`Product` + `Offer` (price + availability required for rich-result eligibility)"
    elif intent == "commercial_investigation":
        schema = "`Article` + `Review` / `AggregateRating` (only if real review data exists)"
    else:
        schema = "`Article`"

    L = []
    L.append(f"# Topic Brief - {head}\n")
    L.append(f"_Cluster of {len(members)} related queries · intent: **{intent}** · "
             f"target ~{target_words} words_\n")

    L.append("## Why this topic\n")
    L.append(synthesize_why(head, members, candidate_meta))
    L.append("")

    if audience:
        L.append("## Audience (from ICP)\n")
        L.append(audience)
        L.append("")

    if voice_cues:
        L.append("## Brand voice cues\n")
        for c in voice_cues:
            L.append(f"- {c}")
        L.append("")

    L.append("## Working titles (pick one)\n")
    L.append(f"- {head.title()}: A Practical Guide")
    L.append(f"- {head.title()} - What Actually Works")
    L.append(f"- How to {head.title()} (Step by Step)")
    L.append("")

    L.append("## Meta description\n")
    L.append(f"_~155 chars; lead with the answer, include `{head}` once, no brand name first._\n")

    L.append("## URL slug\n")
    L.append(f"`/{slugify(head)}/`\n")

    L.append("## Recommended outline\n")
    L.append("```")
    L.append(f"# {head.title()}")
    if intent == "informational":
        L.append("")
        L.append("## TL;DR  (40-60 words; this is what AI engines cite)")
    h2_themes = [h for h, c in common_h2.most_common(6)]
    for h in h2_themes:
        L.append("")
        L.append(f"## {h}")
    if paa:
        L.append("")
        L.append("## Frequently asked questions")
        for q in paa[:6]:
            L.append(f"### {q}")
    L.append("")
    L.append("## Conclusion / next step")
    L.append("```\n")

    L.append("## Things to cover\n")
    if h2_themes:
        L.append("Drawn from the SERP top-10's common H2 themes:")
        for h in h2_themes:
            L.append(f"- {h}")
    else:
        L.append("- (Run probe_serps.py with `--enrich-pages` to populate this section.)")
    if paa:
        L.append("\nFrom Google's People Also Ask. Answer each in 40-80 word self-contained paragraphs:")
        for q in paa[:8]:
            L.append(f"- {q}")
    L.append("")

    L.append("## Keywords\n")
    L.append(f"- **Primary:** `{head}`")
    if members:
        L.append("- **Secondary** (cluster members; absorb semantically, do not stuff):")
        for m in members[:12]:
            L.append(f"  - {m}")
        if len(members) > 12:
            L.append(f"  - ... +{len(members) - 12} more")
    L.append("")

    L.append("## Internal-link slots\n")
    L.append("Add 3-5 internal links inside the body. Suggested targets (the writer "
             "must replace each placeholder with a real URL from the published sitemap):")
    L.append("")
    # Suggest links based on cluster siblings + any GSC striking-distance pages we have
    striking_urls = sorted({m.get("gsc_target_url") for kw in [head] + members
                             for m in [(candidate_meta.get(" ".join((kw or "").split()).lower()) or {})]
                             if m.get("gsc_target_url")})
    if striking_urls:
        for u in list(striking_urls)[:3]:
            L.append(f"- -> `{u}` (existing page at striking-distance for a cluster keyword; "
                     f"reciprocal link helps both)")
    L.append("- -> `[pillar page on parent topic]` using anchor like \"" + head + "\"")
    L.append("- -> `[supporting cluster article]` covering one of the secondary keywords")
    if intent == "commercial_investigation":
        L.append("- -> `[product page or pricing page]` - buyers in this intent often need it within reach")
    L.append("")

    L.append("## Top competing domains\n")
    if competing_domains:
        for d, c in competing_domains.most_common(6):
            L.append(f"- {d} (in {c} of the cluster's SERPs)")
    else:
        L.append("_(no SERP probe data - re-run probe_serps.py)_")
    L.append("")

    # Always emit Freshness section. Empty data = explicit note, never silently dropped.
    L.append("## Freshness opportunity\n")
    if stale_top_count or (oldest_age_days and oldest_age_days > 365):
        L.append(f"- {stale_top_count} of the top-10 results are >1 year old "
                 f"(oldest ~{oldest_age_days} days). A clearly fresher, more thorough page "
                 f"is the highest-leverage angle.")
    elif oldest_age_days is not None:
        L.append(f"- Top-10 results are reasonably fresh (oldest ~{oldest_age_days} days). "
                 f"Freshness is not a key differentiator here; lead with depth or angle instead.")
    else:
        L.append("- _(no freshness signal - re-run probe_serps.py with `--enrich-pages` "
                 "to populate this section.)_")
    L.append("")

    L.append("## Schema to add\n")
    L.append(f"- {schema}\n")

    L.append("## Direction notes\n")
    L.append("- Open with a 40-80 word direct answer (TL;DR). AI Overviews and answer engines "
             "lift this paragraph.")
    L.append("- Prefer concrete examples + numbers over generalities.")
    if intent == "commercial_investigation":
        L.append("- Include a comparison table; readers in this intent want side-by-side, not prose.")
    if intent == "informational":
        L.append("- Each FAQ answer should stand alone. Do not reference \"as discussed above\".")
    L.append("- Match cluster heads in H1; do not append the brand name to titles.")
    L.append("")

    # Always emit Things-to-avoid. Voice-cue-derived list when available, else generic guardrails.
    L.append("## Things to avoid\n")
    if voice_cues:
        L.append("- Anything contradicting the brand voice cues above.")
    L.append("- Marketing-style adjectives (\"powerful\", \"seamless\", \"best-in-class\") "
             "unless the brand voice explicitly allows them.")
    L.append("- Em-dashes used as commas. Use periods or commas instead.")
    L.append("- Generic intros (\"In this article, we'll cover...\"). Lead with the answer.")
    if not voice_cues:
        L.append("- _(brand-voice cues not available - load `02-Brand.md` so future briefs "
                 "carry brand-specific guardrails.)_")
    L.append("")

    L.append("## Hand-off\n")
    L.append("1. Pass this brief to **Article Writer** to produce the article.")
    L.append("2. Once shipped:")
    L.append("   - Add the URL to **Content Gaps `output/shipped.csv`**.")
    L.append("   - Run **Schema Builder** on the published URL.")
    L.append("   - Run **Internal Links** to wire it into the link graph.")
    L.append("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clusters", required=True)
    ap.add_argument("--probed", required=True)
    ap.add_argument("--candidates", required=True,
                    help="ingest_signals.py output (carries metadata + brand_context)")
    ap.add_argument("--out-dir", default="output/topics/")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    clusters_data = json.loads(Path(args.clusters).read_text(encoding="utf-8"))

    probed_index = {}
    if Path(args.probed).exists():
        for item in (json.loads(Path(args.probed).read_text(encoding="utf-8")).get("probed") or []):
            probed_index[item.get("keyword")] = item

    cdata = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
    candidate_meta = cdata.get("metadata") or {}
    brand_context = cdata.get("brand_context") or {}
    icp_md = brand_context.get("icp_md")
    brand_md = brand_context.get("brand_md")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    clusters = clusters_data.get("clusters") or []
    if args.limit:
        clusters = clusters[: args.limit]

    n = 0
    for cluster in clusters:
        head = cluster["head_term"]
        brief = build_brief(cluster, probed_index, candidate_meta, icp_md, brand_md)
        path = out_dir / f"{slugify(head)}.md"
        path.write_text(brief, encoding="utf-8")
        n += 1
    print(f"Wrote {n} topic briefs to {out_dir}/", file=sys.stderr)
    if not (icp_md or brand_md):
        print("note: no ICP / brand markdown was passed to ingest_signals - briefs will lack "
              "audience and voice sections. Pass --icp-md / --brand-md next time.",
              file=sys.stderr)


if __name__ == "__main__":
    main()
