#!/usr/bin/env python3
"""Build a portable buyer report from reviewed OpenAEO evidence, using only stdlib."""

import argparse
import base64
import csv
import io
import json
import re
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def h(value):
    return escape(str(value).replace(chr(8212), " - "))


def host(url):
    try:
        u = urlsplit(url)
        if u.scheme in ("http", "https") and u.hostname and not u.username and not u.password:
            return re.sub("^www[.]", "", u.hostname)
    except ValueError:
        pass
    return ""


def link(url, label):
    if not host(url):
        return h(label)
    return f'<a href="{h(url)}" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">{h(label)} ↗</a>'


def answer(folder, engine, key):
    p = (folder / "answers" / engine / (key + ".md")).resolve()
    if (folder / "answers").resolve() not in p.parents:
        raise ValueError("Invalid answer path")
    return p.read_text(encoding="utf-8") if p.is_file() else ""


def read_scores(folder, brand):
    data = load(folder / "results.json")
    if data["brand"] != brand["brand"]:
        raise ValueError("Brand and scores disagree")
    for a in data["answers"]:
        rec = a["recommended"]
        if isinstance(rec, list):
            rec = a.get("recommended_as_matched", rec)
            if not all(isinstance(x, str) and x.strip() for x in rec):
                raise ValueError("Review the ordered company names")
            rec = list(dict.fromkeys(rec))
        yield {
            "q": a["id"],
            "engine": a["engine"],
            "question": a["prompt"],
            "intent": a["type"],
            "words": a["words"],
            "kind": "brand" if a["type"] == "branded" or a["id"].startswith("b") else "ai",
            "named": a["brand_named"],
            "owned": a["own_site_cited"],
            "urls": a["cited_urls"],
            "pick": None if rec is None else brand["brand"] in rec,
            "order": rec,
            "text": answer(folder, a["engine"], a["id"]),
        }
    if (folder / "search.json").exists():
        for a in load(folder / "search.json"):
            links = [v["url"] for v in a.get("serp_results", []) if host(v.get("url", ""))]
            if not links:
                continue
            domain = brand["domain"].lower().removeprefix("www.")
            yield {
                "q": re.sub("^Q", "p", a["query_id"]),
                "engine": a["engine"],
                "question": a["query_tested"],
                "kind": "search",
                "words": "",
                "intent": "",
                "urls": links,
                "text": "",
                "named": None,
                "pick": None,
                "order": None,
                "owned": any(host(l) == domain or host(l).endswith("." + domain) for l in links),
            }


def pct(n, d):
    return f"{100 * n / d:.1f}%".replace(".0%", "%") if d else "N/A"


def bar(n, d):
    return f'<span class="track"><i style="width:{100 * n / d if d else 0:.2f}%"></i></span>'


def count(rows, key):
    return sum(r[key] is True for r in rows)


def table(head, rows, cls=""):
    return (
        f'<div class="scroll"><table class="{cls}"><thead><tr>'
        + "".join(f'<th scope="col">{h(t)}</th>' for t in head)
        + "</tr></thead><tbody>"
        + "".join("<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>" for row in rows)
        + "</tbody></table></div>"
    )


def state(r):
    if r["kind"] != "ai":
        return ("link", "Site linked") if r["owned"] else ("none", "No site link")
    if r["pick"]:
        return "yes", "Recommended"
    if r["named"]:
        return "name", "Named only"
    if r["owned"]:
        return "link", "Link only"
    return "none", "Absent"


def export_data(rows):
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(
        [
            "ID",
            "Question",
            "Engine",
            "Group",
            "Wording",
            "Named",
            "Recommended",
            "Site linked",
            "Ordered picks",
            "URLs",
        ]
    )
    for r in rows:
        values = [
            r["q"],
            r["question"],
            r["engine"],
            r["kind"],
            r["words"],
            r["named"],
            r["pick"],
            r["owned"],
            " | ".join(r["order"]) if r["order"] is not None else "",
            "\n".join(r["urls"]),
        ]
        w.writerow(
            [
                "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v
                for v in values
            ]
        )
    return base64.b64encode(f.getvalue().encode("utf-8-sig")).decode()


