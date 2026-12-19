"""GSC + GA4 CSV adapters shared across skills.

Re-exports helpers from `search-performance/scripts/_common.py`
so Page Editor and Internal Links can import them without depending on a sibling skill
folder being on sys.path.
"""

import sys
from pathlib import Path

_HERE = Path(__file__).parent
_SEARCH_SCRIPTS = _HERE.parent / "search-performance" / "scripts"
sys.path.insert(0, str(_SEARCH_SCRIPTS))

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
