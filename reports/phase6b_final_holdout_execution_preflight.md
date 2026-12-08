# Phase 6B — Final Holdout Execution Preflight

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features

**Preflight date:** 2026-09-17 (Asia/Singapore)

**Frozen protocol:** `phase6a_fg0_pm25_final_evaluation_v1`

**Scope:** no-holdout-access readiness only

**Verdict:** `PHASE 6B FINAL HOLDOUT CONDITIONALLY READY`

## 1. Outcome and authority

The Phase 6A Strategy Freeze remains authoritative through:

- `reports/phase6a_pre_final_strategy_freeze.md`;
- `reports/tables/phase6a_strategy_freeze.json`;
- freeze identity `phase6a_pre_final_strategy_freeze_v1`; and
- byte-level SHA-256
  `311e1ce54068c8c9b3aaf9149ab9bf9d727d2568459aafaf16b3c89a27da7a0c`.

No dedicated Phase 6 final-evaluation runner existed before this task. The
minimum runner and frozen execution configuration have therefore been added.
The runner passes its metadata-only preflight and is technically ready. Final
scientific execution is not yet authorised: the recorded supervisor
confirmation of the PM2.5-only FG0 fallback and a separate explicit one-time
execution authorisation remain required.

Scientific final-evaluation count in this task: **0**.

## 2. Exact frozen protocol recovered

| Contract item | Frozen value |
|---|---|
| Model family | pooled direct XGBoost regression; one regressor per horizon |
| Model configuration | `xgb_p03_deeper_regularized` |
| Seed | `20260713` |
| Feature contract | `FG0_PM25`; exactly 96 ordered predictors |
| Ordered feature-list SHA-256 | `9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4` |
| Information boundary | Scenario B; latest observation is `y(t-1)` |
| Regions | North, South, East, West, Central |
| Horizons | 1 h, 3 h, 6 h |
| Split | `phase2_chronological_v2_horizon_purged` |
| Shared purge | 6 hours |
| Training issue times | `2014-04-01T01:00:00+08:00` through `2025-05-31T12:00:00+08:00` |
| Latest permitted training target | `2025-05-31T18:00:00+08:00` |
| Final-holdout issue times | `2025-05-31T19:00:00+08:00` through `2026-05-31T18:00:00+08:00` |
| Persistence | Scenario B `y(t-1)` on identical valid target rows |
| Primary metrics | MAE and RMSE |
| Macro definition | arithmetic mean of the five regional metric values |

The exact XGBoost values are 150 estimators, learning rate 0.08, maximum depth
5, minimum child weight 5, subsample 0.85, column subsample 0.8, L1 penalty
0.1, L2 penalty 2.0, squared-error objective, MAE evaluation metric,
`tree_method=hist`, `n_jobs=1`, native `NaN` routing and no early stopping.

Secondary descriptive metrics are mean residual bias, median absolute error,
and p90/p95 absolute error. The predeclared failure/event summaries are the
fixed target `>55 µg/m³` event measures, pre-holdout q50/q75/q90/q95 target
strata, pre-holdout absolute-change q50/q90 ramp strata, frozen ±0.5 µg/m³
direction tolerance, rapid-rise/fall summaries, largest-error examples, and
month-level drift. Threshold optimisation is prohibited.

No authoritative conflict was found. The feature reference, Phase 3 model
configuration, split manifest and Strategy Freeze agree on the identities and
boundaries above.

## 3. Final scientific fit procedure

The authorised execution path will:

1. validate the exact Strategy Freeze hash, protocol, feature list, split,
   p03 parameters, seed, regions and horizons before accessing modelling data;
2. create an exclusive one-time execution lock and write the pre-score
   contract;
3. load only the bounded pre-holdout prefix for fitting;
4. build the frozen Scenario B FG0 features;
5. fit exactly three regressors, one each for 1 h, 3 h and 6 h, using issue
   times no later than `2025-05-31T12:00:00+08:00` and targets strictly before
   holdout issue-time start;
6. compute all target/ramp thresholds from that pre-holdout training
   population; and only then
7. open the holdout-bearing input, construct the frozen evaluation population,
   score FG0 and matched persistence once, and atomically publish the complete
   result directory.

There is no search, feature selection, early stopping, weather path, TCN/GRU
path, routing branch, deployment refit or fallback branch. A later
deployment/demo refit is outside this runner and requires a new identity,
label and authorisation.

## 4. Holdout-access guard

The dry-run checks only governance/configuration files, the split and feature
metadata, package/environment state, output destinations, and whether the
recorded input path exists. It does not open or stat the PM2.5 container beyond
the permitted existence query. It does not hash the container.

Dry-run evidence:

- PM2.5 input opened: false;
- final-holdout rows loaded: 0;
- final-holdout targets inspected: 0;
- final-holdout rows scored: 0;
- holdout-bearing input hash created: false; and
- scientific final-evaluation count: 0.

The final holdout remains **sealed for scientific evaluation with a recorded
byte-level access incident**. This task makes no zero-byte-access claim.

## 5. One-time execution and publication guard

Actual execution requires the exact plan-bound acknowledgement, which records
that the supervisor FG0-fallback gate has been confirmed, plus the frozen
protocol identity and the Strategy Freeze hash. The runner refuses execution
if any release directory, staging directory or execution lock already exists.
It creates the lock with exclusive-create semantics before fitting.

