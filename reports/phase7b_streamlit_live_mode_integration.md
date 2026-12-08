# Phase 7B Streamlit Live/Current Mode Integration

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Date:** 2026-09-19 (Asia/Singapore)  
**Scope:** presentation and runtime integration only; no scientific training,
refit, tuning, final-holdout access, rescoring or result alteration

## 1. App structure and mode separation

The existing `streamlit_app.py` remains the single application entry point. It
now offers two explicit, mutually exclusive modes:

- `HISTORICAL REPLAY`; and
- `LIVE / CURRENT`.

Historical replay retains its existing selector, execution adapter, five-region
display, provenance and JSON export. Its prominent banner now says exactly
`HISTORICAL REPLAY — NOT LIVE SENSOR DATA`. Live/current has its own refresh,
session-state result/error keys and rendering path. Switching modes does not
reinterpret replay output as current data or reuse a failed live result.

The app uses the canonical project title, subtitle and Chinese title. It does
not introduce a second dashboard.

## 2. Exact runtime path used

The live button invokes this single Streamlit adapter:

```text
_execute_live()
  -> run_live_forecast(root=ROOT)
  -> Phase 7A official-source fetch, validation and FG0 inference
  -> LiveForecastRun
  -> pure Streamlit presentation helpers
```

The entry point does not import or call `build_feature_table`,
`build_issue_feature_rows`, `load_verified_model_pack`, XGBoost directly, or
any `.fit(...)` method. `request_live_forecast` checks that the Phase 7A call
returns a valid, complete `LiveForecastRun`; it returns the same object without
recomputing a prediction.

## 3. Source/freshness UI

The top live status area shows:

- official source name and `OFFICIAL` source status;
- source observation timestamp in SGT;
- retrieval timestamp in SGT;
- elapsed source age in minutes;
- `FRESH` or `STALE` classification;
- configured provisional stale threshold;
- fallback state; and
- operational model identity.

A fresh result uses a positive visible status. A stale result uses the prominent
message `STALE INPUT — NOT CURRENT`, remains anchored to its last valid source
timestamp, and is not described as a fresh current forecast. The 90-minute
threshold remains labelled as a provisional operational default.

## 4. Five-region overview and region detail

The live overview contains one card for each canonical region in this order:
North, South, East, West and Central. Each card contains:

- `OFFICIAL CURRENT` PM2.5;
- `PROJECT FORECAST` +1h, +3h and +6h;
- the frozen rising/stable/falling trend cue; and
- availability or stale-input status.

The detail view has a region selector, four metrics, and a table/chart with the
official observation timestamp and each forecast target timestamp. The table
labels the first value `Official current observation` and the other three
`Project forecast +1h/+3h/+6h`; observed and forecast values are not blended.

## 5. Model/provenance display

The source/model provenance expander displays both identities explicitly:

- scientific final-evaluation model identity:
  `phase6a_fg0_pm25_final_evaluation_v1`;
- operational runtime model identity:
  `strict_replay_fg0_fold06_model_pack_v1`.

It also displays the operational role, `same_model_artifacts=False`,
`deployment_refit_performed=False`, the 96-feature FG0 contract, ordered feature
hash, result ID, source endpoint/times and runtime warnings. The UI states that
the identities are distinct and does not imply that the operational pack is the
immutable scientific release.

## 6. Stale/error behaviour

Live presentation is fail closed. A refresh first removes any prior live result.
If the current request fails, the app shows an error code, a plain-language
message and a technical-diagnostics expander; no previous, partial or fake
region cards remain visible.

| Condition | UI code/status | UI behaviour |
|---|---|---|
| Official API/network unavailable | `OFFICIAL_API_UNAVAILABLE` | no live forecast |
| Timeout | `TIMEOUT` | no live forecast |
| Malformed payload | `MALFORMED_RESPONSE` | no live forecast |
| Missing region | `MISSING_REGION` | no partial cards |
| Future/invalid timestamp | `FUTURE_OBSERVATION` or source error | no live forecast |
| Missing/gapped 168-hour history | `INSUFFICIENT_HISTORY` | no live forecast |
| Complete but old source input | `STALE` | anchored result with prominent stale label |
| Feature order/hash/shape mismatch | `FEATURE_CONTRACT_MISMATCH` | no live forecast |
| Model pack load/integrity failure | `MODEL_LOAD_FAILURE` | no live forecast |
| Invalid inference output | `MODEL_INFERENCE_FAILURE` | no live forecast |
| Unexpected presentation-contract failure | `UNEXPECTED_ERROR` | no cards; diagnostics shown |

## 7. Risk-cue policy

The live dashboard implements only the already frozen deterministic
rising/stable/falling direction comparing the +6h continuous forecast with the
latest observation. It is labelled as presentation logic and explicitly not a
classifier, warning, health statement, official threshold or causal claim.

No elevated/high-PM2.5 cue was added because the completed science does not
support a reliable warning-style live cue. Fixed-55 recall is weak in the final
evidence, so omission is more defensible than an unsupported alert label.

## 8. Uncertainty policy

Live mode provides point forecasts only. It does not attach development-stage
`FG_WIND` residual bands to the selected `FG0_PM25` live path and does not show
decorative or unsupported intervals. The limitation is visible in the app.

## 9. Tests run

External I/O remains mocked in normal tests. The Phase 7B tests construct a
deterministic Phase 7A source capture and exercise the verified model pack; the
Streamlit AppTest renders that returned object without network access.

