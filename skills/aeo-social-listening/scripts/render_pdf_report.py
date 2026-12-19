#!/usr/bin/env python3
"""
Phase 4 (part 2) - Render the weekly social-listening PDF + executive markdown.

Reads the compiled XLSX + the discovery plan + brand profile and emits:
  - the PDF specified by --out (typically output/social_listening_report.pdf)
  - social_listening_executive_summary.md (next to --out, or via --exec-md)

Usage:
    python render_pdf_report.py \
        --xlsx output/social_listening.xlsx \
        --plan output/discovery_plan.json \
        --brand-profile output/brand_profile.json \
        --out output/social_listening_report.pdf
"""

import argparse
import json
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image,
                                Table, TableStyle, PageBreak)


ACTION_ORDER = ["engage_company", "engage_dummy", "amplify_company", "observe_only", "do_not_engage"]
ACTION_COLORS = {
    "engage_company":   "#4F81BD",
    "engage_dummy":     "#5CB6BA",
    "amplify_company":  "#63BE7B",
    "observe_only":     "#BFBFBF",
    "do_not_engage":    "#F8696B",
}


def _safe_text(s):
    """Strip emoji / arrows / box-drawing / pictographs that ReportLab's default
    Helvetica can't render. Helvetica covers Latin-1 + Latin Extended-A + a
    small set of common punctuation; everything else shows as a `[]` box.

    Country Bean test had Instagram titles like "no machine needed ■←■" where
    BLACK SQUARE (U+25A0) and LEFTWARDS ARROW (U+2190) rendered as boxes.
    Keep ASCII + Latin-1 + an explicit allowlist of the common punctuation
    (em-dash, curly quotes, ellipsis, etc.) and drop everything else.
    """
    if not s:
        return ""
    if not isinstance(s, str):
        s = str(s)
    # Explicit allowlist of non-Latin-1 codepoints that DO render in Helvetica
    # via the AdobeStandard glyph set (em-dash, en-dash, curly quotes, ellipsis,
    # bullet, middle dot, registered/trademark, etc.).
    ALLOW = {0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026,
             0x00B7, 0x00A0, 0x00A9, 0x00AE, 0x2122}
    out = []
    for ch in s:
        cp = ord(ch)
        if cp < 0x0100 and cp >= 0x20:                 # ASCII + Latin-1 printable
            out.append(ch)
        elif 0x0100 <= cp <= 0x017F:                   # Latin Extended-A
            out.append(ch)
        elif cp in ALLOW:
            out.append(ch)
        elif ch in ("\n", "\t"):
            out.append(" ")
        else:
            # Drop entirely (no replacement char) - keeping a space would just
            # leave conspicuous gaps where emojis used to be.
            pass
    cleaned = "".join(out)
    # Collapse runs of spaces created by stripped sequences
    import re as _re
    cleaned = _re.sub(r"\s+", " ", cleaned).strip()
    # Escape XML-special chars so Paragraph doesn't choke on raw < > &
    cleaned = (cleaned.replace("&", "&amp;")
                       .replace("<", "&lt;")
                       .replace(">", "&gt;"))
    return cleaned


def aggregate(df, plan):
    n = len(df)
    by_action = Counter(df.get("recommended_action", pd.Series([])).dropna())
    by_label = Counter(df.get("relevance_label", pd.Series([])).dropna())
    by_category = Counter(df.get("relevance_category", pd.Series([])).dropna())
    by_platform = Counter(df.get("platform", pd.Series([])).dropna())

    # Per-platform high/medium yield
    plat_yield = defaultdict(lambda: {"high": 0, "medium": 0})
    if "platform" in df.columns and "relevance_label" in df.columns:
        for _, r in df.iterrows():
            lab = r.get("relevance_label")
            if lab in plat_yield[r["platform"]]:
                plat_yield[r["platform"]][lab] += 1

    # Per-topic count
    topic_yield = Counter(df.get("topic", pd.Series([])).dropna())

    # Top 5 by score (deterministic tie-break on url so re-runs of the same data are stable)
    sort_keys = [k for k in ("relevance_score", "url") if k in df.columns]
    if sort_keys:
        df_sorted = df.sort_values(sort_keys, ascending=[False] + [True] * (len(sort_keys) - 1))
    else:
        df_sorted = df
    top5 = []
    for _, r in df_sorted.head(5).iterrows():
        top5.append({
            "platform": r.get("platform"),
            "title": r.get("title"),
            "url": r.get("url"),
            "category": r.get("relevance_category"),
            "action": r.get("recommended_action"),
            "score": r.get("relevance_score"),
            "reason": r.get("reason"),
        })

    return {
        "n": n,
        "by_action": by_action,
        "by_label": by_label,
        "by_category": by_category,
        "by_platform": by_platform,
        "plat_yield": dict(plat_yield),
        "topic_yield": topic_yield,
        "top5": top5,
    }


