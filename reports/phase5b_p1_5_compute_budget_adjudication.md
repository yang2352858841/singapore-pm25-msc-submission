# Phase 5B-P1.5 — Compute-budget adjudication and training-schedule freeze

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**

**Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**

**新加坡区域 PM2.5 短时浓度预测与趋势解释**

Date: 2026-09-06 (Asia/Singapore). Amendment:
`phase5b_deep_temporal_v1_1_compute_amendment`.
Scope: resource / protocol amendment only; scientific training is not executed
or authorised by this document.

## 1. Adjudication

Freeze **one existing configuration per family, 30 maximum epochs, six outer
folds, all three horizons and all three outer seeds**. Retain both internal
stages and the fixed reproducibility repeat: **91 TCN fits + 91 GRU fits**.
TCN executes first and receives 28.842224 projected hours; GRU receives
11.399307. Total **40.241531 hours**, including explicit overhead allowances,
leaves **7.758469 hours (16.16%)** below the unchanged 48-hour ceiling.

Readiness is conditional on scientific-runner integration and sustained
end-to-end resource accounting. P1's two short smoke fits cannot establish a
measured upper bound. The schedule is frozen now, before scientific deep-model
outer evaluation, using resource evidence only. No outer MAE, RMSE, fold wins,
smoke losses or final-holdout information justified this amendment. Mandatory
governance/protocol reads contain historical reference metrics; none was used
as a budget input. No scientific prediction/metric payload was queried here.

## 2. Historical evidence and amendment precedence

The original report `reports/phase5b_deep_temporal_protocol.md`, config
`configs/phase5b_deep_temporal.json`, hyperparameter-budget CSV and comparison
contract CSV remain unchanged historical evidence [1]. The P1 report and its
three machine-readable tables remain unchanged implementation/resource
evidence [2]. SHA-256 anchors for these eight metadata documents/tables are
stored in the new config; these hashes read no observational container.

The successor is `configs/phase5b_deep_temporal_amended.json`, accompanied by
`reports/tables/phase5b_p1_5_amended_training_budget.csv`. It carries the full
original specification with explicit changed fields and an amendment record.
This report and successor override P0 Sections 9–10 and 15 only for candidate
allocation, epoch/fit budget, singleton inner comparison, score-release timing
and next-task scope. All other scientific requirements remain applicable.
In the original 72-row comparison contract, retain every population, timing,
reference and hash field; the historical neural `training_action` text saying
three configurations is superseded by this amendment. Its version label is
historical provenance, not a requirement to run the superseded schedule.

P1 established operational implementation validity, not a scientific result.
The 78.36-hour smallest-TCN estimate is a resource incompatibility with the
original schedule, not an implementation failure [2].

## 3. Resource facts, assumptions and calculation

Verified P1 measurements on the recorded RTX 4060 Laptop GPU, float32, batch
256, deterministic settings, 10,240 training rows and horizon 1 [2]:

| Quantity | tcn_01 | gru_01 |
|---|---:|---:|
| Steady epoch training seconds (second epoch) | 0.878068300 | 0.350020400 |
| Measured seconds per batch (40 batches) | 0.0219517075 | 0.0087505100 |
| Implied regional examples/second | 11,661.96 | 29,255.44 |
| Projected largest-fold epoch seconds | 28.844543654 | 11.498170139 |
| Trainable parameters | 37,345 | 17,089 |
| Whole-process peak RSS, bytes | 1,761,882,112 | 1,809,555,456 |
| CUDA peak allocated, bytes | 251,378,688 | 383,595,520 |
| CUDA peak reserved, bytes | 301,989,888 | 583,008,256 |
| Checkpoint bytes | 168,873 | 76,607 |
| Total two-epoch fit-loop seconds | 2.351907200 | 0.833504600 |

Largest frozen outer training population is 336,255 regional examples per
horizon, or `ceil(336255 / 256) = 1314` batches [1]. For every fit, including
smaller prefix/inner folds and the fold-01 repeat, charge the largest-fold
steady throughput. No smaller-fold, early-stopping, checkpoint-reuse or seed
discount is needed to meet the budget:

`training_hours = fits * epoch_cap * 1314 * measured_seconds_per_batch / 3600`

The original schedule has 163 fits per family and cap 60. P1's proxies are
**78.361010 TCN hours + 31.236696 GRU hours = 109.597706 training hours**.
These charge even the wider candidates at the smallest candidate's throughput.
The actual full-width original runtime is **unknown**; 109.60 hours is a
smallest-configuration proxy, not a measured complete schedule or guaranteed
lower/upper bound. It excludes validation, input construction, I/O and thermals.

