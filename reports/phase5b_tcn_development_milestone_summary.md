# Phase 5B TCN Development Milestone Summary

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Milestone date:** 2026-09-16 (Asia/Singapore)  
**Status:** TCN development evaluation complete; GRU baseline not yet run

## Scientific objective

Phase 5B tests whether a learned temporal representation improves direct 1 h,
3 h and 6 h five-region PM2.5 forecasts over the matched engineered-feature
XGBoost `FG0_PM25` reference under the same issue-time boundary, target rows,
folds and development period. This milestone closes the TCN family only. It
does not select the final project model because the predeclared GRU baseline is
still pending.

## Frozen protocol and model

- Protocol: `phase5b_deep_temporal_v1_1_compute_amendment`.
- Plan ID: `7ce43090c956332242e87503c1325cd75cb221f0155c8b5d15a294409686cbe0`.
- Candidate: TCN `tcn_01`, 37,345 trainable parameters, width 32, six causal
  residual blocks, kernel size 3 and dilations 1, 2, 4, 8, 16 and 32.
- Input: 168 hourly steps ending at `t-1`, containing standardized PM2.5 and
  observation masks for all five regions, plus region and issue-time calendar
  fields. Scaling is fitted within each training stage only.
- Validation: `phase2_chronological_v2_horizon_purged`, Scenario B, six outer
  folds, horizons 1/3/6 h, outer seeds 20260713/20260714/20260715, and a shared
  six-hour embargo.
- Authorised schedule: 91 fits = 18 epoch-selection + 18 full-inner refits +
  54 outer refits + one fixed repeat; maximum 30 epochs per fit.
- Compute amendment: one architecture per family under a 48-hour programme
  ceiling. The amendment reserved 28.842224 h for TCN and 11.399307 h for GRU;
  it prohibited additional architecture sweeps.

## Completion and validated results

All 91 authorised fits are complete: 0 pending, running, interrupted or failed.
All 364 checkpoint files remain byte-identical. The released aggregation has
54 outer cells, 583,200 prediction rows, 972 metric rows and 54 summary rows.
Independent validation reproduced all metric and summary rows exactly. The
fixed repeat passed with maximum absolute difference 0.0. No fit was retrained
during recovery. All 137 final validation tests passed.

Equal-region macro results averaged over six outer folds and three seeds are:

| Horizon | TCN MAE | TCN RMSE | FG0 MAE | Persistence MAE | TCN minus FG0 MAE | TCN minus persistence MAE |
|---:|---:|---:|---:|---:|---:|---:|
| 1 h | 3.7436371591 | 4.9948924333 | 3.5021036884 | 3.9726388889 | +0.2415334707 | -0.2290017298 |
| 3 h | 4.3441950694 | 5.7598044263 | 3.9935488040 | 4.7933641975 | +0.3506462654 | -0.4491691282 |
| 6 h | 4.6894187123 | 6.1979366414 | 4.3174776605 | 5.3991512346 | +0.3719410519 | -0.7097325222 |

TCN improves over matched persistence by 5.7645%, 9.3706% and 13.1453% MAE at
1 h, 3 h and 6 h. It underperforms frozen `FG0_PM25` by 6.8968%, 8.7803% and
8.6148%, respectively, and beats FG0 in 0/18 fold-seed macro-MAE cells at each
horizon.

## Complexity-threshold interpretation

The predeclared promotion rule required at least a 1% gain over FG0 at every
horizon, at least four fold wins per horizon, at least two positive-gain seeds
per horizon, no disallowed systematic regional degradation, no more than 1%
relative RMSE degradation, and complete integrity/reproducibility checks. TCN
does not meet the predictive part of that threshold: its MAE and RMSE are worse
than FG0 at all horizons and it records no macro cell win. The integrity and
reproducibility checks pass, but they do not compensate for the negative
predictive comparison.

## Scientifically relevant engineering provenance

| Incident | Scientific data changed | Fits retrained | Checkpoints changed | Final resolution |
|---|---|---|---|---|
| Initial bounded-population contract construction bug | No | No | No | Replaced by a versioned bounded population contract using consistent keyed-target identity; the zero-fit failed run was preserved. |
| Windows RSS ctypes monitor leak | No | No during diagnosis or correction; continuation later completed only the originally pending allocation | No | Reused stable ctypes bindings, retained the 12 GiB ceiling, and continued through an attested successor without altering the plan. |
| Windows metric-publication failure | No | No | No | Recovered the checksum-valid partial byte-for-byte and added bounded no-overwrite Windows retries to the aggregation-only path. |
| Deterministic-inference/TF32 aggregation mismatch | No | No | No | Restored the frozen deterministic and TF32-disabled settings before inference; preserved the failed attempt and regenerated only affected inference cells. |

These incidents changed neither the scientific population nor the authorised
fit allocation or final model scores.

## Frozen interpretation and conclusion

TCN development evaluation is scientifically complete. No further TCN
architecture tuning, epochs, configurations or seeds are authorised. The
negative result must not be used to expand the search after outer evaluation.
TCN does not meet the predeclared complexity threshold for replacing
`FG0_PM25`. The frozen FG0 XGBoost reference remains the leading PM2.5-only
candidate pending the already-predeclared GRU baseline. After GRU, Phase 5B's
learned-temporal comparison must close; no additional deep model families are
planned.

## Holdout status and evidence

The final holdout remains **sealed for scientific evaluation with a recorded
byte-level access incident**. This milestone archive did not read, hash, score
or otherwise access it.

Primary evidence:

- `reports/phase5b_p1_6b5_windows_metrics_publication_recovery.md`
- `reports/tables/phase5b_p1_6b5_final_validation.json`
- `reports/tables/phase5b_tcn_vs_fg0_persistence.csv`
- `reports/tables/phase5b_tcn_development_milestone_manifest.json`
- `experiments/deep/phase5b_tcn/phase5b_deep_temporal_v1_1_compute_amendment/run_ceffc178f5554b5bf5b4/metrics/outer_metric_summary.csv`