def build(folder, records=None):
    brand = load(folder / "brand.json")
    name = brand["brand"]
    config = load(folder / "report.json") if (folder / "report.json").exists() else {}
    rows = list(read_scores(folder, brand) if records is None else records)
    groups = defaultdict(list)
    questions = {}
    lookup = {}
    for idx, r in enumerate(rows):
        q, e = r["q"], r["engine"]
        if not q or not r["question"].strip() or not e or (q, e) in lookup:
            raise ValueError(f"Empty or duplicate question / engine at {q} {e}")
        if questions.setdefault(q, r["question"]) != r["question"]:
            raise ValueError(f"Question mismatch at {q}")
        if r["kind"] == "ai" and not r["text"].strip():
            raise ValueError(f"Missing evidence for {e}/{q}")
        r["index"] = idx
        r["urls"] = list(dict.fromkeys(u for u in r["urls"] if host(u)))
        lookup[q, e] = r
        if r["kind"] == "ai":
            if any(type(r[k]) is not bool for k in ["pick", "named", "owned"]):
                raise ValueError(f"Finish recommendation review for {e}/{q} and rescore")
            groups[e].append(r)
    if not config.get("actions"):
        raise ValueError("Add a reviewed, evidence-backed action to report.json")
    if not groups:
        raise ValueError("No reviewed discovery answers")
    engines = config.get("engines", list(groups))
    if not engines or len(set(engines)) != len(engines) or any(e not in groups for e in engines):
        raise ValueError("Select the main engines from the captured discovery runs")
    shared = set.intersection(*({r["q"] for r in groups[e]} for e in engines))
    if not shared:
        raise ValueError("No shared questions. Select comparable engines in report.json")
    ids = sorted(shared)
    core = [lookup[q, e] for q in ids for e in engines]
    total = len(core)
    picks = count(core, "pick")
    named = count(core, "named")
    linked = count(core, "owned")
    missing = [
        r for r in rows if r["kind"] == "ai" and (r["engine"] not in engines or r["q"] not in shared)
    ]
    ordered = [r for r in core if r["order"] is not None]
    search = [r for r in rows if r["kind"] == "search"]
    branded = [r for r in rows if r["kind"] == "brand"]
    labels = {
        "claude": "Claude Code",
        "google-ai-mode": "Google AI Mode",
        "chatgpt": "ChatGPT",
        "gemini": "Gemini",
        "perplexity": "Perplexity",
        **config.get("labels", {}),
    }

    def title(e):
        return h(labels.get(e, e))

    def proof(r, label=None, cls="cell"):
        key, word = state(r)
        aria = h(f"{r['question']} / {labels.get(r['engine'], r['engine'])} / {word}")
        return (
            f'<button type="button" class="{cls} {key}" data-row="{r["index"]}" aria-label="{aria}" '
            f'title="{aria}">{h(label if label is not None else word)}</button>'
        )

    def refs(item):
        links = []
        for q in item.get("ids", []):
            if q not in questions:
                raise ValueError(f"Unknown evidence ID {q}")
            links.append(
                f'<a class="ref" href="#q-{h(q)}" title="{h(questions[q])}">{h(q.upper())}</a>'
            )
        if item.get("url"):
            links.append(link(item["url"], item.get("source") or host(item["url"])))
        return " ".join(links)

    fixes = config["actions"]
    page = []
    add = page.append
    scope = config.get("scope") or " · ".join(
        str(brand.get(k)) for k in ("sells", "market") if brand.get(k)
    )
    add(
        f"<header><div><h1>{h(name)} in AI answers</h1><p>{h(scope)}</p></div>"
        '<nav><a href="#evidence">Evidence</a><a href="#plan">Priorities</a>'
        '<button onclick="window.print()">Print report</button></nav></header>'
    )
    if len(engines) == 1:
        add('<p class="notice">One engine only. Treat these findings as directional.</p>')
    add(
        f'<div class="hero"><div class="stat"><strong>{picks}<small> / {total}</small></strong>'
        f"<h2>{'answer' if total == 1 else 'answers'} recommended {h(name)}</h2><p>{named} named the brand. {linked} linked to its site.</p></div>"
    )
    add(
        f'<div class="matrix"><h3>{len(ids)} buyer question{"s" if len(ids) != 1 else ""} across {len(engines)} '
        f"{'services' if len(engines) != 1 else 'service'}</h3>"
    )
    for e in engines:
        group = [lookup[q, e] for q in ids]
        add(
            f'<div class="engine"><span>{title(e)}</span><div class="cells">'
            + "".join(proof(r, "", "tile") for r in group)
            + f"</div><b>{count(group, 'pick')}/{len(ids)}</b></div>"
        )
    add(
        '<div class="legend">'
        + "".join(
            f'<span><i class="tile {k}"></i>{w}</span>'
            for k, w in [
                ("yes", "Recommended"),
                ("name", "Named only"),
                ("link", "Link only"),
                ("none", "Absent"),
            ]
            if any(state(r)[0] == k for r in core)
        )
        + "</div><small>Select a square to inspect the answer.</small></div></div>"
    )
    if fixes:
        add(
            f'<a class="priority" href="#plan"><b>First priority</b><span>{h(fixes[0]["action"])}</span><strong>↓</strong></a>'
        )
    add('<div class="compare">')
    buckets = [("category", "Category terms"), ("buyer", "Everyday situations")]
    if any(r["words"] in ["category", "buyer"] for r in core):
        add("<section><h2>How buyers ask</h2><p>Answers recommending the brand</p>")
        for code, label in buckets:
            subset = [r for r in core if r["words"] == code]
            if subset:
                n = count(subset, "pick")
                add(
                    f'<div class="metric"><b>{label}</b><span>{n} of {len(subset)}</span><strong>{pct(n, len(subset))}</strong></div>{bar(n, len(subset))}'
                )
        if len({r["words"] for r in core}) > 1:
            add("<small>Question wording and intent both vary.</small>")
        add("</section>")
    if ordered:
        top = Counter(r["order"][0] for r in ordered if r["order"])
        add(
            f"<section><h2>Who came first?</h2><p>First recommendations across {len(ordered)} reviewed {'answer' if len(ordered) == 1 else 'answers'}</p>"
        )
        for b, n in top.most_common(4):
            add(f'<div class="rank"><b>{h(b)}</b>{bar(n, max(top.values()))}<strong>{n}</strong></div>')
        add(
            f"<small>{h(name)} came first in {top[name]} of {len(ordered)}. Options follow the answer’s order.</small></section>"
        )
    add("</div>")
    if config.get("examples"):
        add("<section><h2>What buyers saw</h2>")
        for case in config["examples"]:
            q = case["id"]
            add(f'<article><h3>{h(questions[q])}</h3><p>{h(case["finding"])}</p><div class="sources">')
            for e in case.get("engines", engines):
                if (q, e) in lookup:
                    add(proof(lookup[q, e], labels.get(e, e) + " ↗", "source"))
            add(refs(case) + "</div></article>")
        add("</section>")
    if search:
        winning = Counter(host(r["urls"][0]) for r in search if r["urls"])
        search_heading = (
            "Google Search" if all(r["engine"] == "Google Search" for r in search) else "Search results"
        )
        add(
            f"<section><h2>{search_heading}</h2><p>{h(name)} appeared in <b>{count(search, 'owned')} of {len(search)}</b> "
            f"{'search' if len(search) == 1 else 'searches'} ({sum(len(r['urls']) for r in search)} captured links).</p>"
        )
        if winning:
            domain, n = winning.most_common(1)[0]
            add(
                f"<p>{h(domain)} had the first captured link {n} time{'s' if n != 1 else ''}. Search results are scored separately.</p>"
            )
        add("</section>")
    add('<section id="plan"><h2>What to change first</h2>')
    for i, f in enumerate(fixes, 1):
        if not all(f.get(key, "").strip() for key in ("action", "why", "check")):
            raise ValueError("Each action needs a reason and a test")
        if not f.get("ids") and not host(f.get("url", "")):
            raise ValueError("Each priority needs evidence")
        add(
            f'<article class="action"><span>{i}</span><div><h3>{h(f["action"])}</h3><p>{h(f["why"])}</p>'
            f'<p><b>Check</b> {h(f["check"])}</p><div class="sources">{refs(f)}</div></div></article>'
        )
    add("</section>")
    for note in config.get("findings", []):
        add(f"<article><h3>{h(note['title'])}</h3><p>{h(note['text'])}</p>{refs(note)}</article>")
    add("<section><h2>Where recommendations were lost</h2>")
    losses = defaultdict(list)
    for r in core:
        if r["pick"]:
            continue
        key = (
            "No vendor chosen"
            if r["order"] == []
            else "Linked without a pick"
            if r["owned"]
            else "Named without a pick"
            if r["named"]
            else "Absent"
        )
        losses[key].append(r)
    if losses:
        add(
            table(
                ["Outcome", "Answers", "Example"],
                [
                    (h(k), str(len(v)), proof(v[0], v[0]["question"], "example"))
                    for k, v in sorted(losses.items(), key=lambda x: -len(x[1]))
                ],
            )
        )
    else:
        add("<p>Every reviewed answer recommended the brand.</p>")
    if ordered:
        tally = Counter(b for r in ordered for b in r["order"])
        ahead = Counter(
            b
            for r in ordered
            for b in r["order"][: r["order"].index(name) if name in r["order"] else None]
        )
        if tally:
            brands = [name] + [b for b, n in tally.most_common() if b != name][:5]
            add(f'<h3 class="sub">Share of {sum(tally.values())} recommended options</h3>')
            stats = [
                (
                    h(b),
                    str(tally[b]),
                    pct(tally[b], sum(tally.values())),
                    str(ahead[b]) if b != name else "N/A",
                )
                for b in brands
            ]
            other = sum(n for b, n in tally.items() if b not in brands)
            if other:
                stats.append(("Other brands", str(other), pct(other, sum(tally.values())), "N/A"))
            add(table(["Brand", "Picks", "Share", "Ahead of " + name], stats))
            add(
                f"<small>Based on {len(ordered)} answers with ordered choices. Ahead includes cases where {h(name)} was absent. "
                "See the CSV for individual picks.</small>"
            )
    add("</section><section><h2>Coverage and checks</h2>")

    def summary(group, by):
        out = []
        for e in dict.fromkeys(r[by] for r in group):
            sub = [r for r in group if r[by] == e]
            intent = {
                "vs": "Comparison",
                "best": "Best option",
                "persona": "Buyer needs",
                "alternatives": "Alternatives",
                "howto": "How to",
                "price": "Price",
            }
            out.append(
                (
                    title(e) if by == "engine" else h(intent.get(e, e.capitalize() if e else "Other")),
                    str(len(sub)),
                    str(count(sub, "named")),
                    str(count(sub, "pick")),
                    str(count(sub, "owned")),
                )
            )
        return table(
            ["Service" if by == "engine" else "Intent", "Answers", "Named", "Recommended", "Site link"],
            out,
        )

    add(summary(core, "engine"))
    if len({r["intent"] for r in core}) > 1:
        add(summary(core, "intent"))
    if missing:
        add(
            '<h3 class="sub">Additional samples outside the main score</h3>'
            + summary(missing, "engine")
        )
    if branded:
        add(
            f"<p>The score excludes {len(branded)} branded {'check' if len(branded) == 1 else 'checks'}.</p>"
        )
    if (folder / "site-check.json").exists():
        site = load(folder / "site-check.json")
        if site.get("domain") == brand.get("domain") and site.get("homepage", {}).get("status"):
            add(
                f"<p>Homepage HTTP {h(site['homepage']['status'])}. {len(site.get('crawl', []))} pages in the crawl. "
                "Simulated crawler checks cannot confirm indexing.</p>"
            )
    add("<ul>")
    for line in config.get("notes", []):
        add(f"<li>{h(line)}</li>")
    add(
        "<li>One sample per service and question in the main score. A recommendation means the answer presents the brand as a useful choice.</li>"
        "<li>A captured link shows a source was visible. Answers can change. These counts measure this sample only.</li></ul></section>"
    )
    add(
        '<section id="evidence"><div class="line"><h2>Question evidence</h2>'
        f'<a class="download" download="audit-evidence.csv" href="data:text/csv;base64,{export_data(rows)}">Download CSV</a></div>'
        "<p>Choose a result to read the answer and its sources. A blank means no sample.</p>"
    )
    for isbrand in (False, True):
        sub = [r for r in rows if (r["kind"] == "brand") == isbrand]
        if not sub:
            continue
        cols = list(dict.fromkeys(([] if isbrand else engines) + [r["engine"] for r in sub]))
        items = []
        for q in sorted({r["q"] for r in sub}):
            cells = [f'<span id="q-{h(q)}">{h(q.upper())}</span>{h(questions[q])}']
            for e in cols:
                r = lookup.get((q, e))
                cells.append(proof(r) if r and (r["kind"] == "brand") == isbrand else "")
            items.append(cells)
        add('<h3 class="sub">' + ("Branded checks" if isbrand else "Discovery") + "</h3>")
        add(table(["Question"] + [labels.get(e, e) for e in cols], items, "grid"))
    add("</section>")
    if config.get("maker_note", False):
        add(
            "<footer><b>From the makers of this skill</b><p>Advertisement. Jam made this free audit skill. "
            "This report uses a single snapshot. "
            + link("https://www.spreadjam.com/start?utm_source=openaeo&utm_content=report", "Jam")
            + " offers recurring checks and history. It is optional.</p></footer>"
        )
    for r in rows:
        status = state(r)[1]
        if r["kind"] == "ai" and r["owned"] and status != "Link only":
            status += " · Site linked"
        add(
            f'<template id="row{r["index"]}"><p>{title(r["engine"])} · {status}</p><h2>{h(r["question"])}</h2>'
        )
        if r["order"]:
            add(f"<p><b>Options in order</b> {h(' · '.join(r['order']))}</p>")
        if r["urls"]:
            add(
                '<div class="sources">'
                + "".join(link(u, f"{i}. {host(u)}") for i, u in enumerate(r["urls"], 1))
                + "</div>"
            )
        if r["text"]:
            text = h(r["text"])
            text = re.sub(r"\*\*([^*\n]+)\*\*", r"<b>\1</b>", text)
            text = re.sub(r"^#{1,5} (.+)$", r"<b>\1</b>", text, flags=re.MULTILINE)
            add(f"<pre>{text}</pre>")
        elif r["kind"] != "search":
            add("<p>Original text unavailable. Only the scored record is available.</p>")
        add("</template>")
    template = (ASSETS / "report.html").read_text(encoding="utf-8")
    return template.replace("%%TITLE%%", h(name)).replace("%%REPORT%%", "\n".join(page))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    output = args.folder / "report.html"
    try:
        report = build(args.folder)
        output.write_text(report, encoding="utf-8")
    except (KeyError, ValueError, OSError, TypeError) as exc:
        parser.error(str(exc))
    print(output)
