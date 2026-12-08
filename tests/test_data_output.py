from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.historical_pm25 import REGIONS, SGT, write_processed_tables


class DataOutputTests(unittest.TestCase):
    def test_processed_tables_can_be_regenerated_without_truncating_outputs(self) -> None:
        timestamps = pd.date_range("2026-01-01 00:00", periods=2, freq="h", tz=SGT)
        wide = pd.DataFrame(
            {
                "timestamp_sgt": timestamps,
                "timestamp_raw": ["1/1/2026 0:00", "1/1/2026 1:00"],
                "timestamp_parse_note": ["", ""],
                "quality_flag": ["ok", "ok"],
                "source_record_count": [1, 1],
                "source_dataset_id": ["test", "test"],
                "source_snapshot_id": ["test", "test"],
                "retrieved_at_sgt": ["2026-01-02T00:00:00+08:00"] * 2,
            }
        )
        for region in REGIONS:
            wide[region] = [1, 2]

        with tempfile.TemporaryDirectory() as directory:
            output_root = Path(directory)
            first_paths = write_processed_tables(wide, output_root)
            first_contents = [path.read_bytes() for path in first_paths]
            second_paths = write_processed_tables(wide, output_root)
            second_contents = [path.read_bytes() for path in second_paths]

            self.assertEqual(first_paths, second_paths)
            self.assertEqual(first_contents, second_contents)
            self.assertFalse(any(output_root.glob(".*.tmp")))


if __name__ == "__main__":
    unittest.main()