The amended training-only sum is **30.593225 hours**. Add **25% = 7.648306
hours** for validation, repeated inference and sustained-runtime variation,
plus **2.000000 hours** for input/scaler construction, startup, checkpoint
save/load and final evaluation/reporting. Allocate the fixed allowance 1.5h to
TCN, which runs first and establishes shared input preparation, and 0.5h to
GRU. These are conservative planning allowances, **not measured overheads**.
The full two-epoch fit times exceed summed training times by about 0.162s and
0.109s respectively, but that does not measure full-fold I/O or loading costs.
Checkpoint sizes and successful reloads do not establish loading throughput.

Use sequential occupied-device wall time as the accounting unit: it includes
CPU preparation while reserving this device and therefore is more inclusive
than active-kernel GPU time. Count validation, checkpointing, evaluation,
failures and resumptions. The original 48-hour global, 2-hour per-fit, 12-GiB
RSS and 5-GiB new-artifact limits remain. P1 is sunk diagnostic evidence; the
amended ledger begins with P1.6 and persists through GRU without resetting.
No P1 smoke checkpoint substitutes for a scientific fit.

## 4. Why this allocation

P0 already used one search seed and additional seeds only after selection.
Repeating that staging alone saves no fits. Only `tcn_01` and `gru_01` have
measured throughput and memory; using parameter count as a speed multiplier
for unmeasured wider networks would add unsupported assumptions [2]. Retain
these two frozen architectures unchanged, including learning rates/dropouts.

| Accuracy-blind option | Fits | Training proxy hours | With 25% + 2h | Decision |
|---|---:|---:|---:|---|
| Original three configs/family, 60 epochs | 326 | 109.597706 | 138.997132 | Infeasible even under smallest-config proxy |
| One config/family, 60 epochs | 182 | 61.186449 | 78.483062 | Exceeds ceiling |
| One config/family, 40 epochs | 182 | 40.790966 | 52.988708 | Exceeds ceiling with allowances |
| One config/family, 30 epochs | 182 | 30.593225 | 40.241531 | Frozen amendment |

Require at least six hours of planned unallocated headroom. Under the above
allowances the common cap must satisfy
`2 + 1.25 * (30.593224626 / 30) * cap <= 42`, giving a maximum integer
cap of 31. Freeze 30, half the original ceiling and below that maximum; this
is a resource choice, not a claim of convergence. A common cap avoids adding
a family-specific stopping-rule experiment. TCN still receives **71.67%** of
the planned all-in time and executes in full before GRU.

Removing seeds would weaken the existing two-of-three-seeds stability gate;
removing folds/horizons would break the full matched comparison. Removing the
full-inner refit would abandon the originally matched nested-stage population.
The retained 91 fits per family are the minimum with two required inner fits
per fold/horizon, three outer seeds, and the fixed repeat. An even smaller
number would require another scientific compromise. GRU therefore retains the
same timing, populations and seed-stability evidence without an equal-sized
architecture sweep. Unused time cannot buy extra configurations or epochs.

## 5. Frozen stages and selection/evaluation separation

| Stage per family | Configs | Seeds | Horizons | Folds | Fits | TCN training h | GRU training h | Role |
|---|---:|---|---|---:|---:|---:|---:|---|
| Epoch selection | 1 | 20260713 | 1/3/6 | 6 | 18 | 4.326682 | 1.724726 | Selection on internal 30-day tail |
| Complete-inner refit | 1 | 20260713 | 1/3/6 | 6 | 18 | 4.326682 | 1.724726 | Singleton inner comparison |
| Complete-outer refit | 1 | 20260713/14/15 | 1/3/6 | 6 | 54 | 12.980045 | 5.174177 | Outer evaluation only |
| Independent repeat | 1 | 20260713 | 1 | 01 | 1 | 0.240371 | 0.095818 | Reproducibility, no added sample |
| Training subtotal | | | | | 91 | 21.873779 | 8.719446 | |
| 25% variable allowance | | | | | 0 | 5.468445 | 2.179861 | Resource allowance |
| Fixed allowance | | | | | 0 | 1.500000 | 0.500000 | Resource allowance |
| All-in family projection | | | | | 91 | 28.842224 | 11.399307 | |

