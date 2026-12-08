# Streamlit Historical Replay Demonstrator v0 Implementation

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Implementation date:** 2026-09-05 (Asia/Singapore)  
**Mode:** Strict development-period historical replay  
**Replay fold:** `validation_fold_06`

## Outcome

The first user-facing Streamlit consumer of the verified strict-replay runtime
is implemented and operational. It calls the same Python runtime used by the
CLI and renders the returned `ForecastResult`; it does not shell out to the CLI
or implement a second forecasting pipeline.

```text
date + exact SGT hour selected in Streamlit
  -> ForecastRequest
  -> forecast_strict_replay
  -> ForecastResult
  -> region cards, chart, provenance, limitations, JSON download
```

The browser smoke test executed a real request for
`2024-10-15T14:00:00+08:00` and reproduced the already verified CLI display
values for all five regions.

**STREAMLIT STRICT REPLAY DEMONSTRATOR COMPLETE**

## Entry point and launch

Entry point: `streamlit_app.py`

Launch from the repository root:

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

No environment variable or additional command-line configuration is required.
For verification, the same command was run headlessly on `localhost:8501` with
Streamlit server flags; the standard student launch command above remains the
documented interface.

## Runtime integration boundary

`streamlit_app.py` imports the existing `forecast_strict_replay` runtime and
passes it a `ForecastRequest` through
`request_historical_forecast`. The result returned is required to be the
existing immutable `ForecastResult` type.

The pure presentation adapter is:

`src/pm25_forecasting/dashboard/historical_replay.py`

It performs only these UI responsibilities:

- loads selector start/end/default values from
  `configs/forecast_vertical_slice_v0.json`;
- creates an exact timezone-aware SGT issue time;
- passes one `ForecastRequest` to an injected forecast-runtime function;
- indexes the returned observations, forecasts, and trends by region/horizon;
- creates immutable display rows and chart records;
- selects compact provenance fields from the result; and
- exports `result.to_json()` without changing the schema.

The Streamlit layer does not build PM2.5 lags, rolling statistics, calendar
features, cross-region features, or region encodings. It does not choose FG0
columns, import XGBoost, load or validate boosters, construct targets, fit a
model, select a model, or tune parameters. Those responsibilities remain in
the already verified runtime and feature builder.

## Dependency change

Streamlit was absent from the project environment. One direct runtime
dependency was added, following the repository's exact-pin convention:

```text
streamlit==1.63.0
```

The pin was added to both `pyproject.toml` and `requirements.txt`. Streamlit's
official package metadata requires Python 3.10 or newer and lists Python 3.12;
the project uses Python 3.12.10. Installation retained the existing scientific
versions unchanged:

| Package | Verified version after installation |
|---|---:|
| NumPy | 2.2.6 |
| pandas | 2.3.3 |
| scikit-learn | 1.7.2 |
| XGBoost | 3.1.2 |
| Streamlit | 1.63.0 |

Pip installed Streamlit's normal transitive UI/server dependencies. No frozen
scientific dependency was upgraded or repinned.

## Replay selector

The selector is sourced from the existing runtime registry rather than a
second UI configuration:

| Control | Value |
|---|---|
| Timezone | `Asia/Singapore` |
| Replay start | `2024-09-03T13:00:00+08:00` |
| Replay end | `2024-12-02T12:00:00+08:00` |
| Default | `2024-10-15T14:00:00+08:00` |
| Granularity | Exact date and hour only |

The date control cannot leave the configured fold-06 date range. Hour choices
are restricted to 13:00-23:00 on the first date, 00:00-12:00 on the final date,
and all exact hours on interior dates. The app still passes the request through
the runtime's fail-closed validation; UI constraints do not replace runtime
eligibility, holdout, timezone, or hour-alignment checks.

No final-holdout date or hour is available in the selector.

## User interface

The operating labels remain visible at the top of the page:

```text
HISTORICAL REPLAY
DEVELOPMENT PERIOD
OUT-OF-SAMPLE FOR THE LOADED FOLD MODEL
NOT LIVE
NOT AN OFFICIAL NEA FORECAST
NOT FINAL-HOLDOUT EVIDENCE
```

Each of the five canonical region containers shows:

- `CURRENT · t-1`, explicitly identified as the latest legitimately available
  historical official observation;
- model-generated `FORECAST · +1h`, `+3h`, and `+6h` concentrations;
- presentation-only trend; and
- availability status.

The chart uses only `ForecastResult` values. Its x-axis is hours relative to
issue time: `-1` is the current historical observation and `+1`, `+3`, and `+6`
are model forecasts. Region is the comparison series and the y-axis is PM2.5
concentration in µg/m³. The numerical x-axis avoids categorical-scale browser
warnings while preserving the current-versus-forecast distinction.

