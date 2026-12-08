# Phase 4B Failure Analysis and Empirical Residual Uncertainty

## Scientific verdict

**RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT**

This is development-fold evidence. Empirical residual bands are error summaries, not formal guaranteed probabilistic intervals. No result is causal.

## Frozen prediction population

- Rows: 194,400 (3 horizons × 6 folds × 5 regions; all untouched outer-validation rows).
- Ordered population hash: `a1ab5d2f0e3ed63aac58501ab078c52de6a607d882884b9a57176f5763f79f18`.
- Models: common-period persistence, frozen FG0_PM25, frozen FG_WIND.
- Missing weather removed no target or prediction row.

## Overall errors

| horizon_hours | model | n | mae | rmse | mean_residual_bias | median_residual | underprediction_rate | overprediction_rate | p90_absolute_error | p95_absolute_error | p99_absolute_error | maximum_absolute_error |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | persistence | 64800 | 3.972639 | 5.523277 | 0.000756 | 0.000000 | 0.456744 | 0.444614 | 9.000000 | 11.000000 | 18.000000 | 72.000000 |
| 1 | FG0_PM25 | 64800 | 3.502104 | 4.759871 | 0.055017 | -0.484934 | 0.451019 | 0.548981 | 7.380977 | 9.541022 | 15.018285 | 72.696459 |
| 1 | FG_WIND | 64800 | 3.475564 | 4.736881 | 0.051482 | -0.469037 | 0.452654 | 0.547346 | 7.328490 | 9.484257 | 14.987458 | 74.516954 |
| 3 | persistence | 64800 | 4.793364 | 6.608625 | 0.001790 | 0.000000 | 0.467222 | 0.452160 | 11.000000 | 14.000000 | 21.000000 | 79.000000 |
| 3 | FG0_PM25 | 64800 | 3.993549 | 5.409546 | 0.080758 | -0.599946 | 0.447978 | 0.552022 | 8.366561 | 10.859940 | 17.133675 | 80.110811 |
| 3 | FG_WIND | 64800 | 3.957098 | 5.360271 | 0.083556 | -0.578055 | 0.448164 | 0.551836 | 8.288903 | 10.688753 | 16.996390 | 80.478847 |
| 6 | persistence | 64800 | 5.399151 | 7.409819 | 0.003410 | 0.000000 | 0.469306 | 0.458843 | 12.000000 | 15.000000 | 23.000000 | 84.000000 |
| 6 | FG0_PM25 | 64800 | 4.317478 | 5.843878 | 0.060358 | -0.707153 | 0.442176 | 0.557824 | 9.040423 | 11.614482 | 18.471982 | 82.267758 |
| 6 | FG_WIND | 64800 | 4.294213 | 5.818312 | 0.080073 | -0.682023 | 0.443148 | 0.556852 | 8.980270 | 11.537587 | 18.253257 | 82.273784 |

## Paired block bootstrap

| horizon_hours | block_length_hours | repetitions | random_seed | issue_time_count | observed_paired_mae_delta | bootstrap_mean_delta | lower_2_5_percentile | upper_97_5_percentile | proportion_below_zero | bootstrap_array_sha256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 24 | 1000 | 20260729 | 12960 | -0.026540 | -0.026226 | -0.033933 | -0.017643 | 1.000000 | 93f5d5870956c5db51b768200e5294b1549dff867e331f1efa93b0b21f8f8fca |
| 3 | 24 | 1000 | 20260729 | 12960 | -0.036451 | -0.036938 | -0.046114 | -0.028077 | 1.000000 | ddb52e65601277761e7838f2a426171d560bc2054422a200e7ae76e2478fd6b3 |
| 6 | 24 | 1000 | 20260729 | 12960 | -0.023265 | -0.023329 | -0.034181 | -0.011864 | 1.000000 | 6a8b019b1606a1be36931ca62792505e523c484c05a3e16d146b20a9971baa37 |
| 1 | 168 | 1000 | 20260729 | 12960 | -0.026540 | -0.026132 | -0.036250 | -0.016468 | 1.000000 | c51c869039e938b5f89fe8179d32689cb4bc9333da8153b2a0567720b0d94806 |
| 3 | 168 | 1000 | 20260729 | 12960 | -0.036451 | -0.037333 | -0.047463 | -0.027186 | 1.000000 | f597a5cfb4e0556f64254d46babd6274eacc286d7d0a676caaf267edd2a880d0 |
| 6 | 168 | 1000 | 20260729 | 12960 | -0.023265 | -0.023245 | -0.036252 | -0.011135 | 0.999000 | f2a14dd282aa06d7acf00d409c0316caa96d898a7413f3078496708bdf49e63c |

