# Runnable Forecast Vertical Slice v0 — P0 Readiness Audit

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features

**Audit date:** 2026-09-04 (Asia/Singapore)

**Scope:** Codebase and artefact inspection only; no Streamlit implementation, model training/refit, weather acquisition, final-holdout access, or scientific-result change.

## Executive finding

The repository contains enough compatible code and artefacts to implement a
bounded FG0 inference vertical slice with the following technical path:

```text
historical issue time
  -> bounded PM2.5 history ending at t-1
  -> existing build_feature_table semantics
  -> exact frozen 96-column FG0 order
  -> three tracked horizon-specific XGBoost artefacts
  -> 15 forecast points (five regions x 1h/3h/6h)
  -> ForecastResult
```

The path is **conditionally** ready, not unconditionally ready. The three
tracked models are loadable full-development refits explicitly labelled
`validation_selected_not_production`. They can support a clearly labelled,
non-evaluative **retrospective development inference** demo, but they are not
models trained as of an earlier replay issue time. Conversely, the Phase
3.3B-2 checkpoint database contains genuine outer-validation FG0 predictions
for a safe six-fold period, but it stores prediction payloads and booster
checksums rather than loadable booster bytes. It can replay frozen
out-of-sample predictions, but it cannot satisfy the requested live model-load
step.

No new model is needed for the narrow retrospective engineering demo if this
limitation is explicit in `ForecastResult` and visible in every consumer. A
strictly out-of-sample, model-loaded historical replay would require separately
authorised recreation and persistence of the frozen fold models; that is a
training/refit action and was not performed in this audit.

One requested governance input,
`reports/project_full_audit_checkpoint_2026-09-04.md`, is absent from the
working tree. A repository-wide filename search found no full-audit checkpoint
equivalent. The current Master State and strategy checkpoint were read, but
they were not silently treated as the missing file.

## 1. Existing reusable pipeline components and actual call graph

### 1.1 PM2.5 ingestion and processed table

The actual Phase 2 path is:

```text
scripts/run_phase2_pm25_pipeline.py
  -> config.load_json_config
  -> data.historical_pm25.parse_pm25_csv
  -> data.historical_pm25.build_auditable_hourly_pm25_table
  -> data.historical_pm25.validate_pm25_wide
  -> data.historical_pm25.wide_to_long
  -> evaluation.splits.create_chronological_splits
  -> data/processed/pm25/pm25_regional_hourly_wide.csv
```

The wide table has one complete hourly timestamp grid and five numeric region
columns (`north`, `south`, `east`, `west`, `central`), plus lineage and quality
fields. It contains the sealed holdout, so a runtime must never scan or load it
without a bounded prefix rule.

### 1.2 Phase 3 FG0 feature and model path

The executable Phase 3 call graph is:

```text
scripts/run_phase3_xgboost.py
  -> features.pm25_features.load_pre_holdout_wide
  -> features.pm25_features.create_feature_manifest
  -> features.pm25_features.build_feature_table
       -> _calendar_features
       -> own-region lag shifts
       -> shift(1)-before-roll statistics
       -> cross-region lag shifts with own-source masking
       -> fixed five-column one-hot region encoding
  -> features.pm25_features.build_direct_target
  -> features.pm25_features.feature_columns(group="D", calendar="cyclical")
  -> models.xgboost_validation.evaluate_fold_models
       -> build_xgboost_model
       -> XGBRegressor.fit / predict
  -> models.xgboost_validation.fit_validation_selected_artifact
       -> full-development refit
       -> joblib.dump
```

For runtime reuse, `build_feature_table` and `feature_columns` are the important
functions. `build_direct_target`, `evaluate_fold_models`, and every `.fit()`
path are prohibited from the forecast engine.

### 1.3 Frozen FG0 reconstruction in the weather-era pipeline

The later feature gate independently binds the same reference:

```text
scripts/build_phase3b_weather_features.py
  -> verify_controls
       -> phase3_feature_manifest.json / Group D / cyclical
       -> canonical_feature_list_hash
  -> pm25_reference_tables
       -> build_feature_table
       -> phase3b1_pm25_reference_features.csv
       -> phase3b1_pm25_reference_spec.csv
```

This is why `FG0_PM25` is the correct portable v0 route: its 96 predictors are
the already frozen Scenario B Group-D cyclical reference and require no weather
archive or update-provenance assumption.

