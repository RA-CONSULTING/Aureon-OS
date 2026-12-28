"""``aureon.bio`` — bio-derived signal probes that reuse the falsifiable
phenolic-fingerprint engine.

This package holds modules that feed *derived* signals (never a raw biological
measurement, never a claim about a person) into the pre-registered statistical
machinery of ``phenolic_fingerprint.py``. The scientific boundary is load-bearing
and enforced in code: these modules test for statistical structure in a derived
signal representation only. They do not measure, diagnose, or assert anything
about a human being.
"""

import sys as _sys
from pathlib import Path as _Path
_BIO_DIR = str(_Path(__file__).resolve().parent)
if _BIO_DIR not in _sys.path:
    _sys.path.insert(0, _BIO_DIR)