## Best supported slices (negative delta favours FG_WIND)

| slice_type | slice_value | horizon_hours | n | fg_wind_minus_fg0_mae |
|---|---|---|---|---|
| target_concentration | EXTREME | 3 | 2827 | -0.204531 |
| ramp_magnitude | RAPID_CHANGE | 3 | 4480 | -0.147189 |
| hour_of_day | 0 | 3 | 2700 | -0.099692 |
| hour_of_day | 23 | 3 | 2700 | -0.095282 |
| ramp_magnitude | RAPID_CHANGE | 1 | 4012 | -0.088524 |
| hour_of_day | 1 | 3 | 2700 | -0.086078 |
| ramp_magnitude | RAPID_CHANGE | 6 | 4631 | -0.084591 |
| month | 10 | 3 | 7440 | -0.080020 |
| target_concentration | HIGH | 1 | 2571 | -0.078828 |
| hour_of_day | 22 | 6 | 2700 | -0.077040 |

## Worst supported slices

| slice_type | slice_value | horizon_hours | n | fg_wind_minus_fg0_mae |
|---|---|---|---|---|
| high_error_tail | TOP_5_PERCENT | 1 | 3240 | 0.080684 |
| high_error_tail | TOP_5_PERCENT | 6 | 3240 | 0.026409 |
| hour_of_day | 18 | 1 | 2700 | 0.024415 |
| hour_of_day | 18 | 3 | 2700 | 0.018743 |
| hour_of_day | 16 | 1 | 2700 | 0.015394 |
| month | 12 | 6 | 3905 | 0.014391 |
| month | 1 | 6 | 3720 | 0.014005 |
| hour_of_day | 12 | 1 | 2700 | 0.013653 |
| month | 1 | 3 | 3720 | 0.011943 |
| month | 2 | 3 | 3480 | 0.007674 |

## High-pollution and ramp diagnostics

Thresholds are fold/horizon-specific and derived only from outer training targets. These diagnostics do not create an operational warning system.