# ---------- charts ----------

def chart_action_donut(by_action, out_path):
    if not by_action: return
    items = [(a, by_action.get(a, 0)) for a in ACTION_ORDER if by_action.get(a)]
    if not items: return
    labels = [k for k, _ in items]
    values = [v for _, v in items]
    cols = [ACTION_COLORS[k] for k in labels]
    # Use a side legend instead of inline labels - small wedges (engage_company,
    # engage_dummy at 1-2 results each) had their labels stacking on top of one
    # another in the inline-label version. Side legend is unambiguous.
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    wedges, _ = ax.pie(values, labels=None, startangle=90,
                       wedgeprops=dict(width=0.4), colors=cols)
    total = sum(values) or 1
    legend_labels = [f"{lab} - {v} ({100*v/total:.0f}%)" for lab, v in zip(labels, values)]
    ax.legend(wedges, legend_labels, loc="center left", bbox_to_anchor=(1.0, 0.5),
              fontsize=10, frameon=False)
    ax.set_title("This week by recommended action")
    plt.tight_layout(); fig.savefig(out_path, dpi=130, bbox_inches="tight"); plt.close(fig)


def chart_category_bar(by_category, out_path):
    if not by_category: return
    items = sorted(by_category.items(), key=lambda kv: -kv[1])[:12]
    if not items: return
    labels = [k for k, _ in items]
    values = [v for _, v in items]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh(labels, values, color="#5CB6BA", edgecolor="black")
    ax.set_xlabel("# posts")
    ax.set_title("Posts by relevance_category")
    ax.invert_yaxis()
    plt.tight_layout(); fig.savefig(out_path, dpi=130); plt.close(fig)


def chart_platform_stack(plat_yield, out_path):
    if not plat_yield: return
    plats = sorted(plat_yield.keys())
    high = [plat_yield[p].get("high", 0) for p in plats]
    med = [plat_yield[p].get("medium", 0) for p in plats]
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.bar(plats, high, color="#63BE7B", label="high")
    ax.bar(plats, med, bottom=high, color="#FFEB84", label="medium")
    ax.set_ylabel("# posts (after filter)")
    ax.set_title("Per-platform yield (high vs medium relevance)")
    ax.legend()
    plt.tight_layout(); fig.savefig(out_path, dpi=130); plt.close(fig)


def chart_topic_yield(topic_yield, out_path):
    if not topic_yield: return
    items = topic_yield.most_common(12)
    labels = [k[:50] for k, _ in items]
    values = [v for _, v in items]
    fig, ax = plt.subplots(figsize=(7, max(3, 0.4 * len(items) + 1)))
    ax.barh(labels, values, color="#BDD7EE", edgecolor="black")
    ax.set_xlabel("# relevant posts")
    ax.set_title("Per-topic yield this week")
    ax.invert_yaxis()
    plt.tight_layout(); fig.savefig(out_path, dpi=130); plt.close(fig)


# ---------- PDF ----------

