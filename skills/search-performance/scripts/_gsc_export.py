"""Helpers for the standard GSC web-UI export bundle.

The Performance overview download is a .zip containing 7 single-dimension CSVs:
    Queries.csv, Pages.csv, Devices.csv, Countries.csv, Search appearance.csv,
    Filters.csv, Chart.csv

For striking-distance, CTR-gap, decay, and cannibalization analyses we ideally
want a joined `query x page x date x device` table. The web UI doesn't produce
that. This module:

  1. Detects whether a path is a single CSV file (joined export) or a directory
     (single-dim bundle).
  2. For directory inputs, loads each CSV's first column as the dimension
     identifier and exposes them as separate dataframes the scripts can use
     for whatever single-dimension analysis they CAN do.
  3. Emits a clear warning when the user expects a joined analysis but only
     supplied single-dim data.

Used by striking_distance.py, decay.py, cannibalization.py.
"""

import csv
from pathlib import Path

# Standard filenames produced by the GSC Performance overview UI export
SINGLE_DIM_FILES = {
    "queries":  ["Queries.csv"],
    "pages":    ["Pages.csv"],
    "devices":  ["Devices.csv"],
    "countries": ["Countries.csv"],
    "dates":    ["Chart.csv"],          # Chart.csv has Date,Clicks,...
    "appearance": ["Search appearance.csv"],
}


def detect_input_shape(path):
    """Returns one of:
        - "joined_csv"     : single CSV that has at least 2 of {query, page, date, device}
        - "queries_only"   : single CSV with only `query`/`top queries` column
        - "pages_only"     : single CSV with only `page`/`top pages`
        - "dates_only"     : single CSV with only `Date`
        - "ui_bundle"      : directory containing Queries.csv + Pages.csv + ...
        - "unknown"
    """
    p = Path(path)
    if p.is_dir():
        # Standard UI bundle if at least Queries.csv exists
        names = {f.name for f in p.iterdir() if f.is_file()}
        if any(n in names for files in SINGLE_DIM_FILES.values() for n in files):
            return "ui_bundle"
        return "unknown"
    if not p.is_file():
        return "unknown"
    # Inspect header
    try:
        with open(p, newline="", encoding="utf-8-sig") as f:
            header = next(csv.reader(f))
    except (StopIteration, OSError):
        return "unknown"
    cols = {c.strip().lower() for c in header}
    has_q = bool(cols & {"query", "queries", "top queries"})
    has_p = bool(cols & {"page", "pages", "top pages", "landing page"})
    has_d = bool(cols & {"date"})
    has_dv = bool(cols & {"device"})
    multi = sum([has_q, has_p, has_d, has_dv])
    if multi >= 2:
        return "joined_csv"
    if has_q:
        return "queries_only"
    if has_p:
        return "pages_only"
    if has_d:
        return "dates_only"
    return "unknown"


def list_bundle_files(dir_path):
    """For a UI bundle directory, return dict[role] -> Path (or None if missing)."""
    p = Path(dir_path)
    out = {}
    for role, candidates in SINGLE_DIM_FILES.items():
        out[role] = next((p / c for c in candidates if (p / c).exists()), None)
    return out


def shape_message(shape, available_files=None):
    """Human-readable description of what the input contains and what reports
    will / will not produce useful output."""
    if shape == "joined_csv":
        return ("Input is a joined CSV with multiple dimensions. All four reports "
                "(striking-distance, CTR-gap, decay, cannibalization) can run.")
    if shape == "ui_bundle":
        files = available_files or {}
        present = [r for r, p in files.items() if p]
        return ("Input is a Search Console Performance UI bundle (single-dimension CSVs "
                f"per role). Files present: {', '.join(present) or '(none)'}.\n\n"
                "What works on this shape:\n"
                "  - striking_distance: partial - Queries.csv has the `position` "
                "and `impressions` per query but no per-page breakdown, so output "
                "will lack the `page` column.\n"
                "  - ctr_gap: partial - same caveat.\n"
                "  - decay: NOT supported - needs `query x page x date` joined data.\n"
                "  - cannibalization: NOT supported - needs `query x page x device`.\n\n"
                "For full analysis, use the GSC API or BigQuery export (see "
                "GSC-GA4-SETUP.md → Section 1.B).")
    if shape == "queries_only":
        return ("Input is a Queries-only CSV (no page / date / device columns).\n"
                "  - striking_distance + ctr_gap: will run with `page = (n/a)`.\n"
                "  - decay: NOT supported (needs Date).\n"
                "  - cannibalization: NOT supported (needs Page + Device).")
    if shape == "pages_only":
        return "Pages-only CSV. None of the four reports have enough signal - they all need at least Query + (Page or Date)."
    if shape == "dates_only":
        return "Dates-only CSV (Chart.csv). Only site-totals over time. None of the four reports run usefully."
    return ("Input shape could not be detected. Headers don't match expected GSC columns. "
            "See SKILL.md → Inputs.")