| horizon_hours | fold | event_type | training_threshold | model | n | event_count | predicted_event_count | true_positives | false_positives | false_negatives | precision | recall | f1 | false_alarm_rate | mean_underprediction_on_missed_events | maximum_underprediction_on_missed_events |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | validation_fold_01 | EXTREME | 27.000000 | FG_WIND | 10800 | 451 | 97 | 81 | 16 | 370 | 0.835052 | 0.179601 | 0.295620 | 0.001546 | 10.736747 | 36.400347 |
| 1 | validation_fold_02 | EXTREME | 27.000000 | FG_WIND | 10800 | 1384 | 902 | 720 | 182 | 664 | 0.798226 | 0.520231 | 0.629921 | 0.019329 | 10.311486 | 74.516954 |
| 1 | validation_fold_03 | EXTREME | 28.000000 | FG_WIND | 10800 | 109 | 0 | 0 | 0 | 109 |  | 0.000000 |  | 0.000000 | 14.147873 | 32.265666 |
| 1 | validation_fold_04 | EXTREME | 28.000000 | FG_WIND | 10800 | 188 | 6 | 2 | 4 | 186 | 0.333333 | 0.010638 | 0.020619 | 0.000377 | 12.145571 | 31.443484 |
| 1 | validation_fold_05 | EXTREME | 27.000000 | FG_WIND | 10800 | 469 | 104 | 89 | 15 | 380 | 0.855769 | 0.189765 | 0.310646 | 0.001452 | 8.927028 | 26.650808 |
| 1 | validation_fold_06 | EXTREME | 27.000000 | FG_WIND | 10800 | 711 | 207 | 162 | 45 | 549 | 0.782609 | 0.227848 | 0.352941 | 0.004460 | 9.760755 | 49.281570 |
| 3 | validation_fold_01 | EXTREME | 27.000000 | FG_WIND | 10800 | 451 | 70 | 54 | 16 | 397 | 0.771429 | 0.119734 | 0.207294 | 0.001546 | 12.320707 | 37.241941 |
| 3 | validation_fold_02 | EXTREME | 27.000000 | FG_WIND | 10800 | 1384 | 802 | 586 | 216 | 798 | 0.730673 | 0.423410 | 0.536139 | 0.022940 | 11.776301 | 80.478847 |
| 3 | validation_fold_03 | EXTREME | 28.000000 | FG_WIND | 10800 | 109 | 0 | 0 | 0 | 109 |  | 0.000000 |  | 0.000000 | 16.216626 | 33.881196 |
| 3 | validation_fold_04 | EXTREME | 28.000000 | FG_WIND | 10800 | 188 | 0 | 0 | 0 | 188 |  | 0.000000 |  | 0.000000 | 14.627377 | 28.644490 |
| 3 | validation_fold_05 | EXTREME | 27.000000 | FG_WIND | 10800 | 469 | 42 | 36 | 6 | 433 | 0.857143 | 0.076759 | 0.140900 | 0.000581 | 11.213282 | 29.563328 |
| 3 | validation_fold_06 | EXTREME | 27.000000 | FG_WIND | 10800 | 711 | 92 | 55 | 37 | 656 | 0.597826 | 0.077356 | 0.136986 | 0.003667 | 11.863856 | 67.207209 |
| 6 | validation_fold_01 | EXTREME | 27.000000 | FG_WIND | 10800 | 451 | 60 | 32 | 28 | 419 | 0.533333 | 0.070953 | 0.125245 | 0.002706 | 13.382473 | 35.799507 |
| 6 | validation_fold_02 | EXTREME | 27.000000 | FG_WIND | 10800 | 1384 | 893 | 541 | 352 | 843 | 0.605823 | 0.390896 | 0.475187 | 0.037383 | 13.246095 | 82.273784 |
| 6 | validation_fold_03 | EXTREME | 28.000000 | FG_WIND | 10800 | 109 | 0 | 0 | 0 | 109 |  | 0.000000 |  | 0.000000 | 17.298392 | 35.946994 |
| 6 | validation_fold_04 | EXTREME | 28.000000 | FG_WIND | 10800 | 188 | 0 | 0 | 0 | 188 |  | 0.000000 |  | 0.000000 | 16.373862 | 29.209646 |
| 6 | validation_fold_05 | EXTREME | 27.000000 | FG_WIND | 10800 | 469 | 13 | 6 | 7 | 463 | 0.461538 | 0.012793 | 0.024896 | 0.000678 | 12.972793 | 31.707162 |
| 6 | validation_fold_06 | EXTREME | 27.000000 | FG_WIND | 10800 | 711 | 14 | 5 | 9 | 706 | 0.357143 | 0.007032 | 0.013793 | 0.000892 | 13.816011 | 71.543825 |

## Residual distribution and serial dependence

