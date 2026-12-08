# Phase 4B-C Credibility and Proposal-Alignment Patch

## Verdict

**PHASE 4B BOOTSTRAP CORRECTION REQUIRED AND COMPLETED**

The frozen scientific verdict remains **RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT**.

## Frozen-state audit

All frozen invariants passed: 194,400 rows; horizons 1/3/6; folds 01-06; five regions; ordered population hash `a1ab5d2f0e3ed63aac58501ab078c52de6a607d882884b9a57176f5763f79f18`; unchanged FG0_PM25 and FG_WIND lineage; FG_WIND candidate; Scenario B; LATENCY_T_MINUS_2; sealed final holdout; no 2025-2026 weather; PM2.5 checksum `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.

## Corrected moving-block bootstrap

The Phase 4B implementation did not permit an individual block to cross a fold boundary, but it pooled all fold-bounded candidates and sampled globally. Consequently, a replicate could over-represent one fold and under-represent another. Phase 4B-C corrects only this calculation: each fold is sampled independently until its original issue-time count is reached, only the final block is truncated, the same issue-time draw represents all five regions, and FG0/FG_WIND/target rows remain paired.

| horizon_hours | block_length_hours | old_bootstrap_mean_delta | old_lower_2_5_percentile | old_upper_97_5_percentile | corrected_bootstrap_mean_delta | corrected_lower_2_5_percentile | corrected_upper_97_5_percentile | corrected_proportion_below_zero |
|---|---|---|---|---|---|---|---|---|
| 1 | 24 | -0.026226 | -0.033933 | -0.017643 | -0.026328 | -0.034490 | -0.018011 | 1.000000 |
| 3 | 24 | -0.036938 | -0.046114 | -0.028077 | -0.036897 | -0.045547 | -0.028770 | 1.000000 |
| 6 | 24 | -0.023329 | -0.034181 | -0.011864 | -0.023429 | -0.034192 | -0.012558 | 1.000000 |
| 1 | 168 | -0.026132 | -0.036250 | -0.016468 | -0.026062 | -0.034026 | -0.017409 | 1.000000 |
| 3 | 168 | -0.037333 | -0.047463 | -0.027186 | -0.037229 | -0.046523 | -0.029436 | 1.000000 |
| 6 | 168 | -0.023245 | -0.036252 | -0.011135 | -0.023499 | -0.035444 | -0.011771 | 1.000000 |

## Proposal-aligned fixed event: PM2.5 > 55 µg/m³

The classification rule is fixed externally and is not optimized on outer validation.

| horizon_hours | model | positive_event_support | precision | recall | f1 |
|---|---|---|---|---|---|
| 1 | persistence | 90 | 0.633333 | 0.633333 | 0.633333 |
| 1 | FG0_PM25 | 90 | 0.822222 | 0.411111 | 0.548148 |
| 1 | FG_WIND | 90 | 0.818182 | 0.300000 | 0.439024 |
| 3 | persistence | 90 | 0.555556 | 0.555556 | 0.555556 |
| 3 | FG0_PM25 | 90 | 0.687500 | 0.122222 | 0.207547 |
| 3 | FG_WIND | 90 | 0.740741 | 0.222222 | 0.341880 |
| 6 | persistence | 90 | 0.500000 | 0.500000 | 0.500000 |
| 6 | FG0_PM25 | 90 | 0.846154 | 0.122222 | 0.213592 |
| 6 | FG_WIND | 90 |  | 0.000000 | 0.000000 |

Average Precision (PR-AUC) uses each model's continuous PM2.5 prediction as the ranking score:

| horizon_hours | model | positive_event_support | event_base_rate | average_precision_pr_auc |
|---|---|---|---|---|
| 1 | persistence | 90 | 0.001389 | 0.588999 |
| 1 | FG0_PM25 | 90 | 0.001389 | 0.629067 |
| 1 | FG_WIND | 90 | 0.001389 | 0.604148 |
| 3 | persistence | 90 | 0.001389 | 0.413669 |
| 3 | FG0_PM25 | 90 | 0.001389 | 0.539845 |
| 3 | FG_WIND | 90 | 0.001389 | 0.520022 |
| 6 | persistence | 90 | 0.001389 | 0.298768 |
| 6 | FG0_PM25 | 90 | 0.001389 | 0.367290 |
| 6 | FG_WIND | 90 | 0.001389 | 0.333062 |

The fixed event is `y > 55 µg/m³`. `TRAINING_RELATIVE_P90_EVENT` and `TRAINING_RELATIVE_P95_EVENT` instead compare each fold/horizon against thresholds estimated only from that outer-training population. The latter remain valid leakage-safe conditional diagnostics, but they are not the fixed official-band diagnostic.

## Error-tail, calibration-count, and band clarifications

- This subset is conditioned on FG_WIND error magnitude and is retained only to characterize FG_WIND worst cases. It is not used to infer comparative model superiority.
- 194,400 unique fold-horizon calibration row instances per execution; the same population was processed independently twice; 388,800 refers to computational row executions and does not represent 388,800 independent observations.
- Calibration scores were generated using pre-calibration-tail models, while outer-validation point forecasts were produced by the frozen models trained on complete outer-training windows. The fitted calibration model and final point-prediction model are not identical. The resulting intervals are transfer-calibrated empirical residual bands; they do not inherit formal split-conformal finite-sample coverage guarantees. Serial dependence, non-exchangeability and distribution shift remain.

## Low-wind and rainfall diagnostics

Low-wind evaluation was executable from the frozen issue-time-safe wind-speed column. It uses the unchanged Phase 4 bins `[0,2)`, `[2,4)`, `[4,6)`, `[6,8)`, `[8,12)`, and `[12,30)` knots; missing-wind rows are separate. See the dedicated table for horizon/bin metrics. North remains entirely in the missing-wind path.

| horizon_hours | wind_speed_bin_knots | row_count | fg0_mae | fg_wind_mae | paired_mae_delta | fg_wind_bias | fixed55_event_support | fixed55_event_recall | primary_90_empirical_band_coverage |
|---|---|---|---|---|---|---|---|---|---|
| 1 | [0,2) | 8147 | 4.001173 | 3.901392 | -0.099781 | 0.523777 | 7 | 0.000000 | 0.845587 |
| 1 | MISSING_WIND | 15680 | 3.252224 | 3.233646 | -0.018578 | -0.138775 | 30 | 0.600000 | 0.902296 |
| 3 | [0,2) | 8147 | 4.791122 | 4.707540 | -0.083582 | 0.490441 | 8 | 0.000000 | 0.817356 |
| 3 | MISSING_WIND | 15680 | 3.622992 | 3.599352 | -0.023640 | -0.146872 | 26 | 0.384615 | 0.906250 |
| 6 | [0,2) | 8147 | 5.097228 | 5.047601 | -0.049627 | 0.303562 | 3 | 0.000000 | 0.811833 |
| 6 | MISSING_WIND | 15680 | 3.819547 | 3.812063 | -0.007484 | -0.241320 | 17 | 0.000000 | 0.909375 |

Rainfall status: **RAINFALL FAILURE-SLICE PATCH NOT EXECUTABLE FROM FROZEN ARTEFACTS**. No predeclared issue-time-safe evaluation-only rainfall category exists in the frozen Phase 4B inputs. This optional diagnostic does not block the patch.

## Descriptive temporal drift

- validation_fold_02: 90% coverage (1h 83.83%, 3h 83.19%, 6h 82.60%); target level (1h mean 15.41, 3h mean 15.41, 6h mean 15.40); fixed-55 prevalence (1h 0.73%, 3h 0.73%, 6h 0.73%); rapid-rise share (1h 4.68%, 3h 4.60%, 6h 5.29%); calibration quantile (1h 7.08, 3h 7.87, 6h 8.48).
- validation_fold_03: 90% coverage (1h 96.54%, 3h 97.00%, 6h 97.58%); target level (1h mean 9.99, 3h mean 9.99, 6h mean 10.00); fixed-55 prevalence (1h 0.00%, 3h 0.00%, 6h 0.00%); rapid-rise share (1h 2.09%, 3h 1.89%, 6h 1.93%); calibration quantile (1h 8.91, 3h 10.19, 6h 11.26).
- Fold 02 under-coverage coincides with higher target levels, nonzero fixed-55 event prevalence, more rapid rises, and smaller calibration quantiles than Fold 03.
- Fold 03 over-coverage coincides with lower target levels, zero fixed-55 events, fewer rapid rises, and larger calibration quantiles. Its mean 90% coverage was 97.04%, versus 83.21% in Fold 02.
These contrasts are descriptive. They show whether target level, rapid rises, event prevalence, or calibration-quantile shifts coincide with under/over-coverage; they do not identify a causal drift mechanism.

## Mandatory regional qualifications

- North has zero usable local wind measurements. Any FG_WIND improvement is a missing-path or pooled-model structural effect; no observed North wind interpretation is allowed.
- Central primary results depend materially on the frozen station mapping. Alternative-mapping calibration was not reconstructed; Central results are not mapping-independent.

## Scope conclusion

No forecasting model was refitted, no model selection was performed, FG_WIND remains frozen, SHAP was not rerun, and the final holdout remains sealed. The next acquisition phase was not started.
