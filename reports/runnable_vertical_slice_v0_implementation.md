# Runnable Forecast Vertical Slice v0 — Strict Replay CLI + JSON

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Assessment date:** 2026-09-05 (Asia/Singapore)  
**Route requested:** Strict Development-Fold Historical Replay  
**Selected replay fold:** `validation_fold_06`

## Current implementation outcome

The complete strict historical replay path is implemented and has executed the
real reconstructed fold-06 XGBoost boosters successfully:

```text
validated historical issue time
  -> bounded Scenario B history ending at t-1
  -> authoritative existing FG0 feature builder
  -> five rows x 96 ordered float32 features
  -> checksum-verified 1h / 3h / 6h fold-06 boosters
  -> 15 direct regional forecast points
  -> presentation-only derived trend
  -> ForecastResult v1
  -> human terminal table and optional canonical JSON
```

The engine performs inference only. Its runtime module contains no model fit,
target construction, parameter selection, or evaluation path. The Phase 4
`FG_WIND` boosters remain rejected; only the independently reconstructed and
equivalence-verified `FG0_PM25` pack is loadable by this route.

The CLI implementation itself is complete and passes its functional and
scientific-provenance gates. The overall task is recorded as **conditionally
complete**, however, because a repository-audit command in this implementation
session mistakenly calculated SHA-256 over the complete processed wide CSV.
That byte-level read included the file's sealed-holdout suffix. No holdout row
was parsed, displayed, scored, used for inference, or used for any model,
feature, threshold, or implementation choice, but the session cannot truthfully
claim zero holdout-file access. The runtime itself remains prefix-bounded and
reports `final_holdout_accessed_by_runtime = false`.

## Executable architecture

| Component | Path | Responsibility |
|---|---|---|
| Runtime registry | `configs/forecast_vertical_slice_v0.json` | Frozen fold, time window, FG0 contract, source lineage, model filenames and hashes |
| Domain contracts | `src/pm25_forecasting/forecasting/contracts.py` | Immutable request, observation, forecast point, trend, provenance and result types |
| Replay engine | `src/pm25_forecasting/forecasting/runtime.py` | Eligibility, contract validation, bounded input, model loading, inference and result assembly |
| Existing feature adapter | `src/pm25_forecasting/features/pm25_features.py` | Exact 168-hour prefix load and five-row single-issue reuse of `build_feature_table` |
| CLI | `scripts/run_historical_forecast.py` | Human table, JSON stdout and JSON file output |
| Integration tests | `tests/test_historical_forecast.py` | Runtime, provenance, leakage, determinism, boundary and JSON checks |

`ForecastRequest` keeps `mode`, `model_family`, `model_pack`, and
`requested_regions` independent of FG0 internals. `ForecastResult` exposes a
stable `forecast_result_v1` schema with issue/information/training times,
current historical observations, 15 forecast points, trend interpretations,
status, warnings, and complete provenance. Later validated model providers can
reuse this contract without moving feature construction or XGBoost into the
consumer.

## Replay and feature contract

| Control | Runtime requirement |
|---|---|
| Replay fold | `validation_fold_06` |
| Eligible issue interval | `2024-09-03T13:00:00+08:00` through `2024-12-02T12:00:00+08:00`, inclusive |
| Training issue cutoff | `2024-09-03T06:00:00+08:00` |
| Information cutoff | issue time minus one hour |
| Scenario | B: latest PM2.5 predictor observation is `y(t-1)` |
| Feature group | `FG0_PM25` |
| Feature shape | five canonical region rows x 96 ordered `float32` predictors |
| Ordered feature hash | `9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4` |
| Direct horizons | 1h, 3h and 6h |
| Final holdout | rejected before historical input is opened |

The runtime reads the ordered names from
`reports/tables/phase3b1_pm25_reference_spec.csv`, verifies that file's
SHA-256, verifies its exact 1..96 order and compact-JSON hash, and then checks
the same count/hash against the replay manifest and every horizon. It calls the
existing `build_feature_table` through the interrupted single-issue adapter;
there is no second lag, rolling, calendar, cross-region, or region-encoding
implementation.