| horizon_hours | region | n | mean | standard_deviation | median | iqr | skewness | excess_kurtosis | p90_absolute_error | p95_absolute_error | p99_absolute_error |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | central | 12960 | 0.454490 | 5.174850 | 0.012349 | 6.141371 | 0.640359 | 2.385055 | 8.211181 | 10.546272 | 16.031105 |
| 1 | east | 12960 | 0.265653 | 5.315196 | -0.395382 | 5.884803 | 0.931891 | 3.269925 | 8.219440 | 10.772741 | 17.397606 |
| 1 | north | 12960 | -0.226595 | 4.249570 | -0.661565 | 4.403425 | 1.511544 | 14.198365 | 6.512100 | 8.515707 | 12.958391 |
| 1 | south | 12960 | -0.352025 | 4.525268 | -0.846275 | 5.207459 | 0.755626 | 3.153133 | 7.085498 | 8.931566 | 14.024100 |
| 1 | west | 12960 | 0.115887 | 4.261113 | -0.371521 | 4.775778 | 1.022515 | 7.190875 | 6.511433 | 8.400226 | 13.235262 |
| 3 | central | 12960 | 0.534937 | 6.103515 | -0.102056 | 7.400011 | 0.654108 | 1.722689 | 9.772330 | 12.417008 | 18.484828 |
| 3 | east | 12960 | 0.251056 | 5.982529 | -0.515446 | 6.625379 | 1.035168 | 3.750587 | 9.058922 | 11.884127 | 19.573835 |
| 3 | north | 12960 | -0.234374 | 4.648923 | -0.768311 | 4.958819 | 1.523489 | 12.732180 | 7.081131 | 9.234839 | 14.303968 |
| 3 | south | 12960 | -0.351536 | 4.939799 | -0.973672 | 5.777573 | 0.775683 | 3.108725 | 7.652727 | 9.756382 | 14.963016 |
| 3 | west | 12960 | 0.217696 | 4.902019 | -0.440620 | 5.516954 | 1.198849 | 7.398805 | 7.523969 | 9.810046 | 15.256844 |
| 6 | central | 12960 | 0.530611 | 6.731660 | -0.317774 | 8.179344 | 0.842432 | 2.324991 | 10.644232 | 13.453587 | 19.785708 |
| 6 | east | 12960 | 0.141898 | 6.529937 | -0.671795 | 7.309097 | 0.949181 | 3.687566 | 9.938097 | 12.929127 | 21.646006 |
| 6 | north | 12960 | -0.273778 | 4.891731 | -0.851145 | 5.338891 | 1.546846 | 11.885509 | 7.509952 | 9.393589 | 14.758695 |
| 6 | south | 12960 | -0.334525 | 5.280624 | -1.083467 | 6.150457 | 0.887747 | 2.991697 | 8.082322 | 10.282514 | 16.678362 |
| 6 | west | 12960 | 0.336160 | 5.375211 | -0.441178 | 5.998154 | 1.345845 | 7.984363 | 8.390689 | 10.823441 | 16.385954 |

Residual and absolute-residual autocorrelation remain explicitly reported because serial dependence weakens exchangeability assumptions.

## Calibration design

For every fold/horizon, the final 90 days of outer training form the calibration tail. A fixed p03 FG_WIND model is trained only before that tail, with six intervening issue hours and all fit targets strictly before calibration. Calibration residuals are out of sample. No outer-validation row calibrates a band.

The primary band is horizon/fold-specific and symmetric using `k = ceil((n + 1) × c)` absolute-residual order statistics at 80%, 90% and 95%. Region-conditioned symmetric and horizon-asymmetric signed-residual variants are secondary diagnostics only.

## Primary interval results