### 1.4 Fold checkpoint path

The Phase 3.3B-2 path is:

```text
scripts/run_phase3b2_weather_models.py
  -> phase3b2_weather_comparison.load_frozen_input_tables
  -> horizon_dataset
  -> split_training_validation
  -> fit_or_resume
       -> build_xgboost_model
       -> fit / predict
       -> CheckpointStore.save
```

`CheckpointStore` persists compressed validation predictions, metrics,
metadata, input/output hashes, and the SHA-256 of each in-memory booster. It
does **not** persist the booster bytes. `recorded_checkpoint` in the Phase 4
code therefore loads recorded predictions, not a model object.

### 1.5 Components that do not yet exist

There is no reusable model loader/registry, forecast engine, `ForecastRequest`,
`ForecastPoint`, `ForecastResult`, historical-forecast CLI, JSON serializer, or
Streamlit consumer. Repository search found no production `joblib.load` path
and no runtime `.predict()` path outside experiment/explainability code.

## 2. Model artefact audit

### 2.1 Tracked loadable artefacts

| Path | Horizon | Rows used in full-development refit | Maximum training issue | Maximum training target | Current SHA-256 |
|---|---:|---:|---|---|---|
| `models/phase3_validation_selected_h1.joblib` | 1h | 489,415 | `2025-05-31T17:00:00+08:00` | `2025-05-31T18:00:00+08:00` | `7645d998ba0be2010d39a8fb475e51179e1d774e40a90a473b4641db3fb785fe` |
| `models/phase3_validation_selected_h3.joblib` | 3h | 489,405 | `2025-05-31T15:00:00+08:00` | `2025-05-31T18:00:00+08:00` | `22e1b4529bb978ed4f9f0255c8a68738087844095e311c6f031b9f4ef6c53248` |
| `models/phase3_validation_selected_h6.joblib` | 6h | 489,390 | `2025-05-31T12:00:00+08:00` | `2025-05-31T18:00:00+08:00` | `3b4eee9f82e91072f8c93dbf1ad8aaadc8c27d1141ac7b1d8cbc08f4f17b3966` |

All three payloads contain `artifact_status`, `horizon_hours`, ordered
`feature_names`, parameter set, seed, training rows/cutoffs, sealed-holdout
start, and a loadable `XGBRegressor`. All report
`artifact_status = validation_selected_not_production`; all use
`xgb_p03_deeper_regularized`, seed `20260713`, and exactly 96 FG0 features.

The current file hashes match the frozen Phase 3 run manifest. The model
payloads' feature lists and the XGBoost boosters' `feature_names` both exactly
match the authoritative FG0 order. The Phase 3 run manifest supplies external
`model_version = phase3_xgboost_validation_v1`, but that field is not embedded
in the joblib payload. Its frozen paths also refer to the former school-PC
checkout. A new runtime registry should use repository-relative paths and
expected hashes without rewriting the frozen manifest.

These artefacts are full-development refits, not validation-fold-only models,
but they are also not an approved production/deployment model. They are
appropriate only for a hard-labelled engineering demonstration that makes
their retrospective status machine-readable and does not score or describe
the output as out-of-sample evidence.

### 2.2 Local fold outputs

`experiments/checkpoints/phase3b2/checkpoints.sqlite` contains 468 completed
records. For `FG0_PM25`, it contains 18 primary outer checkpoints (six folds x
three horizons), another 18 reproduction checkpoints, and 54 inner-selection
records. Each primary outer checkpoint has 10,800 predictions (2,160 issue
hours x five regions), a 96-feature hash, temporal bounds, row hash, and booster
SHA-256.

The six primary FG0 outer periods form one continuous range from
`2023-06-11T13:00:00+08:00` through `2024-12-02T12:00:00+08:00`. These are
genuine out-of-sample predictions under the frozen split. They can support a
recorded-prediction replay adapter, but not a live model-loading adapter because
the SQLite schema has no booster blob.

No loadable `FG_WIND` model artefact exists. The same checkpoint database holds
FG_WIND predictions and booster hashes only. FG_WIND is therefore a later
integration route, not the v0 runtime path.

Full inventory: `reports/tables/runnable_vertical_slice_asset_inventory.csv`.

## 3. Single-issue-time feature feasibility

