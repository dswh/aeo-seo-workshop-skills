"""Shared helpers for search-performance-analyzer scripts."""

import csv
from pathlib import Path
from urllib.parse import urlparse

EXPECTED_CTR_BY_POSITION = {
    1: 0.30, 2: 0.16, 3: 0.10, 4: 0.07, 5: 0.05,
    6: 0.04, 7: 0.03, 8: 0.025, 9: 0.022, 10: 0.020,
}


def expected_ctr(position):
    if position is None:
        return None
    pos = int(round(float(position)))
    if pos in EXPECTED_CTR_BY_POSITION:
        return EXPECTED_CTR_BY_POSITION[pos]
    if pos > 10:
        return max(0.005, 0.020 - 0.001 * (pos - 10))
    return None


def normalize_path(url):
    try:
        p = urlparse(url).path or url
    except Exception:
        p = url
    return (p or "/").rstrip("/") or "/"


def to_float(v, default=0.0):
    if v in (None, ""):
        return default
    try:
        s = str(v).replace("%", "").replace(",", "")
        return float(s)
    except ValueError:
        return default


def parse_ctr(v, default=None):
    """CTR in GSC exports comes in two shapes:
        '12.3%' / '0.8%'  -> percent string, divide by 100
        '0.123' / '0.008' -> already a proportion, leave as-is
    Treat the literal `%` character as the signal, not the magnitude.
    """
    if v in (None, ""):
        return default
    s = str(v).strip()
    has_pct = "%" in s
    s = s.replace("%", "").replace(",", "").strip()
    try:
        n = float(s)
    except ValueError:
        return default
    if has_pct:
        return n / 100.0
    if n > 1.0:
        return n / 100.0
    return n


def read_gsc_csv(path):
    """Yield normalized GSC rows. Accepts the standard GSC web export
    (Query, Page, Device, Date, Clicks, Impressions, CTR, Position) with
    case-insensitive column matching."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cmap = {k.strip().lower(): k for k in (reader.fieldnames or [])}
        # GSC web-UI bundle exports use "Top queries" / "Top pages" as headers;
        # the API/BigQuery shape uses "Query" / "Page". Accept both.
        c_q   = (cmap.get("query") or cmap.get("queries")
                 or cmap.get("top queries") or cmap.get("top query"))
        c_p   = (cmap.get("page") or cmap.get("landing page") or cmap.get("url")
                 or cmap.get("top pages") or cmap.get("top page"))
        c_d   = cmap.get("device") or cmap.get("device category")
        c_dt  = cmap.get("date")
        c_cl  = cmap.get("clicks")
        c_im  = cmap.get("impressions")
        c_ctr = cmap.get("ctr")
        c_pos = cmap.get("position") or cmap.get("avg. position") or cmap.get("average position")
        for r in reader:
            ctr = parse_ctr(r.get(c_ctr)) if c_ctr else None
            yield {
                "query":       (r.get(c_q) or "").strip() if c_q else None,
                "page":        (r.get(c_p) or "").strip() if c_p else None,
                "device":      (r.get(c_d) or "").strip().lower() if c_d else None,
                "date":        (r.get(c_dt) or "").strip() if c_dt else None,
                "clicks":      to_float(r.get(c_cl)) if c_cl else 0.0,
                "impressions": to_float(r.get(c_im)) if c_im else 0.0,
                "ctr":         ctr,
                "position":    to_float(r.get(c_pos)) if c_pos else None,
            }


def read_ga4_csv(path):
    """Read a GA4 page-level export. Returns dict[normalized_path] -> {sessions, conversions, revenue}."""
    if not path or not Path(path).exists():
        return {}
    out = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cmap = {k.strip().lower(): k for k in (reader.fieldnames or [])}
        c_p = (cmap.get("page path and screen class") or cmap.get("landing page")
               or cmap.get("page path") or cmap.get("page") or cmap.get("url"))
        c_s = cmap.get("sessions") or cmap.get("active users") or cmap.get("users")
        c_c = cmap.get("conversions") or cmap.get("key events") or cmap.get("events")
        c_r = cmap.get("revenue") or cmap.get("total revenue") or cmap.get("ecommerce purchases")
        if not c_p:
            return {}
        for r in reader:
            page = (r.get(c_p) or "").strip()
            if not page:
                continue
            key = normalize_path(page)
            if key not in out:
                out[key] = {"sessions": 0.0, "conversions": 0.0, "revenue": 0.0}
            out[key]["sessions"]    += to_float(r.get(c_s)) if c_s else 0.0
            out[key]["conversions"] += to_float(r.get(c_c)) if c_c else 0.0
            out[key]["revenue"]     += to_float(r.get(c_r)) if c_r else 0.0
    return out


def write_csv(rows, path, fieldnames):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fieldnames})