| run_id | band_method | nominal_coverage | horizon_hours | group_type | n | empirical_coverage | coverage_error | mean_interval_width | median_interval_width | p90_interval_width | lower_tail_miss_rate | upper_tail_miss_rate | mean_interval_score | clipped_display_coverage | clipping_rate | clipped_display_rows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| run_1 | HORIZON_SYMMETRIC | 0.800000 | 1 | overall | 64800 | 0.785787 | -0.014213 | 10.448614 | 10.199353 | 12.681587 | 0.094151 | 0.120062 | 17.072235 | 0.785787 | 0.026435 | 1713 |
| run_1 | HORIZON_SYMMETRIC | 0.800000 | 3 | overall | 64800 | 0.778688 | -0.021312 | 11.729980 | 11.505951 | 14.422863 | 0.095741 | 0.125571 | 19.334313 | 0.778688 | 0.038194 | 2475 |
| run_1 | HORIZON_SYMMETRIC | 0.800000 | 6 | overall | 64800 | 0.773225 | -0.026775 | 12.577048 | 12.269563 | 15.771126 | 0.098519 | 0.128256 | 21.007753 | 0.773225 | 0.050509 | 3273 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 1 | overall | 64800 | 0.888596 | -0.011404 | 14.365752 | 14.012075 | 17.819576 | 0.040231 | 0.071173 | 21.700916 | 0.888596 | 0.131605 | 8528 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 3 | overall | 64800 | 0.881327 | -0.018673 | 16.005405 | 15.621405 | 20.374529 | 0.040818 | 0.077855 | 24.594472 | 0.881327 | 0.162824 | 10551 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 6 | overall | 64800 | 0.876775 | -0.023225 | 17.153221 | 16.773989 | 22.523670 | 0.042176 | 0.081049 | 26.790438 | 0.876775 | 0.188148 | 12192 |
| run_1 | HORIZON_SYMMETRIC | 0.950000 | 1 | overall | 64800 | 0.941698 | -0.008302 | 18.519364 | 18.026503 | 23.309145 | 0.016929 | 0.041373 | 26.685860 | 0.941698 | 0.304460 | 19729 |
| run_1 | HORIZON_SYMMETRIC | 0.950000 | 3 | overall | 64800 | 0.936528 | -0.013472 | 20.556418 | 19.807995 | 26.794365 | 0.017037 | 0.046435 | 30.270349 | 0.936528 | 0.362901 | 23516 |
| run_1 | HORIZON_SYMMETRIC | 0.950000 | 6 | overall | 64800 | 0.934414 | -0.015586 | 22.046117 | 21.250702 | 29.616528 | 0.015802 | 0.049784 | 33.000957 | 0.934414 | 0.397901 | 25784 |

## Regional and conditional qualifications

North has zero usable wind observations; its results reflect missing paths and pooled-model structure, not observed North wind effects. Central remains dependent on the approximate primary mapping; no sensitivity uncertainty model was rebuilt because frozen mapping-sensitivity calibration predictions do not exist.

Scientific coverage uses the original un-clipped interval. `display_lower = max(0, lower)` is separately evaluated and never replaces it. Conditional tables report support but do not imply conditional coverage guarantees.

### Lowest-coverage months at the 90% level

| run_id | band_method | nominal_coverage | horizon_hours | month | group_type | n | empirical_coverage | coverage_error | mean_interval_width | median_interval_width | p90_interval_width | lower_tail_miss_rate | upper_tail_miss_rate | mean_interval_score | clipped_display_coverage | clipping_rate | clipped_display_rows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 6 | 10 | month | 7440 | 0.791801 | -0.108199 | 17.221385 | 17.221385 | 17.477551 | 0.087097 | 0.121102 | 39.568959 | 0.791801 | 0.021237 | 158 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 3 | 10 | month | 7440 | 0.804032 | -0.095968 | 15.872715 | 15.872715 | 16.009571 | 0.078091 | 0.117876 | 34.683373 | 0.804032 | 0.019086 | 142 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 1 | 10 | month | 7440 | 0.816398 | -0.083602 | 14.095717 | 14.095717 | 14.166704 | 0.076210 | 0.107392 | 29.508078 | 0.816398 | 0.014113 | 105 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 6 | 4 | month | 3600 | 0.821944 | -0.078056 | 14.009337 | 14.009337 | 14.009337 | 0.075556 | 0.102500 | 26.029303 | 0.821944 | 0.011667 | 42 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 3 | 4 | month | 3600 | 0.829167 | -0.070833 | 13.407572 | 13.407572 | 13.407572 | 0.071667 | 0.099167 | 24.187821 | 0.829167 | 0.018333 | 66 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 6 | 9 | month | 7200 | 0.834028 | -0.065972 | 16.955073 | 16.965219 | 17.477551 | 0.058333 | 0.107639 | 30.272964 | 0.834028 | 0.039861 | 287 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 1 | 4 | month | 3600 | 0.840556 | -0.059444 | 12.282125 | 12.282125 | 12.282125 | 0.065556 | 0.093889 | 21.921902 | 0.840556 | 0.018889 | 68 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 3 | 9 | month | 7200 | 0.843194 | -0.056806 | 15.746374 | 15.735859 | 16.009571 | 0.054306 | 0.102500 | 27.201884 | 0.843194 | 0.037917 | 273 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 6 | 5 | month | 3720 | 0.855645 | -0.044355 | 14.009337 | 14.009337 | 14.009337 | 0.054570 | 0.089785 | 22.561072 | 0.855645 | 0.054570 | 203 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 1 | 9 | month | 7200 | 0.859722 | -0.040278 | 14.066702 | 14.024731 | 14.166704 | 0.045694 | 0.094583 | 23.642918 | 0.859722 | 0.038333 | 276 |

