"""Test layout: import modules from repo ``scripts/`` like CI ``python scripts/*.py``."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Keep article_filter gate low so single-article scenarios do not sys.exit(1).
os.environ.setdefault("NSCO_MIN_ARTICLES", "1")

_ROOT = Path(__file__).resolve().parent.parent
_SCRIPTS = _ROOT / "scripts"
sys.path.insert(0, str(_SCRIPTS))