Results are written to a hidden staging directory. The runner records exact
timestamps, environment/package versions, Git commit, runner/config/engine
hashes, feature and strategy hashes, fit counts, row counts and output hashes.
It writes a complete-score marker and immutable execution manifest, then uses
one same-filesystem directory rename for atomic publication. It never
overwrites a released score.

Recovery is publication-only. It requires a different exact acknowledgement,
the original execution lock, a complete-score marker, the execution manifest,
the release marker and successful hash verification of every staged artefact.
It cannot fit, predict or score.

## 6. Predeclared result artefacts

The one-time run will publish only under
`reports/final/phase6a_fg0_pm25_final_evaluation_v1/`:

- `final_macro_metrics_by_horizon.csv`;
- `final_regional_metrics_by_horizon.csv`;
- `final_matched_persistence_metrics.csv`;
- `final_month_metrics.csv`;
- `final_failure_event_summaries.json`;
- `protected_final_predictions.csv`;
- `scientific_models/fg0_h1.ubj`, `fg0_h3.ubj`, `fg0_h6.ubj`;
- `environment.json`;
- `pre_score_contract.json`;
- `integrity_reproducibility_summary.json`;
- `execution_manifest.json`;
- `SCORE_COMPLETE.json`; and
- `FINAL_SCORE_RELEASED.json`.

No result file or placeholder score was created during this preflight.

## 7. Frozen post-result rule

After score release, FG0 must not be retuned; the model family, modality,
routing and event definitions must not change; weather or neural alternatives
must not be introduced; and the scientific result must not be altered. Worse
than development performance must be reported as observed.

## 8. Supervisor-confirmation classification

### A — must precede final scientific evaluation

- Confirm PM2.5-only FG0 as the final fallback when final-period weather
  provenance remains unresolved.

This is the only retained supervisor-confirmation item classified as a human
governance gate for the one-time scientific evaluation. It does not reopen
model selection: the executable route remains the frozen FG0 protocol.

### B — live/demo/deployment only; non-blocking for scientific evaluation

- stale-live-input policy; and
- desired depth of the lightweight caution/risk cue.

These do not change the historical scientific model, target population or
metrics and must not be promoted into scientific execution requirements.

### C — optional; non-blocking

- edge/hardware continuation after final evaluation; and
- Vision.

Hardware and Vision are not scientific blockers.

## 9. No-access dry-run result

The metadata-only dry-run passed all protocol/config/schema checks. It found
the recorded input path and clean one-time output destinations. The environment
was Python 3.12.10 with NumPy 2.2.6, pandas 2.3.3, scikit-learn 1.7.2,
XGBoost 3.1.2 and joblib 1.5.2. At capture time the output volume had
81,478,111,232 free bytes and the machine had 7,401,316,352 available physical
memory bytes. These are readiness observations, not performance evidence.

Runner identities recorded by the dry-run:

- configuration SHA-256:
  `985947e17d19cf7bd9e30bf629e61f501bfa71edd33d647fc81511dfd21c6bc8`;
- runner SHA-256:
  `8dca5277c110cf5b9a0203ad81bfcbdd79557cafad987f020032b3de64e8a93e`;
- execution-engine SHA-256:
  `e2f9d97c4dc76f5e9ece70738bfed18cd77c7b8c3b62c72c237e8c2d5249f88c`.

The machine-readable record is
`reports/tables/phase6b_final_holdout_preflight.json`.

## 10. Exact PowerShell commands

### A. No-holdout-access dry-run

```powershell
$env:PYTHONPATH=(Resolve-Path 'src').Path
& .\.venv\Scripts\python.exe scripts\run_phase6b_final_evaluation.py --dry-run
```

### B. One-time final scientific evaluation — do not run before both gates

```powershell
$env:PYTHONPATH=(Resolve-Path 'src').Path
& .\.venv\Scripts\python.exe scripts\run_phase6b_final_evaluation.py --execute --acknowledge 'AUTHORISE_PHASE6A_FG0_PM25_FINAL_EVALUATION_V1_SUPERVISOR_FG0_FALLBACK_CONFIRMED_STRATEGY_311e1ce54068c8c9b3aaf9149ab9bf9d727d2568459aafaf16b3c89a27da7a0c'
```

### C. Recovery-only atomic publication — never use for refit or rescore

```powershell
$env:PYTHONPATH=(Resolve-Path 'src').Path
& .\.venv\Scripts\python.exe scripts\run_phase6b_final_evaluation.py --recover-publication --acknowledge-recovery 'RECOVER_PUBLICATION_ONLY_PHASE6A_FG0_PM25_FINAL_EVALUATION_V1_STRATEGY_311e1ce54068c8c9b3aaf9149ab9bf9d727d2568459aafaf16b3c89a27da7a0c'
```

Commands B and C were not executed.

## 11. Readiness decision

The runner is technically ready and the no-access guard is effective. The
scientific execution is safe to authorise only after item A receives explicit
supervisor confirmation and a separate one-time execution authorisation is
then issued. Until both gates are recorded, scientific evaluation remains
blocked by governance rather than implementation.

**PHASE 6B FINAL HOLDOUT CONDITIONALLY READY**
