"""GSC + GA4 CSV adapters shared across skills.

Re-exports helpers from `search-performance-analyzer/scripts/_common.py`
so skills 03 and 06 can import them without depending on a sibling skill
folder being on sys.path.
"""

import sys
from pathlib import Path

_HERE = Path(__file__).parent
_SEVEN = _HERE.parent / "search-performance-analyzer" / "scripts"
sys.path.insert(0, str(_SEVEN))

from _common import (  # noqa: E402, F401
    EXPECTED_CTR_BY_POSITION,
    expected_ctr,
    normalize_path,
    parse_ctr,
    to_float,
    read_gsc_csv,
    read_ga4_csv,
    write_csv,
)
