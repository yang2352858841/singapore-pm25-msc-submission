"""Recover completed TCN aggregation only; no training mode exists."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pm25_forecasting.deep.aggregation import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(root=ROOT))