The existing builder is bulk-oriented: `load_pre_holdout_wide` loads every row
before the holdout, and `build_feature_table` builds every issue time x five
regions. It is correct but too broad for a strict historical replay request and
would preload observations after the requested replay time.

The smallest safe refactor is a thin adapter around the existing builder, not a
second feature implementation:

```python
def build_issue_feature_rows(
    history: pd.DataFrame,
    issue_time: pd.Timestamp,
    config: Mapping[str, Any],
) -> pd.DataFrame:
    """Return five FG0 rows using only t-168h through t-1h history."""
    # Validate timezone, exact hourly grid, regions, and max timestamp == t-1.
    # Append an issue-time shell with PM2.5 values left NaN.
    # Call existing build_feature_table(..., include_current_own=False).
    # Select issue_time and return exact feature_columns(..., "D", "cyclical").
```

The companion loader should calculate its row boundary from the frozen
`data_start` and requested Scenario B cutoff, request no row later than `t-1`,
then retain only the 168 hourly rows `t-168` through `t-1`. The issue-time shell
exists only to give the bulk builder an index row; it must contain no `y(t)`.

A read-only audit probe confirmed that this 168-row adapter produces five rows
that are dataframe-identical to the bulk builder at
`2024-01-15T12:00:00+08:00` (maximum numeric difference `0.0`). A separate
compatibility probe confirmed:

- five issue rows;
- 96 `float32` model columns;
- the frozen ordered hash;
- nine deliberately masked cross-region NaNs per row;
- identical feature lists in all three model payloads and boosters; and
- 15 finite predictions from the tracked artefacts.

The last point is a technical load/predict smoke check only. It is not new
forecast evidence because the loaded models are later full-development refits.

## 4. Authoritative FG0 feature contract

### 4.1 Authority and hash

- Feature group: `FG0_PM25`.
- Historical source group: Phase 3 Group `D`, `cyclical` calendar.
- Feature count: `96`.
- Ordered-list encoding: compact JSON with UTF-8, no whitespace.
- Ordered feature-list SHA-256:
  `9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4`.
- Authoritative machine-readable order:
  `reports/tables/phase3b1_pm25_reference_spec.csv` (`feature_order` 1–96).
- Source feature manifest SHA-256:
  `840deb14ec74d835f83c56cefa5a4fb16e3977e782bfb304b1d2b46ea232697d`.
- Reference-spec CSV SHA-256:
  `78ab6d304b16493bc3666482da708f70fd000a09efc9d476cd5942a734dcea6a`.

Runtime must read the ordered names from the frozen machine-readable source,
calculate the canonical hash, and require equality with both the runtime
registry and every loaded model's payload/booster feature names. It must never
reconstruct order by alphabetic sorting or prose.

### 4.2 Exact ordered names