### Lowest-coverage hours at the 90% level

| run_id | band_method | nominal_coverage | horizon_hours | hour | group_type | n | empirical_coverage | coverage_error | mean_interval_width | median_interval_width | p90_interval_width | lower_tail_miss_rate | upper_tail_miss_rate | mean_interval_score | clipped_display_coverage | clipping_rate | clipped_display_rows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 6 | 21 | hour | 2700 | 0.849259 | -0.050741 | 17.153221 | 16.773989 | 22.523670 | 0.067778 | 0.082963 | 28.712979 | 0.849259 | 0.172963 | 467 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 6 | 4 | hour | 2700 | 0.854444 | -0.045556 | 17.153221 | 16.773989 | 22.523670 | 0.035556 | 0.110000 | 28.973648 | 0.854444 | 0.161111 | 435 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 3 | 18 | hour | 2700 | 0.855556 | -0.044444 | 16.005405 | 15.621405 | 20.374529 | 0.026667 | 0.117778 | 27.776855 | 0.855556 | 0.172963 | 467 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 1 | 19 | hour | 2700 | 0.856296 | -0.043704 | 14.365752 | 14.012075 | 17.819576 | 0.029259 | 0.114444 | 24.825844 | 0.856296 | 0.147037 | 397 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 6 | 22 | hour | 2700 | 0.857037 | -0.042963 | 17.153221 | 16.773989 | 22.523670 | 0.050370 | 0.092593 | 29.221686 | 0.857037 | 0.177037 | 478 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 6 | 20 | hour | 2700 | 0.860000 | -0.040000 | 17.153221 | 16.773989 | 22.523670 | 0.057407 | 0.082593 | 27.185010 | 0.860000 | 0.163333 | 441 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 3 | 19 | hour | 2700 | 0.860741 | -0.039259 | 16.005405 | 15.621405 | 20.374529 | 0.028889 | 0.110370 | 27.290828 | 0.860741 | 0.161481 | 436 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 3 | 7 | hour | 2700 | 0.861481 | -0.038519 | 16.005405 | 15.621405 | 20.374529 | 0.036296 | 0.102222 | 25.994334 | 0.861481 | 0.151111 | 408 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 3 | 23 | hour | 2700 | 0.863704 | -0.036296 | 16.005405 | 15.621405 | 20.374529 | 0.063333 | 0.072963 | 24.765687 | 0.863704 | 0.145556 | 393 |
| run_1 | HORIZON_SYMMETRIC | 0.900000 | 6 | 23 | hour | 2700 | 0.863704 | -0.036296 | 17.153221 | 16.773989 | 22.523670 | 0.047778 | 0.088519 | 29.003773 | 0.863704 | 0.193704 | 523 |

## Reproducibility

| comparison | prediction_population_hash_equal | failure_slice_hash_equal | training_threshold_hash_equal | calibration_tail_definitions_equal | maximum_calibration_prediction_difference | maximum_residual_quantile_difference | interval_bounds_identical_within_tolerance | bootstrap_results_deterministic | floating_point_tolerance | reproducibility_pass | scientific_verdict_identical | scientific_verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| run_1_vs_run_2 | True | True | True | True | 0.000000 | 0.000000 | True | True | 0.000000 | True | True | RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT |

## Scope

FG_WIND remains frozen. The final holdout is sealed. No 2025-2026 weather, rainfall predictor, retuning, SHAP rerun, dashboard, or later phase was started.
