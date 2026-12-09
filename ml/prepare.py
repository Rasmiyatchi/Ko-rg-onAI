"""Superseded by ml/scripts/build_train_pool.py (KORGON_DATASETS_TZ): licence gate with tiers, taxonomy keep flags,
interim normalisation, field_test guard, cross-source dedup and group split now live there.

Kept so old commands keep working:  python ml/prepare.py  ==  python ml/scripts/build_train_pool.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))

from build_train_pool import main  # noqa: E402

if __name__ == "__main__":
    print("prepare.py -> scripts/build_train_pool.py", file=sys.stderr)
    sys.exit(main(sys.argv[1:]))
