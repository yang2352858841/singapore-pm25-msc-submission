# Phase 3.3B-2A Incremental Wind Availability-Control Diagnostic

## Scientific verdict

**WIND MEASUREMENTS PROVIDE INCREMENTAL VALUE BEYOND AVAILABILITY CONTROLS**

The effect is small and development-fold only. Control fields are data-availability indicators, not physical meteorological effects. The final holdout remained sealed, 2025-2026 weather was not acquired, and SHAP was not run.

## Exact control definition

`FG0_PLUS_WIND_CONTROLS` contains all 96 frozen `FG0_PM25` predictors followed by exactly 14 frozen wind-related `count_or_flag` fields. It excludes wind speed, direction sine, direction cosine, direction resultant magnitude, temperature/humidity values, and rainfall.

- Feature count: 110.
- Ordered feature hash: `53dd035caf92d9442cf5710fd84ef08f8629515dbed49c1f5cc5fe69e9d38c5c`.
- Frozen FG0 ordered hash: `9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4`.
- Frozen FG_WIND ordered hash: `051c56b6d0f1d8795fbf24051fbdc5fcbe2c9bf49eab5950572af20fe87e81d2`.

## Runtime and reproducibility

- Initial two-run training invocation: 1288.5 seconds.
- Atomic checkpoint write span: 1271.0 seconds.
- Summed model-fit time: 1235.8 seconds.
- Final checkpoint-resume/report invocation: 18.4 seconds.
- Atomic checkpoint records: 144.
- Two complete nested runs: True.
- Maximum prediction difference: 0.
- Maximum metric difference: 0.

## Selected configurations

| horizon_hours | outer_fold | selected_parameter_set_id_run_1 | selected_parameter_set_id_run_2 | selection_identical |
| --- | --- | --- | --- | --- |
| 1 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 1 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 1 | validation_fold_03 | xgb_p02_shallow_regularized | xgb_p02_shallow_regularized | True |
| 1 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 1 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 1 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 3 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 3 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 3 | validation_fold_03 | xgb_p01_balanced | xgb_p01_balanced | True |
| 3 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 3 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 3 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 6 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 6 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 6 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 6 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 6 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |
| 6 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True |

## FG0 plus wind-control metrics

| horizon_hours | mae_mean | mae_std | rmse_mean | persistence_skill_mean |
| --- | --- | --- | --- | --- |
| 1 | 3.506657 | 0.386079 | 4.665290 | 0.118262 |
| 3 | 3.996432 | 0.503608 | 5.268977 | 0.167663 |
| 6 | 4.319327 | 0.602014 | 5.677044 | 0.201460 |

## Paired incremental comparisons

Negative delta is improvement.

| comparison | horizon_hours | mean_delta_mae | mean_delta_rmse | wins | losses | ties |
| --- | --- | --- | --- | --- | --- | --- |
| controls_vs_fg0 | 1 | 0.004554 | 0.005375 | 1 | 5 | 0 |
| controls_vs_fg0 | 3 | 0.002884 | -0.000064 | 2 | 4 | 0 |
| controls_vs_fg0 | 6 | 0.001850 | 0.004250 | 3 | 3 | 0 |
| total_wind_vs_fg0 | 1 | -0.026540 | -0.025098 | 5 | 1 | 0 |
| total_wind_vs_fg0 | 3 | -0.036451 | -0.046024 | 6 | 0 | 0 |
| total_wind_vs_fg0 | 6 | -0.023265 | -0.025723 | 5 | 1 | 0 |
| wind_measurements_vs_controls | 1 | -0.031094 | -0.030473 | 5 | 1 | 0 |
| wind_measurements_vs_controls | 3 | -0.039335 | -0.045960 | 6 | 0 | 0 |
| wind_measurements_vs_controls | 6 | -0.025115 | -0.029972 | 5 | 1 | 0 |

## Gain attribution

| horizon_hours | total_gain | control_gain | measurement_gain | control_gain_share | measurement_gain_share | attribution_label |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.026540 | -0.004554 | 0.031094 | -0.171581 | 1.171581 | controls_explain_none_or_little |
| 3 | 0.036451 | -0.002884 | 0.039335 | -0.079109 | 1.079109 | controls_explain_none_or_little |
| 6 | 0.023265 | -0.001850 | 0.025115 | -0.079507 | 1.079507 | controls_explain_none_or_little |

## Decision-rule evidence

- Wind-measurement macro fold wins/losses/ties: 16/2/0.
- Wind-measurement region-fold wins/losses/ties: 76/14/0.
- Actual measurement gain positive at every horizon: True.
- Controls reproduce most of the gain: False.
- Systematically degraded regions: [].
- Reproducibility: True.
- Leakage audit: True.

## Scope decision

- FG_WIND remains the development candidate: True.
- Phase 4 SHAP approval: True (separate phase only; not run here).
- If approved, Phase 4 should explain the pooled direct `FG_WIND` XGBoost models for 1h, 3h and 6h under Scenario B and `LATENCY_T_MINUS_2`, using the validated Phase 3.3B-2 `xgb_p03_deeper_regularized` configuration at every horizon and outer fold. The configurations above belong only to the new control-group diagnostic.
