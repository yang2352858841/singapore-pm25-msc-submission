# Phase 4B-C Errata and Clarifications

Original Phase 4B files are preserved unchanged. This table is the authoritative interpretation layer.

| Original file/statement | Correction or qualification | Phase 4B-C authority |
|---|---|---|
| `reports/phase4b_failure_and_uncertainty.md`, paired block bootstrap | Candidate blocks were built inside folds, but pooled before sampling. Corrected Phase 4B-C resamples each fold independently to its original issue-time count, then concatenates folds. | Corrected bootstrap table and boundary audit |
| `reports/phase4b_failure_and_uncertainty.md`, `ELEVATED`/`EXTREME` event wording | These are fold-relative outer-training thresholds, not the proposal-aligned fixed band. Rename to `TRAINING_RELATIVE_P90_EVENT` and `TRAINING_RELATIVE_P95_EVENT`. | Event-definition inventory |
| `reports/phase4b_failure_and_uncertainty.md`, `high_error_tail/TOP_5_PERCENT` comparison | Relabel as `POST_HOC_FG_WIND_CONDITIONED_ERROR_TAIL`. This subset is conditioned on FG_WIND error magnitude and is retained only to characterize FG_WIND worst cases. It is not used to infer comparative model superiority. | Post-hoc tail audit |
| Phase 4B calibration count descriptions | 194,400 unique fold-horizon calibration row instances per execution; the same population was processed independently twice; 388,800 refers to computational row executions and does not represent 388,800 independent observations. | This correction changes wording only, not calibration values. |
| Phase 4B empirical-band interpretation | Calibration scores were generated using pre-calibration-tail models, while outer-validation point forecasts were produced by the frozen models trained on complete outer-training windows. The fitted calibration model and final point-prediction model are not identical. The resulting intervals are transfer-calibrated empirical residual bands; they do not inherit formal split-conformal finite-sample coverage guarantees. Serial dependence, non-exchangeability and distribution shift remain. | Preserve the term `empirical residual bands`; do not claim guaranteed intervals. |