The history loader computes `nrows` from the frozen data start and `t-1`, so it
never requests the issue-time row, a target-time row, or a later row. It retains
exactly `t-168h` through `t-1h`. The issue-time shell contains NaN PM2.5 values
and exists solely to request the existing builder's issue-time feature rows.

## Model-pack validation

Before inference, the engine requires:

- the model-pack manifest and exactly three horizons;
- fold `validation_fold_06`, purpose `STRICT DEVELOPMENT-FOLD REPLAY`, Scenario
  B, corrected split version, 96-feature FG0 count/hash, successful historical
  prediction/metric equivalence, no tuning/selection, and no final-holdout use;
- the exact horizon filename and both registry/manifest SHA-256 identity;
- equality to the historical booster SHA-256;
- a loadable XGBoost booster with 96 features; and
- training issue and maximum-target cutoffs strictly earlier than the replay
  issue time.

The loaded artefacts are:

| Horizon | Path | SHA-256 |
|---:|---|---|
| 1h | `models/strict_replay/fg0_validation_fold_06/fg0_validation_fold_06_h1.ubj` | `38fc044c01346cfaa0bdf29eba89d36ec0b370124e770ba056b28fce74e614f0` |
| 3h | `models/strict_replay/fg0_validation_fold_06/fg0_validation_fold_06_h3.ubj` | `e5a489a7c6db337558349c99bac5d58a9521adfdd612a3ceab5fefe5f1534609` |
| 6h | `models/strict_replay/fg0_validation_fold_06/fg0_validation_fold_06_h6.ubj` | `9311aae6b138039f96e7828d13847e0f5271c931a9538ff88020db4c4bfa72c8` |

No alternative model is substituted when validation fails.

## Trend interpretation

No frozen research trend threshold or classifier exists. The v0 rule is
therefore isolated as `presentation_direction_6h_vs_t_minus_1_v0`: compare the
continuous +6h forecast with the latest legitimately available historical
observation at `t-1`, using zero tolerance. Positive, negative, and exact-zero
differences map to `RISING`, `FALLING`, and `STABLE` respectively.

Every result labels this as `DERIVED_PRESENTATION_ONLY` and warns that it is not
a classifier, warning rule, official category, or scientific threshold. A
missing reference observation produces `NOT_DERIVED` rather than an invented
value.

## Real strict replay execution

Command:

```powershell
.\.venv\Scripts\python.exe scripts\run_historical_forecast.py `
  --issue-time "2024-10-15T14:00:00+08:00" `
  --output-json "reports\examples\strict_replay_20241015T1400+0800.json"
```

Key console output:

```text
STRICT HISTORICAL REPLAY
HISTORICAL REPLAY - DEVELOPMENT PERIOD
OUT-OF-SAMPLE FOR THE LOADED FOLD MODEL
NOT LIVE
NOT AN OFFICIAL NEA FORECAST
NOT FINAL-HOLDOUT EVIDENCE

ISSUE TIME: 2024-10-15T14:00:00+08:00
MODEL FAMILY: XGBOOST / FG0_PM25
MODEL PACK: models/strict_replay/fg0_validation_fold_06
REPLAY FOLD: validation_fold_06
TRAINING CUTOFF: 2024-09-03T06:00:00+08:00
INFORMATION CUTOFF: 2024-10-15T13:00:00+08:00

Region  | Current | +1h   | +3h   | +6h   | Trend   | Status
--------+---------+-------+-------+-------+---------+--------
North   |   12.00 |  9.23 |  9.13 | 10.00 | FALLING | AVAILABLE
South   |    3.00 |  8.48 | 10.33 | 11.65 | RISING  | AVAILABLE
East    |    5.00 |  7.86 |  9.24 | 10.36 | RISING  | AVAILABLE
West    |    5.00 |  7.41 |  9.04 | 10.26 | RISING  | AVAILABLE
Central |    9.00 |  9.49 |  9.66 | 11.32 | RISING  | AVAILABLE
```