| Check | Result |
|---|---|
| Phase 7B live presentation and Streamlit tests, Phase 7A runtime tests, historical replay, canonical forecast runtime, MQTT and strict-replay reconstruction | `83 passed in 5.62s` |
| Streamlit live complete-result AppTest | included; five regions and both model identities visible |
| Streamlit timeout AppTest | included; diagnostics visible and no region cards |
| Existing historical replay presentation assertions | included; preserved |
| Repository Ruff: `python -m ruff check src scripts tests streamlit_app.py` | `All checks passed!` |
| Python compilation: `python -m compileall -q src scripts streamlit_app.py` | `PASS` |

The test suite verifies mode labels, exact single Phase 7A call, absence of
UI-local feature/inference code, source/freshness fields, five-region ordering,
15 forecast points, current/forecast separation, target timestamps, stale
propagation, both model identities, error mapping, point-only uncertainty text,
and unsupported-claim exclusions.

## 10. Real-source live-render smoke result

The Phase 7A CLI and the rendered Streamlit live mode were both exercised
against the official source on 2026-09-19. The rendered run recorded:

| Field | Value |
|---|---|
| Source | Official data.gov.sg / NEA PM2.5 real-time API |
| Source status / fallback | `OFFICIAL` / `NOT_USED` |
| Source observation timestamp | `2026-09-19T01:00:00+08:00` |
| Retrieval timestamp | `2026-09-19T01:35:00.492332+08:00` |
| Source age | about `35.0` minutes |
| Freshness | `FRESH` |
| Current observations | 5 |
| Forecasts | 15 finite values: five regions × 1h/3h/6h |
| Browser/runtime exception | none |

Rendered values were:

| Region | Official current | +1h | +3h | +6h |
|---|---:|---:|---:|---:|
| North | 19.000000 | 25.312574 | 28.270716 | 30.011379 |
| South | 18.000000 | 22.615511 | 24.492682 | 29.203323 |
| East | 26.000000 | 29.644920 | 33.201862 | 38.674339 |
| West | 33.000000 | 30.708458 | 32.026924 | 33.022579 |
| Central | 32.000000 | 32.110931 | 39.874691 | 42.231544 |

The issue time was `2026-09-19T02:00:00+08:00`; forecast targets were
`03:00`, `05:00` and `08:00` SGT. These are transient operational outputs, not
official NEA forecasts or new scientific evaluation evidence.

## 11. Screenshot/render visual-QA status

Direct browser visual QA inspected both modes in the running local Streamlit
application:

- canonical title/subtitle/Chinese title rendered correctly;
- the historical/live selector and historical non-live warning were prominent;
- the live source status, refresh state and FRESH banner were legible;
- all five region cards rendered with distinct official/project labels;
- the region detail table and chart rendered without overlap or exception;
- the provenance expander exposed both model identities and non-refit status;
- browser console error check returned no errors.

Transient screenshots were inspected during QA. No screenshot binary was added
to the repository because Phase 7B did not require a versioned image artefact.
On narrow viewports the five overview cards compress/stack; the region-detail
view remains the primary readable narrow-screen view.

## 12. Files created or updated

Created:

- `src/pm25_forecasting/dashboard/live_current.py`
- `tests/test_streamlit_live_mode.py`
- `reports/phase7b_streamlit_live_mode_integration.md`

Updated:

- `streamlit_app.py`
- `src/pm25_forecasting/dashboard/__init__.py`
- `tests/test_streamlit_historical_replay.py`
- `README.md`
- `PROJECT_MASTER_STATE.md`
- `RESEARCH_ARCHITECTURE.md`
- `DOCUMENT_REGISTER.md`
- `DECISIONS.md`
- `KNOWN_LIMITATIONS.md`
- `PROGRESS.md`
- `DEPLOYMENT_SCOPE.md`

The scientific report
`Singapore_PM25_Short_Horizon_Forecasting_Report_v0.7_A5.docx`, frozen Phase 6
release, Phase 7A runtime/configuration and model artefacts were not modified.

## 13. Git status and next step

The Phase 7B work remains uncommitted and unstaged: 11 tracked files are
modified and the three Phase 7B files listed above are untracked. No commit or
push was performed. `git diff --check` passed; Git emitted only the repository's
normal LF-to-CRLF working-copy notices. Unrelated frozen/historical artefacts
are preserved, and the v0.7 DOCX is absent from the change inventory.

The next safe step is a user review of the dashboard wording and layout. Cache,
third-party fallback, offline recovery, extra risk cues, uncertainty methods or
a deployment refit each require a separately scoped and governed task.

## Decision table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Extend the existing app with two explicit modes | Existing replay app and Phase 7A source-aware result | Separate/duplicate dashboard | Mode confusion | One entry point; prominent labels and separate state |
| Call Phase 7A exactly once | Static check and mocked adapter test | UI-local feature/model logic | Runtime dependency can fail | Fail closed with diagnostics |
| Show point forecasts only | Frozen FG0 route; FG_WIND bands are non-transferable | Decorative or transferred intervals | Less visual uncertainty information | Honest limitation is visible |
| Limit cues to trend direction | Frozen presentation rule and weak event recall | Unsupported elevated/warning label | Trend may be overinterpreted | Explicit non-warning/non-causal caption |
| Retain both model identities | Phase 7A contract and science/deployment boundary | Imply artefact equivalence | Longer provenance text | No scientific-release confusion |

**PHASE 7B STREAMLIT LIVE MODE READY**