The CSV contains separate original-proxy and amended stage rows plus totals,
safety margin and hard ceiling. Do not add summary rows to stage rows.

For each family execute folds 01–06 and horizons 1, 3, 6 in fixed order:

1. All 18 epoch fits: original chronological prefix, six-hour embargo, original
   internal 30-day tail, seed 20260713, max 30 epochs, patience 8, minimum
   improvement 0.001 µg/m³, earliest best epoch `e*` (minimum 1).
2. All 18 complete-inner refits: fresh model/optimizer/scaler, same primary
   seed, exactly that cell's `e*`. Score the original 90-day inner tail once.
   There is one fixed candidate, so no architecture-ranking contest remains.
   The inner score is retained for protocol transparency; it cannot change
   `e*`, candidate, learning rate, seed, schedule or whether to continue.
3. Freeze all 18 cell-specific `e*` and config records before outer fitting.
   Run 54 fresh complete-outer refits using the same selected `e*` for all
   three seeds. Fold state, hidden state, scalers and optimizers never carry.
4. Repeat fold 01/h1/seed 20260713 from scratch once; verify the original
   same-host prediction tolerance of 1e-6. It is not a fourth seed or a new
   observation. Prediction-difference checking is integrity, not MAE selection.
5. Lock the complete family checkpoint/lineage manifest before releasing any
   outer score. Score each of the 54 primary outer checkpoints once on its
   exact frozen outer population. Report all seeds, average metrics rather
   than predictions, and never select a lucky seed or an undeclared ensemble.

GRU follows the identical fixed stages after TCN, subject only to execution
authorisation, integrity and remaining resource capacity. A TCN win/loss cannot
change GRU allocation. Earlier validation observations may enter later-fold
training only through the already frozen expanding chronology; earlier scores
cannot influence later decisions. Incomplete families remain inconclusive.

## 6. Scientific boundaries retained

Scenario B; joint five-region sequences `[t-168h,t-1h]`; horizons 1/3/6;
corrected six-fold chronology; six-hour embargo at all transitions; exact
target rows; stage-training-only scaling; missing masks; direct pooled scalar
heads; internal epoch-tail / full-inner selection separation; and final-holdout
protection are unchanged. Full outer validation is evaluation-only: it cannot
add configurations, change sequence length, layers/channels, learning rate,
seed, epoch cap, continuation or the selected candidate. Resource adjudication
must not inspect outer performance. Config and stage hashes bind the decisions.

MAE remains primary. Frozen FG0 and Scenario-B persistence are reused without
refit, on identical keys/targets; FG_WIND stays supplementary weather evidence.
Preserve the exact promotion object: at least 1% MAE gain at each horizon,
four-of-six fold wins, two-of-three positive seeds, regional stability, no more
than 1% RMSE degradation and all integrity checks. This is an evaluation of
eligibility under a fixed rule, not permission for outer-driven tuning or seed
selection. TCN remains priority; GRU remains the secondary deep baseline.

Scientific compromises: restricted fixed capacities and potentially truncated
optimisation at 30 epochs; no architecture-ranking evidence from singleton
inner comparisons. Report cap-hit counts and learning behaviour from training
and internal tails, but do not extend training in response. A completed weak
result concerns these resource-constrained pipelines, not all TCN/GRU models.
Prior development-selection optimism and representation-versus-architecture
confounding remain as documented in P0. No leakage control was loosened.

## 7. Exact next bounded task and stop conditions

Proposed next task, requiring separate execution authorisation:
**PHASE 5B-P1.6 — Integrate the amended schedule and execute TCN only**.

- Family/config: TCN / `tcn_01` exactly (width 32, six blocks, dropout 0.1,
  learning rate 0.001); no alternative configuration.
- Seeds: primary/search 20260713; outer 20260713, 20260714, 20260715.
- Horizons/folds: 1h, 3h, 6h × validation_fold_01–06; five regions per model.
- Stages: 18 epoch-selection + 18 full-inner + 54 full-outer + 1 fixed repeat
  = **91 fits**, at most **2,730 fit-epochs**, **28.842224 projected hours**
  including TCN's allowances. Inner/outer roles are exactly Section 5.
- Before scientific fitting: explicitly load and validate the successor,
  enforce config/fold/seed allowlists and the 30-epoch / 91-fit limits, pass
  synthetic schedule/holdout/watchdog tests, confirm P1 environment and row/
  scaler/reference gates, and create a versioned run ledger/checkpoint scope.
  No extra scientific pilot fit is added: sustained resource measurement comes
  from the first scheduled epoch fit and then every scheduled fit/epoch.