`Current` is the official historical observation at the 13:00 SGT information
cutoff. The 15 forecast values were generated by the real loaded boosters, not
hard-coded. An integration test independently joins these values to the
retained Phase 3.3B-2 checkpoint predictions for the same issue/region/horizon
and requires absolute difference at most `1e-12`.

The canonical JSON was written to
`reports/examples/strict_replay_20241015T1400+0800.json`. It parses as
`forecast_result_v1`, status `SUCCESS`, with five regions, three horizons, 15
forecast points, five trend records, model/checkpoint hashes, source lineage,
warnings, and `final_holdout_accessed_by_runtime=false`. `--json` emits only the
JSON document on stdout; `--output-json` writes the same service object while
retaining the human console view.

## Safety and route semantics

This is strict development-fold replay: the loaded models were trained only
through 2024-09-03 and each replay issue is inside their original fold-06 outer
validation interval. It is therefore out-of-sample for the loaded fold model.
It is distinct from the readiness report's rejected retrospective route using
later full-development joblibs and distinct from merely displaying stored
checkpoint predictions.

The output always states historical replay, development period, not live, not
official, and not final-holdout evidence. The engine does not retrieve target
truth, recompute metrics, attach Phase 4B intervals, access weather, or expose
Streamlit/MQTT/ThingsBoard behavior.

Streamlit remains a later task. It should consume only `ForecastResult` or the
validated JSON and must not construct features, select/load models, or rerun
inference independently.

## Validation status

- Focused strict-replay integration suite: 22/22 passed.
- Full repository suite: 229/229 passed in 23.67 seconds.
- Dependency check: `No broken requirements found.`
- Ruff: `All checks passed!`
- JSON-stdout smoke check: parsed `forecast_result_v1`, status `SUCCESS`, 15
  forecast points, with no human-format text mixed into stdout.
- Final Git hygiene commands are recorded in the completion handoff and
  `PROGRESS.md`.

## Current verdict

The strict FG0 historical replay CLI and JSON engine are executable and pass
their technical/scientific-provenance gates. Completion is conditional solely
because the recorded audit checksum command read the holdout-bearing processed
file bytewise outside the runtime path.

**RUNNABLE STRICT REPLAY CLI CONDITIONALLY COMPLETE**

## Historical pre-reconstruction record

The remainder of this report preserves the interrupted provenance audit that
correctly blocked substitution of 114-feature FG_WIND SHAP boosters before the
dedicated FG0 reconstruction was authorised and proven equivalent. Its
`BLOCKED` verdict is superseded by the current implementation outcome above.

### Superseded pre-reconstruction verdict

**STRICT REPLAY VERTICAL SLICE BLOCKED**

Implementation stopped at the mandatory model-provenance gate. The serialized
boosters in the existing Phase 4 SHAP checkpoints are not `FG0_PM25` boosters.
They are the 114-feature `FG_WIND` fold models and their SHA-256 values match
the frozen `FG_WIND` Phase 3.3B-2 checkpoint records exactly. The required
96-feature `FG0_PM25` fold-model hashes are different, and none of those three
hashes occurs among the serialized booster payloads in the 54 Phase 4 SHAP
archives.

The Phase 3.3B-2 SQLite checkpoint ledger retains the strict outer-fold FG0
predictions, metadata and booster SHA-256 values, but not the booster bytes.
Consequently, the requested model-loaded strict replay cannot be completed
without either locating the original FG0 booster bytes or separately
authorising a deterministic recreation/refit. No refit was performed.

## 1. Interrupted working-tree recovery

The existing uncommitted work was inspected before any further edit. The
initial working-tree inventory was:

| Status | Path | Interrupted-work content |
|---|---|---|
| modified | `src/pm25_forecasting/features/pm25_features.py` | Adds bounded 168-hour history loading and a five-row issue-time FG0 adapter. |
| untracked | `reports/project_strategy_execution_checkpoint_2026-09-04.md` | Strategy checkpoint predating this strict-replay attempt. |
| untracked | `reports/runnable_vertical_slice_v0_readiness.md` | P0 readiness audit and proposed runtime contract. |
| untracked | `reports/tables/runnable_vertical_slice_asset_inventory.csv` | Read-only asset inventory. |