def build_pdf(out_path, df, agg, plan, brand_profile, charts):
    doc = SimpleDocTemplate(out_path, pagesize=LETTER,
                            leftMargin=0.6 * inch, rightMargin=0.6 * inch,
                            topMargin=0.6 * inch, bottomMargin=0.6 * inch)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="H1Big", parent=styles["Heading1"], fontSize=20, leading=24, spaceAfter=8))
    styles.add(ParagraphStyle(name="Sub", parent=styles["Normal"], fontSize=11, textColor=colors.grey, spaceAfter=12))
    styles.add(ParagraphStyle(name="Big", parent=styles["Normal"], fontSize=14, leading=18, spaceAfter=6))
    styles.add(ParagraphStyle(name="Small", parent=styles["Normal"], fontSize=8, leading=10))
    styles.add(ParagraphStyle(name="Cell", parent=styles["Normal"],
                               fontSize=9, leading=11, spaceBefore=0, spaceAfter=0))

    story = []
    target = (brand_profile.get("brand_name")
              or ((brand_profile.get("target_brand") or {}).get("name"))
              or "Brand")
    today = datetime.now().strftime("%Y-%m-%d")
    after_date = plan.get("after_date") or "n/a"
    window_days = plan.get("window_days") or "?"

    # Section 1 - Summary
    story.append(Paragraph(f"AEO Social Listening - {target}", styles["H1Big"]))
    story.append(Paragraph(
        f"Generated: {today}  ·  Window: last {window_days} days (after:{after_date})  ·  "
        f"Relevant posts: {agg['n']}  ·  "
        f"Engines: apidojo/google-search-scraper",
        styles["Sub"]))

    summary_line = "  ·  ".join(f"{k}: {agg['by_action'].get(k, 0)}" for k in ACTION_ORDER)
    story.append(Paragraph(f"<b>Action breakdown:</b>  {summary_line}", styles["Big"]))

    story.append(Paragraph("<b>Top 5 to act on this week:</b>", styles["Cell"]))
    if agg["top5"]:
        rows = [[Paragraph("<b>#</b>", styles["Cell"]),
                 Paragraph("<b>Platform</b>", styles["Cell"]),
                 Paragraph("<b>Title</b>", styles["Cell"]),
                 Paragraph("<b>Category</b>", styles["Cell"]),
                 Paragraph("<b>Action</b>", styles["Cell"]),
                 Paragraph("<b>Score</b>", styles["Cell"])]]
        for i, r in enumerate(agg["top5"], 1):
            # Strip non-printable / cp1252-incompatible chars (emoji, control codes)
            # - Country Bean run had Instagram titles like "■←■" that rendered as
            # broken glyph-boxes in the PDF.
            title = _safe_text(r.get("title") or "")
            rows.append([
                Paragraph(str(i), styles["Cell"]),
                Paragraph(str(r.get("platform") or ""), styles["Cell"]),
                Paragraph(title, styles["Cell"]),
                Paragraph(str(r.get("category") or ""), styles["Cell"]),
                Paragraph(str(r.get("action") or ""), styles["Cell"]),
                Paragraph(str(r.get("score") or ""), styles["Cell"]),
            ])
        t = Table(rows, colWidths=[0.3*inch, 0.7*inch, 3.0*inch, 1.3*inch, 1.0*inch, 0.6*inch],
                  repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                               ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 3),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                               ("TOPPADDING", (0, 0), (-1, -1), 3),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        story.append(t)

    story.append(PageBreak())

    # Section 2 - Charts (each titled, full breathing room)
    story.append(Paragraph("This week at a glance", styles["Heading1"]))
    chart_titles = {
        "action_donut":   "1. Recommended action breakdown",
        "category_bar":   "2. Posts by relevance category",
        "platform_stack": "3. Per-platform yield (high vs medium)",
        "topic_yield":    "4. Per-topic yield",
    }
    chart_items = [k for k in ["action_donut", "category_bar", "platform_stack", "topic_yield"]
                   if charts.get(k)]
    for idx, key in enumerate(chart_items):
        story.append(Paragraph(chart_titles.get(key, key), styles["Sub"]))
        story.append(Image(charts[key], width=6.8*inch, height=4.0*inch, kind="proportional"))
        if idx < len(chart_items) - 1:
            story.append(Spacer(1, 14))
    story.append(PageBreak())

    # Section 3 - The action queue (one table, paginated by ReportLab; header repeats)
    story.append(Paragraph("Action queue (sorted: engage -> observe)", styles["Heading1"]))
    if not df.empty:
        rows = [[Paragraph("<b>Action</b>", styles["Cell"]),
                 Paragraph("<b>Plat</b>", styles["Cell"]),
                 Paragraph("<b>Sc</b>", styles["Cell"]),
                 Paragraph("<b>Title / URL</b>", styles["Cell"]),
                 Paragraph("<b>Reason</b>", styles["Cell"])]]
        for _, r in df.head(40).iterrows():
            title_url_cell = (
                f"<b>{_safe_text(str(r.get('title') or ''))[:160]}</b><br/>"
                f"<font color='#666' size='7'>{_safe_text(str(r.get('url') or ''))[:140]}</font>"
            )
            rows.append([
                Paragraph(str(r.get("recommended_action") or ""), styles["Cell"]),
                Paragraph(str(r.get("platform") or ""), styles["Cell"]),
                Paragraph(str(r.get("relevance_score") or ""), styles["Cell"]),
                Paragraph(title_url_cell, styles["Cell"]),
                Paragraph(_safe_text(str(r.get("reason") or "")), styles["Cell"]),
            ])
        t = Table(rows, colWidths=[1.0*inch, 0.55*inch, 0.4*inch, 2.85*inch, 2.1*inch],
                  repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                               ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 3),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                               ("TOPPADDING", (0, 0), (-1, -1), 3),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        story.append(t)
    story.append(PageBreak())

    # Section 4 - Per-platform breakdown - Table form, denser
    if agg["plat_yield"]:
        story.append(Paragraph("Per-platform breakdown", styles["Heading1"]))
        rows = [[Paragraph("<b>Platform</b>", styles["Cell"]),
                 Paragraph("<b>Relevant posts</b>", styles["Cell"]),
                 Paragraph("<b>High / Med</b>", styles["Cell"]),
                 Paragraph("<b>Top categories</b>", styles["Cell"])]]
        for plat, counts in sorted(agg["plat_yield"].items(), key=lambda kv: -(kv[1].get("high", 0) + kv[1].get("medium", 0))):
            total = counts.get("high", 0) + counts.get("medium", 0)
            in_plat_cats = Counter(df[df["platform"] == plat]["relevance_category"].dropna())
            top3 = ", ".join(f"{c} ({n})" for c, n in in_plat_cats.most_common(4)) or "-"
            rows.append([
                Paragraph(f"<b>{plat}</b>", styles["Cell"]),
                Paragraph(f"{total}", styles["Cell"]),
                Paragraph(f"{counts.get('high', 0)} / {counts.get('medium', 0)}", styles["Cell"]),
                Paragraph(top3, styles["Cell"]),
            ])
        t = Table(rows, colWidths=[1.0*inch, 1.2*inch, 1.2*inch, 3.5*inch], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                               ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 4),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                               ("TOPPADDING", (0, 0), (-1, -1), 3),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        story.append(t)
        story.append(PageBreak())

    # Section 5 - Per-topic breakdown - denser, with breakdown of top categories
    if agg["topic_yield"]:
        story.append(Paragraph("Per-topic breakdown", styles["Heading1"]))
        rows = [[Paragraph("<b>Topic</b>", styles["Cell"]),
                 Paragraph("<b>Posts</b>", styles["Cell"]),
                 Paragraph("<b>Top action</b>", styles["Cell"]),
                 Paragraph("<b>Top categories</b>", styles["Cell"])]]
        for topic, n in agg["topic_yield"].most_common(20):
            sub = df[df["topic"] == topic]
            top_action = Counter(sub["recommended_action"].dropna()).most_common(1)
            ta = top_action[0][0] if top_action else "-"
            top_cats = Counter(sub["relevance_category"].dropna()).most_common(3)
            cats_str = ", ".join(f"{c} ({k})" for c, k in top_cats) or "-"
            rows.append([
                Paragraph(_safe_text(topic), styles["Cell"]),
                Paragraph(str(n), styles["Cell"]),
                Paragraph(ta, styles["Cell"]),
                Paragraph(cats_str, styles["Cell"]),
            ])
        t = Table(rows, colWidths=[2.5*inch, 0.6*inch, 1.2*inch, 2.6*inch], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                               ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 3),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                               ("TOPPADDING", (0, 0), (-1, -1), 3),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        story.append(t)
        story.append(PageBreak())

    # Section 6 - Methodology - denser, table form
    story.append(Paragraph("Methodology", styles["Heading1"]))
    n_topics = len(plan.get("topics") or [])
    n_plats = len(plan.get("selected_platforms") or [])
    n_queries = sum(len(t.get("queries") or []) for t in plan.get("topics") or [])
    method_rows = [
        ["Window",            f"{window_days} days  (after:{after_date})"],
        ["SERP engine",       "apidojo/google-search-scraper, first page only (10 results/query)"],
        ["Plan",              f"{n_topics} topics x {n_plats} platforms = {n_queries} queries fired"],
        ["Selected platforms", ", ".join(p.get("platform", "") for p in (plan.get("selected_platforms") or [])) or "n/a"],
        ["Relevant posts (after filter + dedup)", str(agg["n"])],
        ["Action breakdown",  ", ".join(f"{k}={agg['by_action'].get(k, 0)}" for k in ACTION_ORDER)],
        ["Label distribution", ", ".join(f"{k}={v}" for k, v in agg["by_label"].most_common()) or "n/a"],
        ["Top categories",    ", ".join(f"{c}={n}" for c, n in agg["by_category"].most_common(5)) or "n/a"],
    ]
    rows = [[Paragraph(f"<b>{k}</b>", styles["Cell"]),
             Paragraph(str(v), styles["Cell"])] for k, v in method_rows]
    t = Table(rows, colWidths=[2.0*inch, 4.9*inch])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
                           ("LEFTPADDING", (0, 0), (-1, -1), 4),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                           ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story.append(t)
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "Each result classified by an LLM judge using the rubric in "
        "<font face='Courier'>references/relevance-categories.md</font> and "
        "<font face='Courier'>recommended-actions.md</font>. "
        "Safety guardrails in <font face='Courier'>references/safety-guardrails.md</font> "
        "are enforced by the classifier prompt + post-classification validator.",
        styles["Small"]))

    doc.build(story)


