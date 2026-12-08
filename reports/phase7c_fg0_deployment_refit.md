# Phase 7C FG0 Operational Deployment Refit

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Date:** 2026-09-19 (Asia/Singapore)  
**Verdict:** `PHASE 7C DEPLOYMENT REFIT READY`

## 1. Boundary and identities

Phase 7C creates an operational model pack only. Scientific evaluation was
completed first, on 2026-09-18, under the immutable protocol
`phase6a_fg0_pm25_final_evaluation_v1`. The deployment pack did not exist when
that scientific score was produced and cannot alter it.

- deployment identity: `fg0_pm25_deployment_refit_v1`;
- scientific identity: `phase6a_fg0_pm25_final_evaluation_v1`;
- historical replay identity: `strict_replay_fg0_fold06_model_pack_v1`;
- operational role: `DEPLOYMENT_REFIT_NOT_SCIENTIFIC_EVALUATION_MODEL`.

These are three distinct fitted-model/evidence roles. Phase 7C performs no
scientific rescore, post-score tuning, model-family selection, event-definition
change or scientific result mutation.

## 2. Frozen configuration

The refit reuses the already-selected configuration without search:

| Item | Frozen value |
|---|---|
| Feature group | `FG0_PM25` |
| Parameter set | `xgb_p03_deeper_regularized` |
| Architecture | one pooled direct XGBoost regressor per horizon |
| Horizons | 1 h, 3 h and 6 h |
| Regions | North, South, East, West and Central |
| Seed | `20260713` |
| Fits | exactly 3 |
| Search / family selection | 0 / none |
| Early stopping | none |
| Trees | 150 |
| Learning rate | 0.08 |
| Maximum depth | 5 |
| Minimum child weight | 5 |
| Row / column subsampling | 0.85 / 0.8 |
| L1 / L2 regularisation | 0.1 / 2.0 |
| Tree method / jobs | `hist` / 1 |

The authoritative execution config is
`configs/phase7c_fg0_deployment_refit_v1.json` with SHA-256
`0b11e552cb0a0318569eea57064fe6762565ab18bcf4c87073997a9dca7bb9fa`.

## 3. Exact deployment training population

The source is the complete official regional-hourly table
`data/processed/pm25/pm25_regional_hourly_wide.csv`, spanning
`2014-04-01T01:00:00+08:00` through `2026-06-01T00:00:00+08:00` for feature
and observed-target construction. Phase 7C uses all legitimate labelled rows
per horizon, including observations formerly in the final holdout because the
one-time scientific evaluation had already closed. Missing targets are
excluded; future or unobserved targets are prohibited.

| Horizon | Issue-time range (SGT) | Target-time range (SGT) | Rows | Rows per region |
|---|---|---|---:|---:|
| 1 h | 2014-04-01 01:00 to 2026-05-31 23:00 | 2014-04-01 02:00 to 2026-06-01 00:00 | 533,245 | 106,649 |
| 3 h | 2014-04-01 01:00 to 2026-05-31 21:00 | 2014-04-01 04:00 to 2026-06-01 00:00 | 533,235 | 106,647 |
| 6 h | 2014-04-01 01:00 to 2026-05-31 18:00 | 2014-04-01 07:00 to 2026-06-01 00:00 | 533,220 | 106,644 |

The horizon-specific issue-time cutoffs ensure every final target is observed
and no later than `2026-06-01T00:00:00+08:00`.

## 4. Feature and model-pack integrity

The deployment pack contains exactly three UBJ boosters, one feature contract,
one training-population record and one pack manifest. It contains no duplicated
training data.

- feature count: 96 ordered Scenario B features;
- feature-list SHA-256:
  `9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4`;
- latest own-region observation at issue time: `y(t-1)`;
- feature semantics and ordering: unchanged from FG0;
- persisted inference maximum absolute difference: `0.0` for all horizons;
- pack manifest SHA-256:
  `83f60b196f1ecc190c22b407baa72be2224c4d02deb3d3766e4c575ccc87ecf0`.

