"""Read-only, development-bounded population reconciliation; never train or resume."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def prohibit_training(event: str, args: tuple[Any, ...]) -> None:
    if (
        event == "import"
        and args
        and str(args[0])
        in {
            "torch",
            "pm25_forecasting.deep.models",
            "pm25_forecasting.deep.training",
        }
    ):
        raise PermissionError("P1.6B1 diagnostic prohibits model/training imports")


def main() -> None:
    """Print aggregate evidence to stdout, without changing scientific state."""
    sys.addaudithook(prohibit_training)
    from pm25_forecasting.deep.scientific import install_scientific_holdout_guard

    contract = read_json(ROOT / "configs/phase5b_p1_6b_tcn_execution.json")
    protocol = read_json(ROOT / contract["active_amendment"])
    assert contract["development_prefix_loader_end"] == "2024-12-02T19:00:00+08:00"
    guard = install_scientific_holdout_guard(ROOT, contract)

    import numpy as np
    import pandas as pd

    from pm25_forecasting.deep.data import (
        KEYS,
        REGIONS,
        SequenceBuilder,
        load_development_history,
        load_splits,
        partition_rows,
        stable_frame_hash,
    )

    history = load_development_history(ROOT, contract["development_prefix_last_issue"], 6, protocol)
    assert history.timestamp_sgt.max() < pd.Timestamp(contract["development_prefix_loader_end"])
    builder = SequenceBuilder(history, protocol)
    splits = load_splits(ROOT, protocol)
    comparison_contract = pd.read_csv(ROOT / "reports/tables/phase5b_model_comparison_contract.csv")
    frozen_manifest = read_json(ROOT / "experiments/manifests/phase3b2_model_input_manifest.json")
    p1_record = read_json(ROOT / "reports/tables/phase5b_p1_implementation_validation.json")
    p1_run = ROOT / p1_record["completed_run"]
    p1_audit = read_json(p1_run / "leakage_audit.json")
    source = p1_audit["source_lineage"]
    assert source["materialized_start"] == protocol["scope"]["earliest_context"]
    assert source["materialized_end"] == "2024-12-02T18:00:00+08:00"
    # This separate P1 artefact is explicitly development-only and hash-anchored.
    p1_path = p1_run / "development_history.csv"
    p1_digest = hashlib.sha256(p1_path.read_bytes()).hexdigest()
    assert p1_digest == source["materialized_development_sha256"]
    current_csv_digest = hashlib.sha256(history.to_csv(index=False).encode("utf-8")).hexdigest()
    old_history = pd.read_csv(p1_path)
    old_history["timestamp_sgt"] = pd.to_datetime(
        old_history.timestamp_sgt, utc=True
    ).dt.tz_convert(history.timestamp_sgt.dtype.tz)
    pd.testing.assert_frame_equal(history, old_history, check_exact=True)
    old_builder = SequenceBuilder(old_history, protocol)
    np.testing.assert_array_equal(builder.times.asi8, old_builder.times.asi8)
    np.testing.assert_array_equal(builder.values, old_builder.values)
    np.testing.assert_array_equal(np.isfinite(builder.values), np.isfinite(old_builder.values))
    old_cells = {(c["fold"], c["horizon"], c["stage"]): c for c in p1_audit["cells"]}

    def describe(frame: pd.DataFrame) -> dict[str, Any]:
        return {
            "rows": len(frame),
            "columns": list(frame.columns),
            "dtypes": {c: str(frame[c].dtype) for c in frame},
            "missing_counts": {c: int(frame[c].isna().sum()) for c in frame},
            "index_type": type(frame.index).__name__,
            "index_start": int(frame.index[0]),
            "index_last": int(frame.index[-1]),
            "index_unique": frame.index.is_unique,
            "index_in_hash": False,
        }

    cells, horizons = [], []
    for horizon in protocol["scope"]["horizons_hours"]:
        end = max(
            pd.Timestamp(s["outer_validation_end"]) for (f, h), s in splits.items() if h == horizon
        )
        issues = pd.date_range(protocol["scope"]["training_issue_start"], end, freq="h")
        rows = builder.targets(issues, horizon)
        comparison = rows.sort_values(["issue_time_sgt", "region"]).reset_index(drop=True)
        old_comparison = (
            old_builder.targets(issues, horizon)
            .sort_values(["issue_time_sgt", "region"])
            .reset_index(drop=True)
        )
        pd.testing.assert_frame_equal(comparison, old_comparison, check_exact=True)
        anchors = comparison_contract[
            (comparison_contract.model == "TCN") & (comparison_contract.horizon_hours == horizon)
        ]
        assert len(anchors) == 6
        frozen = next(
            m
            for m in frozen_manifest["matrices"]
            if m["feature_group"] == "FG0_PM25" and m["horizon_hours"] == horizon
        )
        row_hash = stable_frame_hash(comparison, KEYS)
        target_only_hash = stable_frame_hash(comparison, ["target_pm25_ugm3"])
        keyed_target_hash = stable_frame_hash(comparison, [*KEYS, "target_pm25_ugm3"])
        assert set(anchors.whole_common_period_row_hash) == {frozen["row_checksum"]}
        assert set(anchors.whole_common_period_target_hash) == {frozen["target_checksum"]}
        failed_guard = set(anchors.whole_common_period_row_hash) != {row_hash} or set(
            anchors.whole_common_period_target_hash
        ) != {target_only_hash}
        assert failed_guard
        horizons.append(
            {
                "horizon": horizon,
                "derived": {
                    **describe(comparison),
                    "minimum_issue": comparison.issue_time_sgt.min().isoformat(),
                    "maximum_issue": comparison.issue_time_sgt.max().isoformat(),
                    "minimum_target": comparison.target_time_sgt.min().isoformat(),
                    "maximum_target": comparison.target_time_sgt.max().isoformat(),
                    "row_hash": row_hash,
                    "target_only_hash_as_launch": target_only_hash,
                    "keyed_target_hash_diagnostic_only": keyed_target_hash,
                    "region_order": comparison.region.head(5).tolist(),
                    "missing_target_exclusions": len(issues) * 5 - len(rows),
                },
                "frozen_whole_common_period_metadata": {
                    k: frozen[k]
                    for k in (
                        "matrix_row_count",
                        "minimum_issue_time",
                        "maximum_issue_time",
                        "minimum_target_time",
                        "maximum_target_time",
                        "row_checksum",
                        "target_checksum",
                    )
                },
                "population_row_count_difference": frozen["matrix_row_count"] - len(comparison),
                "exact_p1_bounded_rows_and_targets_equal": True,
                "original_guard_reproduced_as_failure": failed_guard,
            }
        )
        for fold in protocol["scope"]["outer_folds"]:
            anchor = anchors[anchors.outer_fold == fold].iloc[0]
            train, valid = partition_rows(comparison, splits[(fold, horizon)], "outer")
            assert len(train) == anchor.train_rows and len(valid) == anchor.validation_rows
            assert stable_frame_hash(valid, KEYS[:3]) == anchor.reference_prediction_row_order_hash
            for stage in ("epoch", "inner", "outer"):
                train, valid = partition_rows(rows, splits[(fold, horizon)], stage)
                found = {
                    "training_rows": len(train),
                    "validation_rows": len(valid),
                    "training_row_hash": stable_frame_hash(train, KEYS),
                    "target_hash": stable_frame_hash(train, ["target_pm25_ugm3"]),
                    "validation_row_hash": stable_frame_hash(valid, KEYS),
                }
                prior = old_cells[(fold, horizon, stage)]
                assert all(prior[key] == value for key, value in found.items())
                cells.append(
                    {
                        "fold": fold,
                        "horizon": horizon,
                        "stage": stage,
                        **found,
                        "all_five_fields_match_p1_audit": True,
                    }
                )

    # Negative tests reject before a prohibited open; no prohibited payload is read.
    guard_checks = {}
    from pm25_forecasting.features import pm25_features

    split_manifest = read_json(ROOT / "experiments/manifests/phase2_chronological_splits.json")
    wide = ROOT / "data/processed/pm25/pm25_regional_hourly_wide.csv"
    try:
        pm25_features.load_issue_history_wide(
            wide, split_manifest, pd.Timestamp("2024-12-02T20:00:00+08:00")
        )
    except PermissionError:
        guard_checks["over_cap_request_rejected_before_open"] = True
    try:
        wide.open("rb")
    except PermissionError:
        guard_checks["unbounded_container_open_rejected_before_open"] = True
    assert len(guard_checks) == 2
    assert "pm25_forecasting.deep.training" not in sys.modules
    assert "torch" not in sys.modules
    out = {
        "schema_version": "phase5b_p1_6b1_population_hash_diagnostic_v1",
        "project": "Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore",
        "classification": "BENIGN CONTRACT-CONSTRUCTION BUG",
        "guard": guard,
        "negative_guard_tests": guard_checks,
        "history": {
            **describe(history),
            "first_retained_timestamp": history.timestamp_sgt.min().isoformat(),
            "last_loaded_timestamp": history.timestamp_sgt.max().isoformat(),
            "timezone_implementation": type(history.timestamp_sgt.dtype.tz).__module__,
            "physical_prefix_start_from_manifest": split_manifest["data_start"],
            "bounded_frame_hash": stable_frame_hash(history, ["timestamp_sgt", *REGIONS]),
            "current_csv_serialization_sha256": current_csv_digest,
            "p1_materialized_file_sha256": p1_digest,
            "p1_audit_expected_sha256": source["materialized_development_sha256"],
            "csv_serialization_matches_p1": current_csv_digest == p1_digest,
            "exact_dataframe_matches_p1": True,
            "sequence_times_values_masks_match_p1": True,
            "sequence_shape": list(builder.values.shape),
            "sequence_dtype": str(builder.values.dtype),
            "sequence_region_order": REGIONS,
            "sequence_missing_per_region": dict(
                zip(REGIONS, np.isnan(builder.values).sum(axis=0).tolist(), strict=True)
            ),
        },
        "horizons": horizons,
        "stage_checks": cells,
        "stage_checks_passed": len(cells),
        "outer_contract_cells_passed": 18,
        "scientific_fits_executed": 0,
        "scientific_state_written": False,
        "training_module_imported": False,
        "final_holdout_accessed": False,
        "full_common_period_hash_recomputed": False,
        "full_common_period_observations_loaded": False,
        "correction_applied": False,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