```text
01 region_north
02 region_south
03 region_east
04 region_west
05 region_central
06 own_pm25_lag_1h
07 own_pm25_lag_2h
08 own_pm25_lag_3h
09 own_pm25_lag_6h
10 own_pm25_lag_12h
11 own_pm25_lag_24h
12 own_pm25_lag_48h
13 own_pm25_lag_72h
14 own_pm25_lag_168h
15 own_pm25_roll_3h_mean
16 own_pm25_roll_3h_median
17 own_pm25_roll_3h_std
18 own_pm25_roll_3h_min
19 own_pm25_roll_3h_max
20 own_pm25_roll_6h_mean
21 own_pm25_roll_6h_median
22 own_pm25_roll_6h_std
23 own_pm25_roll_6h_min
24 own_pm25_roll_6h_max
25 own_pm25_roll_12h_mean
26 own_pm25_roll_12h_median
27 own_pm25_roll_12h_std
28 own_pm25_roll_12h_min
29 own_pm25_roll_12h_max
30 own_pm25_roll_24h_mean
31 own_pm25_roll_24h_median
32 own_pm25_roll_24h_std
33 own_pm25_roll_24h_min
34 own_pm25_roll_24h_max
35 own_pm25_roll_48h_mean
36 own_pm25_roll_48h_median
37 own_pm25_roll_48h_std
38 own_pm25_roll_48h_min
39 own_pm25_roll_48h_max
40 own_pm25_roll_168h_mean
41 own_pm25_roll_168h_median
42 own_pm25_roll_168h_std
43 own_pm25_roll_168h_min
44 own_pm25_roll_168h_max
45 calendar_hour_sin
46 calendar_hour_cos
47 calendar_day_of_week_sin
48 calendar_day_of_week_cos
49 calendar_weekend
50 calendar_month_sin
51 calendar_month_cos
52 cross_north_pm25_lag_1h
53 cross_north_pm25_lag_2h
54 cross_north_pm25_lag_3h
55 cross_north_pm25_lag_6h
56 cross_north_pm25_lag_12h
57 cross_north_pm25_lag_24h
58 cross_north_pm25_lag_48h
59 cross_north_pm25_lag_72h
60 cross_north_pm25_lag_168h
61 cross_south_pm25_lag_1h
62 cross_south_pm25_lag_2h
63 cross_south_pm25_lag_3h
64 cross_south_pm25_lag_6h
65 cross_south_pm25_lag_12h
66 cross_south_pm25_lag_24h
67 cross_south_pm25_lag_48h
68 cross_south_pm25_lag_72h
69 cross_south_pm25_lag_168h
70 cross_east_pm25_lag_1h
71 cross_east_pm25_lag_2h
72 cross_east_pm25_lag_3h
73 cross_east_pm25_lag_6h
74 cross_east_pm25_lag_12h
75 cross_east_pm25_lag_24h
76 cross_east_pm25_lag_48h
77 cross_east_pm25_lag_72h
78 cross_east_pm25_lag_168h
79 cross_west_pm25_lag_1h
80 cross_west_pm25_lag_2h
81 cross_west_pm25_lag_3h
82 cross_west_pm25_lag_6h
83 cross_west_pm25_lag_12h
84 cross_west_pm25_lag_24h
85 cross_west_pm25_lag_48h
86 cross_west_pm25_lag_72h
87 cross_west_pm25_lag_168h
88 cross_central_pm25_lag_1h
89 cross_central_pm25_lag_2h
90 cross_central_pm25_lag_3h
91 cross_central_pm25_lag_6h
92 cross_central_pm25_lag_12h
93 cross_central_pm25_lag_24h
94 cross_central_pm25_lag_48h
95 cross_central_pm25_lag_72h
96 cross_central_pm25_lag_168h
```

### 4.3 Runtime semantics

| Concern | Required runtime rule |
|---|---|
| Scenario | Scenario B only: `issue_time=t`, newest PM2.5 observation `y(t-1)`, direct target times `t+h`. |
| Dtype | Construct all 96 model columns as `float32`; convert prediction scalars to finite Python floats for JSON. |
| Missing values | Preserve `NaN`; do not impute. XGBoost native missing routing is part of the fitted behaviour. Rolling features require complete past-only windows. |
| Region identity | Exactly five one-hot columns in frozen order `north, south, east, west, central`; exactly one is 1 per row. |
| Cross-region masking | All nine cross-lag columns for the row's own source region are deliberately `NaN`; the other four source regions remain active where observations exist. |
| Rolling features | `series.shift(1).rolling(window, min_periods=window)` for 3/6/12/24/48/168h and mean/median/std/min/max. |
| Calendar | Derive cyclical fields and weekend from the issue time in `Asia/Singapore`; do not use raw hour/day/month columns. |
| Ordering | Select `frame[ordered_feature_names]` only after exact set, order, count, dtype, and hash checks. |

`build_feature_table` sorts the five output rows alphabetically by region
(`central, east, north, south, west`), while the canonical project order is
`north, south, east, west, central`. Prediction values must remain joined by
the row's region key, and `ForecastResult` must explicitly reorder regions; it
must never assign outputs by assuming dataframe row order.

## 5. Proposed model-agnostic interfaces

The following is a design contract, not an implementation.

```python
@dataclass(frozen=True)
class ForecastRequest:
    issue_time: datetime
    mode: Literal["HISTORICAL_REPLAY"]
    requested_regions: tuple[Region, ...]
    horizons_hours: tuple[Literal[1, 3, 6], ...]
    route_id: str                 # e.g. xgboost_fg0_phase3_dev_v1
    requested_model_family: str  # XGBOOST, TCN, GRU, MULTIMODAL
    requested_model_version: str | None

@dataclass(frozen=True)
class ForecastPoint:
    region: Region
    horizon_hours: Literal[1, 3, 6]
    target_time: datetime
    predicted_pm25_ugm3: float
    status: Literal["AVAILABLE", "UNAVAILABLE"]

@dataclass(frozen=True)
class ForecastResult:
    schema_version: str
    result_id: str
    issue_time: datetime
    mode: Literal["HISTORICAL_REPLAY"]
    replay_label: str
    observation_cutoff_time: datetime
    model: ModelProvenance
    observations: tuple[ObservationPoint, ...]
    forecasts: tuple[ForecastPoint, ...]
    trend_by_region: tuple[TrendResult, ...]
    input_modalities: tuple[ModalityStatus, ...]
    uncertainty: UncertaintyStatus
    provenance: ForecastProvenance
    warnings: tuple[str, ...]
```