| Horizon | Model file | SHA-256 |
|---|---|---|
| 1 h | `fg0_pm25_deployment_refit_h1.ubj` | `fc9c6290a927d060127b18a5f0e74479e179e4aa1ca4b3d4f3fa2384eba717db` |
| 3 h | `fg0_pm25_deployment_refit_h3.ubj` | `9260951b1d973bb9786e0250de9f8f916505d44d8c3b0fdf61b42706782b1671` |
| 6 h | `fg0_pm25_deployment_refit_h6.ubj` | `9f3e21d6c2f3f667dda728ddd7c8e715cb6f3583c10aa526a44bcc3f6b55b811` |

Training ran from `2026-09-19T10:22:36+08:00` to
`2026-09-19T10:23:36+08:00`. The recorded environment is Python 3.12.10,
XGBoost 3.1.2, NumPy 2.2.6, pandas 2.3.3 and scikit-learn 1.7.2.

## 5. Runtime and UI integration

`LIVE / CURRENT` now loads `fg0_pm25_deployment_refit_v1` by default through
the existing Phase 7A feature path and canonical `ForecastResult` schema. It
still requires an exact contiguous 168-hour official history and returns five
regions by three horizons (15 forecasts). The UI shows the operational and
scientific identities separately and states that the deployment refit is not
new scientific evidence.

`HISTORICAL REPLAY` is unchanged: it continues through
`forecast_strict_replay` and `strict_replay_fg0_fold06_model_pack_v1`. A
test-only live compatibility mode can load the fold-06 pack, but normal live
CLI/UI operation does not expose scientific-model selection.

A fixed mocked 168-hour capture passed through both the fold-06 and deployment
packs. Both paths preserved the exact 96-feature hash, `forecast_result_v1`,
five-region/three-horizon shape and deterministic repeated output. Predictions
were allowed to differ.

## 6. Real-source operational smoke

One official-source smoke ran at retrieval time
`2026-09-19T10:29:34.426343+08:00` against `GET
/v2/real-time/api/pm25`.

- source status: `OFFICIAL`; fallback: `NOT_USED`;
- source observation time: `2026-09-19T10:00:00+08:00`;
- freshness: `FRESH` (age 29.57 minutes under the provisional 90-minute rule);
- input admitted: exactly 168 contiguous hours and five official regions;
- output: 15 finite forecasts, status `SUCCESS`;
- model identity: `fg0_pm25_deployment_refit_v1`;
- feature contract: 96 features with the frozen FG0 hash;
- runtime error: none.

This is operational smoke evidence only. It is not a holdout evaluation or a
new forecast-accuracy result.

## 7. Scientific boundary and validation

The deployment runner snapshots and verifies the immutable Phase 6 release
before and after training. The final release execution-manifest SHA-256 remains
`9e4250de187f80a234173571fd7976c250d8d13fd9ba90b5a9bb8d68770a98c8`,
and every recorded release member hash remains unchanged. The deployment pack
is published to a separate no-overwrite directory.

Validation completed without invoking the scientific evaluator:

- 43 deployment/live/Streamlit/final-release-protection tests passed;
- 35 historical replay/reconstruction tests passed;
- total focused tests: 78 passed;
- Ruff: passed on all changed Python sources and tests;
- Python compilation: passed for `src`, `scripts`, `tests` and
  `streamlit_app.py`;
- no final scientific rerun, rescore, commit or push occurred.

## 8. Limitations

- The deployment refit has no independent post-refit accuracy estimate; former
  final-holdout observations are now training data and cannot be reused for a
  new scientific claim.
- Live output remains point forecasts only. No `FG_WIND` residual bands,
  weather route, neural model or validated warning layer is attached.
- The 90-minute stale threshold remains a provisional operational default.
- Official API/network failures still fail closed; persistent offline cache and
  third-party fallback are not implemented.
- Rising/stable/falling remains deterministic presentation logic, not a health,
  causal or official-alert statement.

## 9. Artefacts

- `configs/phase7c_fg0_deployment_refit_v1.json`
- `models/deployment/fg0_pm25_deployment_refit_v1/`
- `reports/tables/phase7c_fg0_deployment_refit_manifest.json`
- `scripts/run_phase7c_deployment_refit.py`
- `src/pm25_forecasting/forecasting/deployment_refit.py`
- `tests/test_phase7c_deployment_refit.py`

Phase 7D demo/public-deployment work may proceed under separate explicit scope,
while preserving fail-closed source handling, operational/scientific identity
separation and the immutable Phase 6 release. Phase 7C does not itself
authorise public hosting, production-service claims, new scientific scoring or
another refit.