def write_executive_md(path, agg, plan, brand_profile):
    target = (brand_profile.get("brand_name")
              or ((brand_profile.get("target_brand") or {}).get("name"))
              or "Brand")
    today = datetime.now().strftime("%Y-%m-%d")
    after_date = plan.get("after_date") or "n/a"
    window_days = plan.get("window_days") or "?"

    lines = [
        f"# AEO Social Listening - Executive Summary - {target}",
        "",
        f"**Generated:** {today}  &middot;  "
        f"**Window:** last {window_days} days (after:{after_date})  &middot;  "
        f"**Relevant posts (after filter + dedup):** {agg['n']}",
        "",
        "## Headline",
        "",
        "| Action | This week |",
        "|---|---|",
    ]
    for k in ACTION_ORDER:
        v = agg["by_action"].get(k, 0)
        lines.append(f"| `{k}` | {v} |")

    # Per-platform yield
    if agg.get("plat_yield"):
        lines += ["", "## Per-platform yield"]
        lines += ["", "| Platform | High | Medium | Total | Top categories |",
                  "|---|---|---|---|---|"]
        for plat, counts in sorted(agg["plat_yield"].items(),
                                    key=lambda kv: -(kv[1].get("high", 0) + kv[1].get("medium", 0))):
            high = counts.get("high", 0)
            med = counts.get("medium", 0)
            top_cats = "n/a"  # Filled by main() after passing df; left simple here.
            lines.append(f"| {plat} | {high} | {med} | {high + med} | _(see PDF for category breakdown)_ |")

    # Top categories
    if agg.get("by_category"):
        cats = agg["by_category"].most_common(6)
        lines += ["", "**Top relevance categories:** " +
                  ", ".join(f"`{c}` ({n})" for c, n in cats)]

    # Top 5 posts to act on
    lines += ["", "## Top 5 to act on this week"]
    for i, r in enumerate(agg["top5"], 1):
        title = _safe_text(r.get("title") or "")[:160]
        reason = _safe_text(r.get("reason") or "")[:280]
        lines.append(f"{i}. **[`{r.get('action')}`]** ({r.get('score')})  "
                     f"&middot; **{r.get('platform')}**  &middot; {title}")
        lines.append(f"   <{r.get('url') or ''}>")
        lines.append(f"   _{reason}_")
        lines.append("")

    # Plan summary
    n_topics = len(plan.get("topics") or [])
    n_plats = len(plan.get("selected_platforms") or [])
    n_queries = sum(len(t.get("queries") or []) for t in plan.get("topics") or [])
    lines += [
        "## Methodology",
        f"- **Plan:** {n_topics} topics x {n_plats} platforms = **{n_queries} queries fired** via `apidojo/google-search-scraper` (first page only).",
        f"- **Selected platforms:** "
        + (", ".join(p.get("platform", "") for p in (plan.get("selected_platforms") or [])) or "n/a"),
        f"- **Filter threshold:** posts below the relevance floor and any tagged `irrelevant` were dropped at compile time.",
    ]

    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--brand-profile", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--exec-md", default=None)
    args = ap.parse_args()

    df = pd.read_excel(args.xlsx, sheet_name=0)
    with open(args.brand_profile, encoding="utf-8") as f:
        brand_profile = json.load(f)
    with open(args.plan, encoding="utf-8") as f:
        plan = json.load(f)

    agg = aggregate(df, plan)

    with tempfile.TemporaryDirectory() as tmp:
        charts = {}
        chart_action_donut(agg["by_action"], f"{tmp}/action_donut.png")
        charts["action_donut"] = f"{tmp}/action_donut.png" if agg["by_action"] else None
        chart_category_bar(agg["by_category"], f"{tmp}/category_bar.png")
        charts["category_bar"] = f"{tmp}/category_bar.png" if agg["by_category"] else None
        chart_platform_stack(agg["plat_yield"], f"{tmp}/platform_stack.png")
        charts["platform_stack"] = f"{tmp}/platform_stack.png" if agg["plat_yield"] else None
        chart_topic_yield(agg["topic_yield"], f"{tmp}/topic_yield.png")
        charts["topic_yield"] = f"{tmp}/topic_yield.png" if agg["topic_yield"] else None

        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        build_pdf(args.out, df, agg, plan, brand_profile, charts)

    exec_md = args.exec_md or str(Path(args.out).parent / "social_listening_executive_summary.md")
    write_executive_md(exec_md, agg, plan, brand_profile)

    print(f"Wrote {args.out} and {exec_md}", file=sys.stderr)


if __name__ == "__main__":
    main()