`ModelProvenance` must include `route_id`, `model_family`, `model_version`,
`artifact_status`, `artifact_sha256_by_horizon`, `feature_group`,
`feature_count`, `ordered_feature_hash`, `information_scenario`,
`training_cutoff_by_horizon`, and `eligible_for_scientific_evaluation`.

`ModalityStatus` is the extension point for `PM25`, `WEATHER`, and
`VISUAL_CONTEXT`. FG0 declares only PM25 as used; FG_WIND can later require a
valid weather modality; TCN/GRU can change the model family without changing
the UI; multimodal routing can add visual status only after `V0 PASS`.

The v0 trend rule is not frozen in executable code. Therefore v0 should emit a
machine-readable `trend_by_region.status = NOT_DERIVED` until a separate,
tested rule is frozen; it must not invent rising/stable/falling thresholds.
Likewise, Phase 4B empirical bands must not be attached automatically to these
full-development FG0 artefacts. Set `uncertainty.status = NOT_ATTACHED` with an
explanatory warning until a registered calibration-to-route mapping exists.

## 6. Historical replay safety and allowed range

### 6.1 Hard guards

For every request, the engine must fail closed unless:

1. `issue_time` is an exact timezone-aware SGT hour;
2. `mode == HISTORICAL_REPLAY`;
3. history contains exactly the allowed hourly prefix ending at `t-1`;
4. no `y(t)` or later PM2.5 value is loaded into the feature adapter;
5. all 96 feature-source timestamps are no later than `t-1`;
6. target times equal `t+1`, `t+3`, and `t+6`;
7. both issue time and every target time are before the sealed holdout start;
8. no weather input or post-issue weather correction is requested for FG0;
9. the artefact and feature hashes match the registry; and
10. the result carries `MODE: HISTORICAL REPLAY — NOT LIVE SENSOR DATA`.

The engine must not call `build_direct_target`; target timestamps are arithmetic
metadata only. Historical truth must not be loaded or returned until a separate
replay clock legitimately releases it.

### 6.2 Ranges

The broad data-feasible FG0 issue range, based on a 168-hour history requirement
and all three target times remaining before the holdout, is:

```text
[2014-04-08T01:00:00+08:00, 2025-05-31T12:00:00+08:00]
```

For v0, use the narrower, already frozen six-fold outer-validation allow-list:

```text
[2023-06-11T13:00:00+08:00, 2024-12-02T12:00:00+08:00]
```

This range is continuous, lies wholly before the sealed holdout, is covered by
the local reproducible FG0 feature table, and has frozen out-of-sample
predictions available for regression checks. The example
`2024-08-15T14:00:00+08:00` is inside this range.

This allow-list does **not** make the tracked full-development joblib models
as-of models for those historical issues. With current saved model objects,
there is no issue time that is simultaneously after all model training targets,
has all three targets before the holdout, and remains outside the holdout. The
runtime must therefore declare one of two routes:

- `RETROSPECTIVE_DEVELOPMENT_INFERENCE`: loads the three joblibs; not eligible
  for error evaluation or scientific performance claims; or
- `RECORDED_OUTER_PREDICTION_REPLAY`: uses frozen checkpoint predictions;
  genuinely out-of-sample but does not load a model.

Conflating these routes is prohibited.

## 7. Smallest CLI entry-point plan

Recommended file: `scripts/run_historical_forecast.py`.

```powershell
.venv\Scripts\python.exe scripts/run_historical_forecast.py `
  --issue-time "2024-08-15T14:00:00+08:00" `
  --route xgboost_fg0_phase3_dev_v1 `
  --format human
