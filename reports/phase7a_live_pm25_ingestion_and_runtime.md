# Phase 7A — Live/Current PM2.5 Ingestion and Forecast-Runtime Adapter

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Implementation date:** 2026-09-19 (Asia/Singapore)  
**Phase identity:** `phase7a_live_pm25_runtime_v1`  
**Scope:** operational/demonstration implementation only  
**Verdict:** `PHASE 7A LIVE PM2.5 RUNTIME READY`

## 1. Outcome and preserved boundary

Phase 7A implements an official-source-first live/current PM2.5 path that:

1. retrieves official five-region current and recent hourly PM2.5 observations;
2. validates exactly North, South, East, West and Central;
3. requires a contiguous 168-hour history ending at the latest observation;
4. delegates feature generation to the existing frozen 96-feature Scenario B
   FG0 builder;
5. loads the existing checksum-verified strict-replay FG0 model pack;
6. emits one canonical `ForecastResult` for five regions and 1 h, 3 h and 6 h;
7. wraps it with source, observation, update, retrieval and freshness metadata;
8. labels stale anchored outputs without fabricating unseen observations; and
9. keeps the current observation section separate from project-model forecasts.

No scientific model was trained, refitted, selected or tuned. The final
holdout was not rescored. No final scientific metric or release artefact was
changed. No weather enters the live path, and no deployment refit occurred.

## 2. Reused infrastructure

The implementation reuses rather than duplicates:

- `ForecastRequest`, `ForecastPoint`, `HistoricalObservation`, `TrendResult`,
  `ForecastProvenance` and `ForecastResult`;
- `build_issue_feature_rows`, which delegates to the authoritative Phase 3
  feature builder;
- the exact 96-feature FG0 reference specification and ordered hash;
- `load_verified_model_pack`, including manifest, checksum, feature and model
  validation;
- the verified `models/strict_replay/fg0_validation_fold_06` pack; and
- the existing deterministic +6 h trend derivation.

The new code is limited to source ingestion, freshness/provenance handling,
live orchestration and a JSON CLI. MQTT and Streamlit remain downstream
consumers and contain no second forecasting path.

## 3. Official source policy

Primary source:

| Field | Value |
|---|---|
| Source | Official data.gov.sg / NEA PM2.5 real-time API |
| Endpoint | `https://api-open.data.gov.sg/v2/real-time/api/pm25` |
| Endpoint identity | `GET /v2/real-time/api/pm25` |
| Documented cadence | Hourly |
| Spatial structure | Five major Singapore regions |
| Unit | `µg/m3` in the official documentation; internal field `ug/m3` |
| Observation time | `data.items[].timestamp` |
| Update time | `data.items[].updatedTimestamp` |
| Regional readings | `data.items[].readings.pm25_one_hourly` |
| API key | Optional for this tested public route; `DATA_GOV_SG_API_KEY` is supported for higher documented rate limits |

Official documentation:

- <https://guide.data.gov.sg/developer-guide/real-time-apis>
- <https://guide.data.gov.sg/developer-guide/api-overview/api-rate-limits>

The source identity is registered once under `current_pm25` in
`configs/data_sources.json`. Runtime timeouts, throttling, history length and
freshness policy are isolated in `configs/live_pm25_runtime_v1.json`.

No third-party fallback was necessary or added. If the official source is
unavailable, the command fails with an explicit error instead of silently
switching source or producing a fake valid forecast. A future fallback must be
separately configured, labelled `THIRD_PARTY`, and tested before use.

## 4. Live data contract

Every successful source capture records:

- source ID and human-readable source name;
- exact source URL and endpoint identity;
- retrieval timestamp;
- source observation timestamp;
- official source update timestamp;
- region;
- PM2.5 value;
- unit;
- freshness age and classification;
- official/fallback status.

Parsing fails closed on a non-zero API code, missing data/items, invalid JSON,
timezone-free timestamps, non-hourly observation timestamps, inconsistent
dates, update times before observation times, duplicate timestamps, duplicate
regions, missing/unknown regions, non-numeric values, non-finite values and
negative values.

The canonical internal region order remains:

```text
north, south, east, west, central
```

The source-aware JSON presents the human labels exactly as:

```text
North, South, East, West, Central
```

## 5. Freshness and stale policy