## Provenance, limitations, and JSON

The collapsed **Model & Replay Provenance** panel displays result-derived mode,
issue time, timezone, model family/feature group, model version, model pack,
replay fold, training cutoff, information cutoff, feature count/hash, result
status, and runtime warnings. It does not dump a raw manifest.

The visible limitations section states that the route is development replay,
not live, not official, FG0-only, not a classifier or warning system, and not
suitable for medical/public-health decisions. It records rare/high PM2.5 and
rapid changes as known difficult conditions and keeps weather-enhanced final
deployment separately gated.

The holdout wording follows the incident adjudication:

> Final holdout remains sealed for scientific evaluation, with a documented
> prior byte-level procedural access incident.

The **Download ForecastResult JSON** control exports `ForecastResult.to_json()`
using the same `forecast_result_v1` schema as the CLI. No Streamlit-specific
forecast schema exists.

## Error handling

Selector errors and every exception propagated by the fail-closed runtime are
shown as a Streamlit error. The prior result is removed after a failed run.
Missing history, invalid issue time, missing/corrupt pack, checksum mismatch,
and runtime validation errors never produce placeholder or fallback
predictions.

## Tests

Nine focused tests in `tests/test_streamlit_historical_replay.py` cover:

- passing `ForecastRequest` to an injected runtime and receiving the same
  `ForecastResult` instance;
- canonical region order;
- display-row and chart-record construction;
- unchanged `forecast_result_v1` JSON;
- configured bounds and default issue time;
- absence of a final-holdout selector route;
- helper non-mutation of `ForecastResult`;
- runtime-error propagation; and
- absence of feature/model/training functions from the Streamlit entry point.

Validation results:

| Check | Result |
|---|---|
| Focused adapter tests | `9 passed` |
| Full pytest suite | `238 passed in 22.78s` |
| Pip dependency check | `No broken requirements found.` |
| Ruff | `All checks passed!` |

The first sandboxed full-suite attempt produced 213 passes and 25 permission
failures because Windows temporary-directory fixtures could not write under the
managed sandbox. The exact suite was rerun with normal temporary-directory
permissions and passed all 238 tests. This was an execution-environment issue,
not a test failure in the implementation.

## Real Streamlit smoke test

The app started successfully with Streamlit 1.63.0 on `localhost:8501`. The
in-app browser loaded the page, confirmed the default date/hour controls,
activated **Run Historical Forecast**, and inspected the completed DOM and
rendered viewport. A fresh-server rerun produced no application exception. The
built-in Streamlit/Vega chart layer emitted non-fatal `Infinite extent` console
warnings while the chart remained present and interactive; these warnings did
not affect the displayed data or runtime result.

Displayed values at `2024-10-15 14:00 SGT`:

| Region | Current t-1 | +1h | +3h | +6h | Trend | Status |
|---|---:|---:|---:|---:|---|---|
| North | 12.00 | 9.23 | 9.13 | 10.00 | FALLING | AVAILABLE |
| South | 3.00 | 8.48 | 10.33 | 11.65 | RISING | AVAILABLE |
| East | 5.00 | 7.86 | 9.24 | 10.36 | RISING | AVAILABLE |
| West | 5.00 | 7.41 | 9.04 | 10.26 | RISING | AVAILABLE |
| Central | 9.00 | 9.49 | 9.66 | 11.32 | RISING | AVAILABLE |

The values were produced by the existing strict-replay runtime; they are not
hard-coded in the app. Browser QA also confirmed the chart controls, collapsed
provenance panel, incident-qualified holdout wording, visible limitations, and
JSON download button. A browser screenshot was inspected during QA but was not
added as a repository binary artefact.

## Holdout and scope status

- Final holdout: sealed for scientific evaluation, with the documented prior
  byte-level procedural access incident.
- Application access: no final-holdout issue time is selectable; the runtime
  validates eligibility before opening historical input and loads only the
  bounded Scenario B prefix through `t-1`.
- Phase 6: not started and not authorised.
- No live API, 2025-2026 weather, FG_WIND, TCN, GRU, Vision, MQTT, ThingsBoard,
  Raspberry Pi, edge inference, model training, refitting, selection, or tuning
  was implemented.

## Recommended next deployment task

Under a separate authorisation, implement the D1 forecast-service and MQTT
projection as another consumer of the same `ForecastResult`. It should publish
five regional transport messages without re-running inference or changing the
Streamlit/CLI result schema. This recommendation does not start D1 or MQTT in
the current task.

Recommended commit title:

`feat: add Streamlit strict replay demonstrator`