- Re-estimate remaining all-in cost from runtime measurements only before each
  fit and after each epoch. If actual elapsed plus conservative remaining
  projection exceeds 48h including the reserved GRU programme, suspend before
  further work and record a resource condition. Do not silently shrink GRU,
  change epochs/batch size/rows or add a retry. An identical checkpoint resume
  keeps the same fit identity and includes prior elapsed/failed time.
- Enforce 2h per fit, 12 GiB RSS, 5 GiB new artifacts and a persisted global
  48h watchdog across both families, including overhead. Use resource checks
  between batches and interrupt/checkpoint before a hard limit is crossed.
- Stop dependent scoring on OOM, nonfinite loss/gradients/predictions, failed
  chronology/scaler/row/checkpoint/reproducibility checks or an incomplete fit.
  Preserve failed evidence; no selection among only successful cells.
- Deliver locked checkpoints, fit/elapsed ledger, versioned leakage audits,
  complete paired TCN development metrics and the unchanged promotion-rule
  evaluation. Stop after TCN. GRU's 91 fits / 11.399307h remain a separate
  subsequent execution task within the same overall ledger.

Implementation condition: P1 `read_protocol` still selects the historical v1
file, `fit_stage` permits up to 60 epochs, and the smoke CLI is deliberately
limited to diagnostics. The new JSON is **declarative, not a runnable training
command**. P1.6 must integrate and test a scientific scheduler, strict amended
limits, runtime accounting and separate evaluation before fitting. P1.5 makes
no training-code changes and does not imply these conditions already pass.

## 8. Validation and scope record

All **16 focused metadata tests passed**. They independently check original-file hashes, unchanged
scientific objects, exact candidate subsets, 72 contract rows / 18 paired
cells, stage Cartesian counts, timing arithmetic, allowances, headroom and
next-task/outer-protection controls. They read only metadata; they import no
training runtime and execute no fit. Commands/results are in `PROGRESS.md`.
Scoped Ruff lint and formatting checks passed with cache disabled. Final
`git diff --check` passed; `git status --short` lists exactly four new files
and three additive governance changes. `git diff --stat` reports the tracked
governance changes; untracked outputs are listed by status. No protected
tracked data, models, manifests, implementation, dependencies or original
protocol/evidence files changed. New-file whitespace checks also passed.

No scientific model was trained/refitted; no outer metric was used to decide
the budget; no data/model/manifest/frozen result was modified; no final-holdout
file was read or hashed. Final holdout remains **sealed for scientific
evaluation with a recorded byte-level access incident**, with scientific
blindness preserved under the existing adjudication. Phase 6 remains not
started / not authorised. No commit or push.

## 9. Evidence register and decision table

Only the supplied local protocol and completed P1 evidence inform this
resource amendment; no new literature or hardware-performance claim is added.

- [1] Phase 5B-P0 protocol/config and the hyperparameter-budget/comparison-contract
  CSVs, frozen 2026-09-05. Primary project evidence for candidates, populations,
  nested roles, seeds, ceilings and scientific invariants.
- [2] Phase 5B-P1 implementation-validation report, smoke-benchmark CSV,
  model-parameters CSV and implementation-validation JSON, 2026-09-06. Primary
  local measurements for timing, hardware, memory and checkpoint integrity;
  limited to two smoke epochs per smallest configuration. All eight source
  paths and byte hashes are in the successor's amendment record.

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Keep measured singleton architectures | P1 timing/memory and frozen candidate list | Infer wider throughput from parameters | Narrow capacity evidence | Exact tcn_01/gru_01 allowlist |
| Freeze 30 epochs and retain all stages/seeds | 40.241531h projection with 7.758469h headroom | Cut folds or stability seeds | Possible undertraining | Cap diagnostics, no adaptive extension |
| Keep TCN priority and GRU baseline | 28.842224h TCN, 11.399307h GRU | Equal architecture sweeps | No broad architecture conclusion | Sequential family allocation |
| Lock family before outer-score release | Original evaluation-only boundary | Adaptive follow-up from outer scores | Runner must enforce barrier | No score-driven budget/config/seed choice |
| Conditional readiness | Two-epoch extrapolation and missing scientific scheduler | Claim measured full-run feasibility | Sustained runtime uncertain | Integrate guards and stop on resource breach |

PHASE 5B TRAINING BUDGET CONDITIONALLY READY