The complete diff and each untracked file were read. The partial feature
adapter was preserved. No existing partial file was reverted, overwritten or
restarted.

## 2. Required FG0 fold-06 provenance

The authoritative split is `phase2_chronological_v2_horizon_purged`. The
Phase 3.3B-1 nested split manifest and the Phase 3.3B-2 checkpoint ledger agree
on the following outer-fold definition:

| Property | Frozen value |
|---|---|
| Fold | `validation_fold_06` |
| Outer training issue-time start | `2017-01-01T00:00:00+08:00` |
| Outer training issue-time cutoff | `2024-09-03T06:00:00+08:00` |
| Outer validation start | `2024-09-03T13:00:00+08:00` |
| Outer validation end | `2024-12-02T12:00:00+08:00` |
| Shared embargo | 6 hours |
| Information setting | Scenario B: newest PM2.5 observation is `y(t-1)` |
| Architecture | One pooled direct XGBoost regressor per horizon |
| Horizons | 1h, 3h and 6h |
| Training rows per horizon | 336,255 |
| Validation rows per horizon | 10,800 |

The horizon-specific maximum training target times are 2024-09-03 07:00 SGT
for 1h, 09:00 SGT for 3h and 12:00 SGT for 6h. Each is earlier than the
outer-validation start.

### FG0 feature contract

| Property | Frozen value |
|---|---|
| Feature group | `FG0_PM25` |
| Feature source | Phase 3 Group D, cyclical calendar, Scenario B |
| Feature count | 96 |
| Ordered feature-list SHA-256 | `9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4` |
| Authoritative list | `reports/tables/phase3b1_pm25_reference_spec.csv` |
| Reference-spec file SHA-256 | `78ab6d304b16493bc3666482da708f70fd000a09efc9d476cd5942a734dcea6a` |
| Phase 3 feature-manifest SHA-256 | `840deb14ec74d835f83c56cefa5a4fb16e3977e782bfb304b1d2b46ea232697d` |
| Runtime dtype | `float32` |
| Missing-value behavior | Preserve NaN for XGBoost native missing routing |

### Frozen model configuration

All three FG0 fold-06 models selected
`xgb_p03_deeper_regularized`: `n_estimators=150`, `learning_rate=0.08`,
`max_depth=5`, `min_child_weight=5`, `subsample=0.85`,
`colsample_bytree=0.8`, `reg_alpha=0.1`, and `reg_lambda=2.0`. The execution
controls were `objective=reg:squarederror`, seed/random state `20260713`,
`tree_method=hist`, `n_jobs=1`, and native NaN handling.

### Required FG0 model checksums

| Horizon | Required frozen FG0 booster SHA-256 |
|---:|---|
| 1h | `38fc044c01346cfaa0bdf29eba89d36ec0b370124e770ba056b28fce74e614f0` |
| 3h | `e5a489a7c6db337558349c99bac5d58a9521adfdd612a3ceab5fefe5f1534609` |
| 6h | `9311aae6b138039f96e7828d13847e0f5271c931a9538ff88020db4c4bfa72c8` |

These values come from the immutable Phase 3.3B-2 checkpoint database, whose
current file SHA-256 is
`3c163ee94587a869b115ad0622fa35988e0cd663c3396b32f87ba12e49b97198`.

## 3. Phase 4 SHAP booster validation

Every Phase 4 SHAP `.npz` archive containing `booster_bytes` was scanned
read-only. There are 54 such archives. None contains a booster whose SHA-256
matches any required FG0 checksum.

For the apparent fold-06 candidates in `experiments/shap/phase4/run_1/`, the
embedded metadata and recomputed booster-byte hashes are:

| Horizon | Feature count | Ordered feature hash | Serialized booster SHA-256 | Frozen lineage actually matched |
|---:|---:|---|---|---|
| 1h | 114 | `051c56b6d0f1d8795fbf24051fbdc5fcbe2c9bf49eab5950572af20fe87e81d2` | `5b39058c3c2ea3b354321f844b13b2484ef42e4b239be79e82a3d08a4166ac5f` | `FG_WIND` fold 06 |
| 3h | 114 | `051c56b6d0f1d8795fbf24051fbdc5fcbe2c9bf49eab5950572af20fe87e81d2` | `a56fcd46f77c00f8e0ffad5f878f68ea57f7c523dea1c8db88283358a72943d1` | `FG_WIND` fold 06 |
| 6h | 114 | `051c56b6d0f1d8795fbf24051fbdc5fcbe2c9bf49eab5950572af20fe87e81d2` | `32aa26ae1f20cf79d1768b97852cb2ada25de90d423436654e463cad25a53903` | `FG_WIND` fold 06 |

The same fold identity, training interval, validation interval, horizon,
parameter-set ID and row counts are present because Phase 4 refitted the
frozen `FG_WIND` model on the same fold. Those shared properties do not make
the model scientifically equivalent to FG0: the predictor contract, ordered
feature hash and booster checksum all differ.

The Phase 4 runner confirms the relationship directly: its primary
`fit_and_explain` call uses `groups[FG_WIND]`. The checkpoint metadata records
114 features, and the frozen Phase 4 configuration explicitly declares
`feature_group = FG_WIND`, `feature_count = 114` and ordered feature hash
`051c56...e81d2`.

## 4. Fail-closed implementation consequence

The following required chain cannot presently be completed:

```text
valid issue time in validation_fold_06
  -> exact frozen FG0 feature construction
  -> existing persisted fold-06 FG0 booster loading  [BLOCKED: bytes absent]
  -> five-region predictions at 1h / 3h / 6h
  -> ForecastResult
  -> CLI / optional JSON output
```

Building the runtime around the available Phase 4 booster would silently
change `FG0_PM25` to `FG_WIND`, require 18 weather predictors, and violate the
authorised route. Using only the first 96 inputs of a 114-feature booster is not
a valid conversion and would not reproduce the frozen FG0 model. Labelling the
FG_WIND booster as FG0 is prohibited.

No source implementation beyond the already interrupted feature adapter was
continued, no strict replay CLI was created or executed, and no prediction was
presented as a strict FG0 outer-validation replay. No model was fitted,
selected or tuned.

## 5. Safety boundary status

| Boundary | Status |
|---|---|
| Final holdout | `SEALED`; not loaded, scored or inspected |
| 2025–2026 weather acquisition | Not performed |
| Model selection / tuning | Not performed |
| Model refit | Not performed |
| Frozen scientific results | Not modified |
| Streamlit / MQTT / ThingsBoard | Not implemented |
| TCN / GRU / Vision | Not started |

## 6. Unblocking requirement

Strict replay can resume without refitting if the original serialized booster
bytes are supplied and independently hash to the three required FG0 values
above. If those bytes cannot be recovered, recreating the models would be a
separately authorised deterministic refit and would need to prove the same
training rows, targets, features, parameters, environment, predictions and
booster hashes before being accepted as the frozen fold models.

Until one of those conditions is met, the only genuine out-of-sample FG0
artefact available for fold 06 is recorded prediction replay from the
Phase 3.3B-2 checkpoint database; it does not satisfy the requested persisted
model-loading step.

## 7. Verification commands

| Command | Result |
|---|---|
| `.venv\Scripts\python.exe -m pytest -q` | `203 passed in 20.99s` after rerunning with normal temp/checkpoint filesystem access. The initial sandboxed run had 19 permission errors and 184 passes. |
| `.venv\Scripts\python.exe -m pip check` | `No broken requirements found.` |
| `.venv\Scripts\python.exe -m ruff check src scripts tests` | `All checks passed!` after rerunning with normal cache filesystem access. |
| `git diff --check` | Passed; Git reported only line-ending conversion warnings. |
| `git status --short` | Completed and retained in the session handoff. |
| `git diff --stat` | Completed; untracked reports are intentionally not included by Git's default diff-stat behavior. |

A real CLI strict replay was not executed because no strict-replay CLI exists
yet and, more importantly, the persisted fold-06 FG0 booster precondition
failed. Fabricating a CLI result with the FG_WIND booster would violate the
fail-closed requirement.

**STRICT REPLAY VERTICAL SLICE BLOCKED**