The qualitative rule follows Phase 6A:

- forecast from the latest valid available history when the feature contract
  passes;
- anchor `issue_time` to one hour after the last valid observation;
- keep target times relative to that anchored issue time;
- never advance through or synthesize unseen hours;
- show exact source time, retrieval time and age; and
- label stale input prominently.

The product-level stale threshold remains provisional. Phase 7A isolates the
default as:

```text
stale_after_minutes = 90.0
policy_status = PROVISIONAL_OPERATIONAL_DEFAULT
```

This is not represented as supervisor-approved. At exactly 90 minutes the
source is `FRESH`; above 90 minutes it is `STALE`. A stale result retains
forecasts only when the complete real 168-hour history exists; its result and
every forecast point are labelled as stale-input output.

## 6. Live FG0 feature construction

The adapter requires exactly 168 contiguous hourly source timestamps from
`t-168h` through `t-1h`. All five regional values must exist at every hour.
Missing timestamps or regions produce `INSUFFICIENT_HISTORY` or
`MISSING_REGION`; no forward-fill, interpolation or fabricated value is used.

The existing builder produces:

- own-region lags;
- past-only shifted rolling statistics;
- deterministic calendar features;
- cross-region lags with the row region deliberately masked; and
- one-hot region identity.

Contract checks require exactly five rows by 96 `float32` features in canonical
region and feature order. The ordered feature-list SHA-256 remains:

```text
9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4
```

## 7. Scientific versus operational model identity

These identities are deliberately separate:

| Role | Identity | Meaning |
|---|---|---|
| Final scientific evaluation | `phase6a_fg0_pm25_final_evaluation_v1` | Immutable one-time Phase 6 release; not rerun or modified here |
| Scientific configuration | `FG0_PM25 / xgb_p03_deeper_regularized / seed 20260713` | Frozen scientific route |
| Operational live runtime | `strict_replay_fg0_fold06_model_pack_v1` | Existing verified development-fold strict-replay model pack used for demonstration |
| Deployment refit | `false` | No all-history or post-evaluation refit exists |

The operational artefacts are not silently called the final scientific model.
The wrapper reports `same_model_artifacts=false`, the pack path, fold identity,
training cutoff, model hashes and the explicit operational role
`DEVELOPMENT_FOLD_MODEL_USED_FOR_LIVE_DEMONSTRATION`.

## 8. Output schema and command

Run from the repository root:

```powershell
.\.venv\Scripts\python.exe scripts\run_live_forecast.py live
```

Compact JSON:

```powershell
.\.venv\Scripts\python.exe scripts\run_live_forecast.py live --compact
```

The top-level `live_pm25_runtime_v1` object contains:

- `source`;
- `freshness`;
- `model_identity`;
- `current_observations`; and
- `forecast_result` using the existing `forecast_result_v1` structure.

Current official observations are not placed in the `forecasts` list. Every
forecast has a region, direct horizon, target time, predicted PM2.5 value and
availability/stale-input status. The derived trend remains presentation-only.

## 9. Error handling

No failure is converted into placeholder observations or forecasts. Stable
error codes include:

| Condition | Error/status |
|---|---|
| Official API unavailable / HTTP/network failure | `OFFICIAL_API_UNAVAILABLE` |
| Timeout | `TIMEOUT` |
| Invalid JSON/schema/timestamp/value | `MALFORMED_RESPONSE` |
| Missing region | `MISSING_REGION` |
| Duplicate region/timestamp | `DUPLICATE_REGION` / `DUPLICATE_OBSERVATION` |
| Observation timestamp in the future | `FUTURE_OBSERVATION` |
| Stale but complete input | successful result with `STALE` classification/status |
| Missing/gapped 168-hour history | `INSUFFICIENT_HISTORY` |
| Feature order/hash/shape mismatch | `FEATURE_CONTRACT_MISMATCH` |
| Model manifest/file/hash/load failure | `MODEL_LOAD_FAILURE` |
| Non-finite or invalid model output | `MODEL_INFERENCE_FAILURE` |

The normal unit suite mocks external I/O. Network availability is not required
for unit-test success.

## 10. Manual official-source smoke test

One live network smoke test passed on 2026-09-19:

| Field | Recorded value |
|---|---|
| Source observation timestamp | `2026-09-19T00:00:00+08:00` |
| Official update timestamp | `2026-09-19T00:30:51+08:00` |
| Retrieval timestamp | `2026-09-19T00:40:39.155757+08:00` |
| Age | `40.65259595` minutes |
| Freshness | `FRESH` |
| Source status | `OFFICIAL` |
| Fallback status | `NOT_USED` |
| History | 168 contiguous hourly five-region observations |
| Feature contract | 5 rows × 96 ordered `float32` predictors; hash matched |
| Forecast output | 15 finite values: five regions × 1 h/3 h/6 h |
| Runtime model | `strict_replay_fg0_fold06_model_pack_v1` |

Smoke-test values are operational point-in-time output, not new scientific
evaluation evidence and not an official NEA forecast.

## 11. Validation

| Check | Result |
|---|---|
| Phase 7A focused tests | `14 passed in 1.64s` |
| Existing replay/Streamlit/MQTT/reconstruction tests | `50 passed in 3.40s` |
| Repository Ruff | `All checks passed!` |
| Python compilation | `PASS` |
| Dependency check | `No broken requirements found.` |
| Real official-source smoke | `PASS` |

A repository-wide `.venv` test attempt was also run as a diagnostic. It is not
the Phase 7A acceptance suite: collection stops at the historical GRU gate
because the general `.venv` does not contain optional PyTorch. A second broad
non-GRU run produced 384 passes, one skip, seven failures and five errors from
the same missing optional neural dependency, frozen Phase 5B environment/hash
expectations, one absent historical SQLite WAL file and a historical Phase 6B
preflight assertion whose pre-release readiness state is superseded by the
completed immutable release. The required Phase 7A and existing runtime/replay
tests pass independently.

## 12. Known limitations and Streamlit readiness

- The current operational model is a verified 2024 development-fold model, not
  the final scientific model artefact set and not a deployment refit.
- The default 90-minute stale threshold is provisional and configuration-bound.
- There is no third-party fallback, cache, offline recovery or automatic retry
  beyond bounded daily pagination and rate-aware pacing.
- Building 168 hours through documented daily queries requires multiple API
  calls and therefore depends on source availability and rate limits.
- Live output has not yet been wired into `streamlit_app.py`; the existing
  strict historical replay remains unchanged.
- Live forecasts inherit the project's known weak performance on rare high
  PM2.5 and rapid-rise conditions and are not a warning system.

The source-aware result is ready for Streamlit integration because it exposes
current observations, forecasts, freshness, provenance, warnings and both
model identities in one deterministic contract. Streamlit integration itself
remains a separate UI task.

## 13. Files created or updated

Created:

- `configs/live_pm25_runtime_v1.json`
- `src/pm25_forecasting/data/live_pm25.py`
- `src/pm25_forecasting/forecasting/live.py`
- `scripts/run_live_forecast.py`
- `tests/test_live_pm25_runtime.py`
- `reports/phase7a_live_pm25_ingestion_and_runtime.md`

Updated:

- `configs/data_sources.json`
- `src/pm25_forecasting/forecasting/__init__.py`
- current README/governance/status ledgers listed by the final Git inventory.

## Decision table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Use official data.gov.sg / NEA v2 PM2.5 | Current official documentation and successful live smoke | Add an unnecessary third-party source | Official outage stops live operation | Fail closed; no mislabeled fallback |
| Reuse strict-replay FG0 pack | Existing verified runtime path and model hashes | Deployment refit or final-release mutation | Older development-fold artefacts may drift operationally | Label model identity and role explicitly |
| Require exact 168-hour history | Frozen maximum FG0 lookback and builder contract | Fill/interpolate gaps | Live command may refuse incomplete periods | Emit `INSUFFICIENT_HISTORY` |
| Use a provisional 90-minute stale threshold | Qualitative stale policy is frozen; wider product threshold was unresolved | Pretend supervisor approval or hide age | Threshold may need later adjustment | Isolate it in versioned configuration |
| Keep current observations outside forecasts | Existing `ForecastResult` distinction and source policy | Forward official values as predictions | Nested schema requires UI adaptation | Source-aware wrapper preserves both boundaries |

**PHASE 7A LIVE PM2.5 RUNTIME READY**
