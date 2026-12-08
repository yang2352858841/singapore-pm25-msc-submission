# Phase 3.1 Information-Set Fairness Audit

## Final Verdict

**PASS WITH OPERATIONAL ASSUMPTION**

The Phase 3.1 analytical outputs are internally consistent and support a fair, scenario-matched comparison on the eight corrected development folds. The final holdout remains sealed and unevaluated.

## Audit Motivation

The original Phase 3 comparison was information-set asymmetric:

- original persistence used `y(t)`;
- original XGBoost used observations only through `y(t-1)`.

This gave persistence access to a more recent PM2.5 observation than XGBoost. A fair comparison requires both methods to use the same information cutoff at forecast issue time. Phase 3.1 therefore evaluates two explicit, scenario-matched information sets and recomputes persistence-relative skill within each scenario.

## Official Evidence and Remaining Uncertainty

The completed source review records that:

- NEA documents one-hour PM2.5 averages and hourly publication across Singapore's five regions [1];
- data.gov.sg documents an hourly PM2.5 feed and exposes separate observation and update timestamp fields [2]-[4].

Neither reviewed source guarantees that the observation labelled `t` is publicly available at the exact hourly boundary `t`. Neither source establishes a guaranteed publication delay or simultaneous regional availability.

**PUBLICATION LATENCY NOT DOCUMENTED**

The selected timing convention is therefore an operational assumption, not an official fact. Historical interval timestamp semantics also remain uncertain: the project treats the labels consistently but does not claim that official documentation establishes interval-start or interval-end semantics.

Official evidence recorded by the completed audit, accessed 2026-07-15:

1. NEA, [Air Pollution FAQs](https://www.nea.gov.sg/our-services/pollution-control/air-pollution/faqs).
2. data.gov.sg, [Real-time API guide](https://guide.data.gov.sg/developer-guide/real-time-apis).
3. data.gov.sg, [PM2.5 real-time API](https://api-open.data.gov.sg/v2/real-time/api/pm25).
4. data.gov.sg, [Annual historical PM2.5 dataset](https://data.gov.sg/datasets/d_468a8a5ff6ab9b781068bd9aaf8792f8/view).

## Primary Operational Scenario

Scenario B is the primary operational scenario:

- issue time is the exact hourly SGT boundary `t`;
- the newest assumed available PM2.5 observation is `y(t-1)`;
- target time is `t+h`;
- persistence uses `y(t-1)`;
- XGBoost uses observations no newer than `t-1`.

This is the conservative primary operational assumption because it does not require the undocumented claim that `y(t)` is already available exactly at boundary time. It freezes the same reproducible information set for persistence and XGBoost, and its selection is based on availability uncertainty rather than metric performance.

## Secondary Sensitivity Scenario

Scenario A is secondary sensitivity evidence:

- current own-region `y(t)` is assumed available;
- persistence uses `y(t)`;
- XGBoost receives the explicit `own_pm25_current` feature;
- current cross-region values remain excluded because simultaneous availability is not established.

Scenario A does not turn boundary-time availability into an official fact. It represents the alternative operational case in which the current own-region observation has been verified as available before forecast issuance.

## Scenario A Results

The following are exact six-decimal macro means from the authoritative Phase 3.1 CSV outputs across all eight corrected development folds:

| Horizon | Persistence MAE | Persistence RMSE | XGBoost MAE | XGBoost RMSE | XGBoost skill |
|---:|---:|---:|---:|---:|---:|
| 1h | 3.020336 | 4.139270 | 2.903173 | 3.876373 | 0.040105 |
| 3h | 4.411562 | 5.989062 | 3.867392 | 5.117575 | 0.124871 |
| 6h | 5.186123 | 6.956462 | 4.280645 | 5.621458 | 0.176142 |

## Scenario B Results

The following are exact six-decimal macro means from the authoritative Phase 3.1 CSV outputs across all eight corrected development folds:

| Horizon | Latency-aligned persistence MAE | Latency-aligned persistence RMSE | XGBoost MAE | XGBoost RMSE | XGBoost skill |
|---:|---:|---:|---:|---:|---:|
| 1h | 3.924630 | 5.360254 | 3.492948 | 4.647709 | 0.111325 |
| 3h | 4.749769 | 6.412480 | 4.019286 | 5.305858 | 0.155446 |
| 6h | 5.343681 | 7.158011 | 4.338409 | 5.691570 | 0.189587 |

## Conclusion Changes

- The 1h XGBoost conclusion changed from negative under the asymmetric comparison to positive under both fair scenarios.
- The 3h XGBoost conclusion remained positive.
- The 6h XGBoost conclusion remained positive.

The original asymmetric comparison is retained only as historical audit context. It is not presented as current evidence because persistence and XGBoost did not share the same information cutoff.

## Leakage and Holdout Controls

Verified evidence from the Phase 3.1 manifest and tests shows that:

- all 24 fold-horizon embargo checks passed;
- zero training, validation, target, feature, or metric rows entered the final holdout;
- zero target-alignment or observation-feature-cutoff violations were recorded in either scenario;
- the six-hour horizon-aware embargo remained active before validation and the holdout;
- the final-holdout loader flags remained `false` for both evaluation and value requests;
- the immutable raw SHA-256 remained `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69` before and after the audit.

No final-holdout performance was evaluated or inspected for this report.

## Verification

The completed audit record reports:

- pytest: 38/38 passed;
- unittest: 38/38 passed;
- Ruff passed;
- Python compilation passed;
- `pip check` passed;
- `git diff --check` passed with line-ending warnings only;
- two complete runs produced byte-identical analytical outputs;
- reproducibility signature: `a943af05c77e25bcd3edeca70c2c44f6c718f57ef5b25bcf59563a25cd7d17dd`.

A separate read-only consistency check for this reconstruction found no internal errors: all six analytical CSV checksums matched the manifest; all table row counts, keys, scenario labels, fold counts, and selected summary rows reconciled; fold-level persistence-relative skills recomputed with a maximum absolute difference of `6.661338147750939e-16`; and summary values recomputed with a maximum absolute difference of `1.7763568394002505e-15`. No XGBoost run was needed.

## Remaining Limitations

- Official publication latency remains undocumented.
- Interval timestamp semantics remain uncertain.
- Scenario A does not establish simultaneous current cross-region availability.
- Model selection and characterization use the same development folds, so selection optimism cannot be excluded.
- Final-holdout performance remains unknown.

These results are rolling-validation evidence rather than final forecasting-performance claims.

## Phase 4 Decision

**Phase 4 SHAP is approved only under the primary Scenario B operational assumption.**

Scenario A must remain sensitivity evidence. Phase 4 is not begun in this task. Any later interpretation must describe model-associated feature contributions and must not make causal pollution-source claims.