```

For machine output, use `--format json`; stdout must contain only one complete
JSON document and diagnostics must go to stderr. The runner should:

1. parse `ForecastRequest`;
2. validate the frozen replay allow-list without reading holdout rows;
3. load the exact 168-hour Scenario B history window;
4. build and validate five ordered FG0 rows through the existing builder;
5. resolve all three models through a checksummed relative-path registry;
6. predict once per horizon and key values by region;
7. assemble and validate one `ForecastResult`; and
8. render either the human view or canonical JSON.

Human output should make the limitation visible before values:

```text
MODE: HISTORICAL REPLAY — NOT LIVE SENSOR DATA
ISSUE TIME: 2024-08-15T14:00:00+08:00
MODEL: phase3_xgboost_validation_v1 / FG0_PM25
ARTEFACT STATUS: validation_selected_not_production
REPLAY SEMANTICS: RETROSPECTIVE DEVELOPMENT INFERENCE — NOT NEW EVALUATION

Region | Historical observation at t-1 | +1h | +3h | +6h | Trend | Status
```

### 7.1 JSON schema shape

The canonical service object is one result containing exactly 15 point objects:

```json
{
  "schema_version": "forecast_result_v1",
  "result_id": {"type": "string", "rule": "sha256 of canonical request and route provenance"},
  "mode": {"const": "HISTORICAL_REPLAY"},
  "replay_label": {"const": "MODE: HISTORICAL REPLAY — NOT LIVE SENSOR DATA"},
  "issue_time": {"type": "string", "format": "ISO-8601 with +08:00"},
  "observation_cutoff_time": {"type": "string", "rule": "issue_time minus 1 hour"},
  "regions": {"const": ["north", "south", "east", "west", "central"]},
  "horizons_hours": {"const": [1, 3, 6]},
  "model": {
    "required": [
      "route_id", "model_family", "model_version", "artifact_status",
      "feature_group", "feature_count", "ordered_feature_hash",
      "information_scenario", "eligible_for_scientific_evaluation"
    ]
  },
  "observations": {
    "type": "array",
    "items": {"required": ["region", "observation_time", "value", "unit", "status"]}
  },
  "forecasts": {
    "type": "array",
    "minItems": 15,
    "maxItems": 15,
    "items": {
      "required": [
        "region", "horizon_hours", "target_time",
        "predicted_pm25_ugm3", "status"
      ]
    }
  },
  "trend_by_region": {"type": "array"},
  "input_modalities": {"type": "array"},
  "uncertainty": {"required": ["status", "method", "limitations"]},
  "provenance": {
    "required": [
      "source_dataset_id", "source_snapshot_id", "split_version",
      "feature_manifest_sha256", "artifact_sha256_by_horizon",
      "generated_at", "final_holdout_accessed"
    ]
  },
  "warnings": {"type": "array", "items": {"type": "string"}}
}
```

For MQTT, a transport adapter should deterministically project this result into
five `pm25_forecast_message_v1` regional payloads and derive each `message_id`
from `region + issue_time + model_version`. It must not rerun inference or alter
predictions.

## 8. Streamlit boundary

Streamlit should call one public boundary:

```python
result = forecast_engine.forecast(request)
```

or deserialize the validated `forecast_result_v1` JSON. It may select views,
format units/timestamps, plot returned observations/forecasts, and display
provenance/warnings. It must not:

- read raw or processed research CSV files;
- construct lags, rolling statistics, calendar values, or region encodings;
- import XGBoost or `joblib`;
- choose feature columns or model artefacts;
- calculate targets from future observations;
- retrain/refit; or
- attach uncertainty/trend logic independently.

The same `ForecastResult` instance must feed Streamlit and the MQTT serializer
so both consumers display identical values and versions.

## 9. Required test plan

| Proposed test | Required assertion |
|---|---|
| `test_allowed_development_issue_time` | `2024-08-15T14:00+08:00` succeeds under the v0 allow-list. |
| `test_rejects_holdout_issue_time_without_reading_data` | Any issue at/after `2025-05-31T19:00+08:00` fails before opening the data file. |
| `test_rejects_target_overlap_with_holdout` | An issue after `2025-05-31T12:00+08:00` fails because +6h would enter the sealed period. |
| `test_exact_fg0_contract` | Names, order, count 96, compact-JSON hash, model payload names, and booster names all match. |
| `test_single_issue_matches_bulk_reference` | The 168-hour adapter exactly reproduces frozen bulk FG0 rows for several folds and boundary times. |
| `test_feature_dtypes_and_missing_semantics` | All inputs are `float32`; NaNs survive; exactly nine own-source cross columns are masked per row. |
| `test_scenario_b_history_cutoff` | Loader requests only `t-168..t-1`; injected `y(t)` or later timestamps are rejected. |
| `test_missing_input_history` | Missing timestamps, fewer than 168 rows, wrong timezone, or wrong regions fail with actionable errors; value NaNs remain allowed. |
| `test_five_region_output_completeness` | Exactly one point exists for every region x horizon key; output order is explicitly canonical. |
| `test_target_time_calculation` | Every target is exactly issue time + 1/3/6 hours. |
| `test_deterministic_repeated_prediction` | Repeated requests yield identical point values and canonical result ID. |
| `test_json_round_trip` | ISO timestamps, finite floats, enums, arrays, warnings, and provenance serialize/deserialize without loss. |
| `test_model_version_provenance` | Runtime exposes external model version, per-horizon artefact hash/status, feature hash, split version, and `eligible_for_scientific_evaluation=false`. |
| `test_missing_or_tampered_model` | Missing file, wrong hash, wrong horizon, wrong status, wrong feature names, or non-finite prediction fails closed. |
| `test_no_training_path_imported` | Runtime does not call/import fit, target construction, model-selection, or experiment runners. |
| `test_route_semantics_not_conflated` | Retrospective joblib inference and recorded outer-prediction replay use distinct route IDs and warnings. |
| `test_streamlit_and_mqtt_projection_consistency` | Both adapters preserve all values, timestamps, and model version from the same result. |

Existing tests already cover lag alignment, shift-before-roll, cross-region
masking, deterministic features, Scenario B cutoff, deliberate future timestamp
rejection, split embargoes, model determinism, and frozen feature hashes. The
new tests must cover the runtime integration boundary rather than duplicate
those experiments.

## 10. Exact implementation files recommended

Create or change only these files in the next separately authorised task:

1. Extend `src/pm25_forecasting/features/pm25_features.py` with the thin
   `build_issue_feature_rows` adapter that calls `build_feature_table`.
2. Add `src/pm25_forecasting/forecasting/contracts.py` for immutable request,
   point, result, provenance, modality, trend, and uncertainty types.
3. Add `src/pm25_forecasting/forecasting/runtime.py` for allow-list validation,
   bounded history loading, checksummed artefact loading, prediction, and result
   assembly. It must contain no `.fit()` path.
4. Add `configs/forecast_vertical_slice_v0.json` as a versioned relative-path
   artefact registry with expected model hashes, feature contract, route
   semantics, and the v0 replay allow-list.
5. Add `scripts/run_historical_forecast.py` as a thin CLI over the runtime.
6. Add `tests/test_historical_forecast.py` for the integration tests above.

Do not create Streamlit code in that task. After the engine and JSON contract
pass, a later UI task can consume only `ForecastResult`.

## 11. Readiness conditions, holdout status, and next task

### Conditions before implementation can be called complete

1. Accept `RETROSPECTIVE_DEVELOPMENT_INFERENCE` as the v0 engineering route, or
   separately authorise recreation/persistence of fold models if strict
   model-loaded out-of-sample replay is required.
2. Preserve the `validation_selected_not_production` status and
   `eligible_for_scientific_evaluation=false` in every result and display.
3. Implement the 168-hour Scenario B adapter without duplicating feature logic.
4. Add a checksummed relative-path artefact registry; do not edit frozen
   manifests with historical absolute paths.
5. Keep the narrower six-fold range as the v0 allow-list and reject +6h target
   overlap before reading data.
6. Keep trend and uncertainty explicitly unattached until their runtime rules
   are separately frozen.
7. Recover or supply the missing full-project audit checkpoint if it contains
   additional constraints; do not assume its contents.

### Final-holdout status

`SEALED`. It was not opened, hashed, scored, or used by this audit. The
processed wide-table hash in the asset inventory is copied from the frozen run
manifest rather than recomputed, specifically to avoid reading the full file.

### Recommended next implementation task

Implement the **FG0 historical forecast engine only**: contracts, bounded
Scenario B issue adapter, checksummed joblib registry/loader, three-horizon
prediction assembly, canonical JSON/human CLI, and integration tests. Do not
build Streamlit, MQTT, weather, uncertainty, trend thresholds, or any training
path in that task.

RUNNABLE VERTICAL SLICE CONDITIONALLY READY
