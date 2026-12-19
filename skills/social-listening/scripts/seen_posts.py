#!/usr/bin/env python3
"""Cross-week dedupe + topic velocity for AEO social listening.

Maintains a sqlite database under output/seen_posts.sqlite that tracks every
post URL we've classified before. Two operations:

  * dedupe -- read a serp_results.jsonl, drop rows whose url already exists in
    the db, and write a deduped jsonl. Optionally adds a topic_velocity column.

  * mark   -- given a classified_results.jsonl from the current run, insert
    every url + topic + iso_week into the db. Run once per week, after
    classify_results, before reporting.

Usage:
    python seen_posts.py dedupe --in serp_results.jsonl --db seen_posts.sqlite \
        --out new.jsonl --with-velocity
    python seen_posts.py mark --in classified_results.jsonl --db seen_posts.sqlite
"""

import argparse
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS seen_posts (
    url       TEXT PRIMARY KEY,
    topic     TEXT,
    platform  TEXT,
    seen_at   TEXT NOT NULL,
    iso_week  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_topic_week ON seen_posts(topic, iso_week);
"""


def open_db(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def iso_week(dt=None):
    dt = dt or datetime.now(timezone.utc)
    y, w, _ = dt.isocalendar()
    return f"{y}-W{w:02d}"


def iter_jsonl(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def cmd_dedupe(args):
    conn = open_db(args.db)
    seen = {row[0] for row in conn.execute("SELECT url FROM seen_posts")}
    print(f"db has {len(seen)} previously-seen URLs", file=sys.stderr)

    velocity = compute_velocity(conn) if args.with_velocity else None

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    n_in = n_kept = n_dropped = 0
    with open(args.out, "w", encoding="utf-8") as f_out:
        for row in iter_jsonl(args.in_path):
            n_in += 1
            url = row.get("url")
            if not url:
                continue
            if url in seen:
                n_dropped += 1
                continue
            if velocity is not None and row.get("topic"):
                row["topic_velocity"] = velocity.get(row["topic"], 0.0)
            f_out.write(json.dumps(row, ensure_ascii=False) + "\n")
            n_kept += 1
    print(f"dedupe: in={n_in} kept={n_kept} dropped_as_seen={n_dropped} -> {args.out}",
          file=sys.stderr)


def compute_velocity(conn, weeks_window=4):
    """Return dict[topic] -> velocity ratio. velocity = posts this iso_week /
    mean posts per week over the trailing `weeks_window` weeks. Topics with no
    prior history get 1.0 (neutral)."""
    rows = list(conn.execute(
        "SELECT topic, iso_week, COUNT(*) FROM seen_posts GROUP BY topic, iso_week"))
    by_topic = {}
    for topic, week, n in rows:
        by_topic.setdefault(topic, {})[week] = n
    this_week = iso_week()
    out = {}
    for topic, weeks in by_topic.items():
        trailing = sorted(weeks.items(), key=lambda kv: kv[0], reverse=True)
        trailing = [n for w, n in trailing if w != this_week][:weeks_window]
        if not trailing:
            out[topic] = 1.0
            continue
        mean = sum(trailing) / len(trailing)
        cur = weeks.get(this_week, 0)
        out[topic] = round(cur / mean, 2) if mean > 0 else 1.0
    return out


def cmd_mark(args):
    conn = open_db(args.db)
    week = iso_week()
    now = datetime.now(timezone.utc).isoformat()
    n = 0
    with conn:
        for row in iter_jsonl(args.in_path):
            url = row.get("url")
            if not url:
                continue
            try:
                conn.execute(
                    "INSERT OR IGNORE INTO seen_posts(url, topic, platform, seen_at, iso_week) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (url, row.get("topic"), row.get("platform"), now, week))
                n += 1
            except sqlite3.Error as e:
                print(f"sqlite warn: {e}", file=sys.stderr)
    print(f"marked {n} rows under iso_week={week}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="command", required=True)
    p_dd = sp.add_parser("dedupe")
    p_dd.add_argument("--in", dest="in_path", required=True)
    p_dd.add_argument("--db", required=True)
    p_dd.add_argument("--out", required=True)
    p_dd.add_argument("--with-velocity", action="store_true")
    p_dd.set_defaults(func=cmd_dedupe)
    p_mk = sp.add_parser("mark")
    p_mk.add_argument("--in", dest="in_path", required=True)
    p_mk.add_argument("--db", required=True)
    p_mk.set_defaults(func=cmd_mark)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
