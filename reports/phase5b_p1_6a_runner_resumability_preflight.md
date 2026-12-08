# Phase 5B-P1.6A Amended TCN Runner Integration and Resumability Preflight

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features

**中文名称:** 新加坡区域 PM2.5 短时浓度预测与趋势解释

**Date:** 2026-09-07

## 1. Scope and outcome

P1.6A integrated and tested the long-run orchestration boundary for the amended
TCN schedule. It did not execute a scientific fit, evaluate outer validation,
read observational data, or read, hash, score, semantically enumerate, or
otherwise inspect the final holdout population. The preflight CLI deliberately
offers only `export-plan`, `preflight`, and development-only `dev-run` modes;
the orchestrator additionally refuses the scientific plan unless a later task
sets its explicit scientific-execution authorisation boundary.

The active resource amendment is
`configs/phase5b_deep_temporal_amended.json`, byte SHA-256
`8219887977f35a217f0903605637d5d1a3e29d48a7c2a32e7d88f3cb8d0033ba`.
The original protocol/config and P0/P1/P1.5 evidence were not overwritten.

## 2. Frozen fit plan

The deterministic export is
`experiments/manifests/phase5b_p1_6a_tcn_authorised_fit_plan.json`.
It resolves to exactly one family/configuration, `TCN` / `tcn_01`, in this
fixed order:

| Stage | Fits | Role |
|---|---:|---|
| Epoch selection | 18 | One internal 30-day-tail fit for each of six folds and three horizons |
| Full-inner refit | 18 | One singleton-config refit per fold/horizon; score is recorded non-adaptively |
| Outer refit | 54 | Six folds × three horizons × three fixed seeds; evaluation deferred |
| Fixed repeat | 1 | Fold 01, horizon 1, seed 20260713 prediction-reproducibility repeat |
| **Total** | **91** | At most 30 epochs per fit and 2,730 fit-epochs |

Each fit ID is a SHA-256 identity over execution mode, family,
configuration/hash, stage, horizon, outer fold, seed, training interval,
validation interval/role, split identity and repeat ordinal. Timestamps and
machine-specific fields are excluded. Two independent generations returned
the same order and IDs. The frozen plan identity is:

`7ce43090c956332242e87503c1325cd75cb221f0155c8b5d15a294409686cbe0`

The runner rejects a changed amendment byte hash, scenario, split version,
fold/horizon/seed/config allowlist, six-hour embargo, epoch/fit ceilings,
duplicate ID, non-contiguous order, recomputed fit-ID mismatch, protocol hash,
or frozen plan-ID mismatch before observational data or fitting is available.
Scientific completion also requires matching fit ID, a reported epoch count
from 1 through the fit's frozen maximum, and `outer_validation_used=false`.

## 3. Durable completion and checkpoint model

The completion ledger is SQLite with WAL and `synchronous=FULL`. It binds its
91 rows to the plan ID, amended-config hash and exact runtime-provenance hash.
Each row stores sequence, fit ID/status, start/completion times, checkpoint
path/hash, candidate-config hash, data/split identity, package/runtime identity,
cumulative elapsed seconds, attempt count, failure message and non-adaptive
result metadata. A JSON snapshot makes state inspectable without querying SQL.
The run manifest holds the full interpreter, platform and installed-package
inventory; each ledger row holds its binding hash.

Checkpoint publication is fit-atomic:

1. The executor writes into `checkpoints/.partial/<fit-id>.attempt-N/`.
2. A completion manifest is written last with every member path, size and
   SHA-256 plus fit/config/data/runtime bindings.
3. Every member is validated, then the whole directory is atomically renamed
   to `checkpoints/<fit-id>/`.
4. Only after publication does one ledger transaction mark the fit complete.

On restart, every completed checkpoint is revalidated before it is skipped.
An interrupted partial directory is quarantined under `failures/`; the same fit
ID restarts from fresh model/optimizer state, and prior elapsed time remains
charged. This is fit-boundary resume, not intra-fit optimizer resume. A crash
after atomic publication but before the ledger commit is recovered by
validating the final checkpoint and completing the interrupted ledger row.

The future scientific layout is stable and deliberately separated:

```text
experiments/deep/phase5b_tcn/<protocol>/<run_id>/
  manifest/run_manifest.json
  manifest/fit_plan.json
  ledger/fit_ledger.sqlite
  ledger/fit_ledger_snapshot.json
  checkpoints/<fit_id>/
  metrics/
  logs/
  failures/
  summaries/
  locks/
```

Generated long-run directories are ignored; the frozen fit-plan manifest and
P1.6A summary are versioned repository evidence.

## 4. Fail-closed behaviour

| Condition | Behaviour |
|---|---|
| Interrupted checkpoint write | Never complete; quarantine `.partial`; restart the same fit ID fresh |
| Failed fit | Record `FAILED`, cumulative time and failure JSON; block dependent execution; no automatic retry |
| Corrupt completed checkpoint | Reject at restart before skip or retraining |
| Incomplete ledger entry | Recover a valid atomically published checkpoint; otherwise retain interruption and restart fresh |
| Duplicate or changed fit ID/order | Reject the plan before execution |
| Config or plan mismatch | Reject the run manifest/ledger binding |
| Different package environment | Reject the runtime-provenance binding |
| Insufficient disk | Refuse before execution and recheck during heartbeats |
| Per-fit epoch/time or RSS excess | Stop cleanly; preserve charged time and failure/interruption evidence |
| Projected global budget excess | Stop before the next fit or from a progress heartbeat; never reallocate scientifically |

Hard interruption loses at most the current incomplete fit's training state;
durable heartbeat accounting is refreshed at least every five seconds and on
each reported epoch completion. A resource-triggered stop is `INTERRUPTED`,
not `COMPLETE`, and cannot fabricate a scientific result.

## 5. Budget and disk preflight

The no-training preflight created a plan-bound 91-row pending ledger in the
isolated neural environment. Its exact starting report was:

| Item | Value |
|---|---:|
| Completed / remaining TCN fits | 0 / 91 |
| Estimated remaining TCN time, including its allowances | 28.842224 h |
| Reserved GRU programme | 11.399307 h |
| Projected global Phase 5B runtime | 40.241531 h |
| Global ceiling | 48.000000 h |
| Remaining safety margin | 7.758469 h |
| Budget guard | PASS |

The projection starts from the P1.5 conservative 1.25 variable multiplier and
TCN fixed allowance. After completed fits, it uses the greater of that factor
and the observed-to-planned elapsed factor. Accounted elapsed time persists
across processes. The guard runs before execution, before every fit, and from
batch/epoch progress callbacks; it stops rather than changing configurations,
epochs, seeds, folds, horizons, family allocation or the GRU reservation.

Disk evidence on `D:\` at preflight time:

| Item | Value |
|---|---:|
| Current free space | 92,828,803,072 bytes (86.454 GiB) |
| Expected typical generated output | 82,476,307 bytes (78.656 MiB) |
| Maximum new-run artefacts | 5 GiB |
| Required post-run free floor | 5 GiB |
| Required starting headroom | 10 GiB |
| Disk guard | PASS |

The live value is a point-in-time snapshot and must be recomputed immediately
before any later P1.6B start.

## 6. Development-only stop/restart proof

Three deterministic jobs wrote tiny JSON checkpoint fixtures only. They did
not import model/data code, train a model, read observations, or access outer
validation/final holdout.

| Separate process | Completed in process | Completed total | Remaining | Skipped |
|---|---:|---:|---:|---:|
| 1: controlled stop after one completion | 1 | 1 | 2 | 0 |
| 2: restart and finish | 2 | 3 | 0 | 1 |
| 3: all-complete restart | 0 | 3 | 0 | 3 |

Final ledger counts were three `COMPLETE` and zero `PENDING`, `RUNNING`,
`INTERRUPTED` or `FAILED`, with one attempt per fit. All checkpoint member
hashes revalidated on both restarts. Separate synthetic tests also proved
partial-write quarantine/same-ID restart and recovery of the crash window
between atomic checkpoint publication and the final ledger transaction.

## 7. Outer-validation and holdout integrity

Outer-refit/repeat plan records set `selection_allowed=false` and
`outer_score_access_allowed=false`. Outer score-like fields are rejected from
fit-completion state; plan/seed mutation signals are rejected. No family score
can be released until all 91 fits and checkpoint hashes are complete and an
immutable TCN family lock exists. Outer scores cannot change configuration,
seed allocation, plan size, architecture or continuation.

P1.6A used the repository's opt-in open-audit holdout guard for its focused
tests. The new plan/runner/tests use only configuration, split metadata and
synthetic fixture paths; no raw or processed PM2.5 container was opened. The
final holdout remains **sealed for scientific evaluation with a recorded
byte-level access incident**. Legacy whole-container tests remain outside this
run rather than weakening the boundary.

## 8. Validation record

- `PYTHONPATH=src;scripts`, `PYTEST_PLUGINS=phase5b_holdout_guard`, then focused
  pytest over `test_phase5b_runner_resumability.py`,
  `test_phase5b_budget_amendment.py`, `test_phase5b_data.py` and
  `test_phase5b_models.py`: **65 passed in 9.30 s**.
- The 14 new runner tests cover exact 91-fit scheduling, deterministic IDs,
  duplicate/holdout/config/runtime rejection, completion skipping, separate
  resume, partial/corrupt/incomplete checkpoint states, failed-fit terminal
  behaviour, disk/budget guards, outer non-selection, P1.6B authorisation and
  scientific epoch accounting.
- Scoped Ruff lint: PASS. Scoped Ruff format check: PASS. Python compilation:
  PASS.
- `git diff --check`, `git status --short` and `git diff --stat` are recorded
  in `PROGRESS.md`. No commit or push was made.

The initial sandboxed pytest/formatter attempts hit the known Windows temporary
directory/write policy, not a repository defect. The same tests in the normal
project environment exposed two implementation defects (Windows RSS `ctypes`
signature and failed-fit budget ordering); both were fixed before the final
65-test pass.

## 9. Required ten-point decision record

1. **Exact planned TCN fit count:** 91 (`18 + 18 + 54 + 1`), 2,730 maximum
   fit-epochs, only `tcn_01`.
2. **Checkpoint strategy:** fit-atomic staging, complete-member hash manifest,
   atomic directory publication, then transactional ledger completion.
3. **Resume behaviour:** validate-and-skip complete fits; quarantine and restart
   incomplete fits with the same ID; keep prior elapsed time charged; no silent
   automatic retry after terminal failure.
4. **Deterministic plan identity:**
   `7ce43090c956332242e87503c1325cd75cb221f0155c8b5d15a294409686cbe0`.
5. **Budget guard:** PASS at 40.241531 projected hours against 48 hours with
   7.758469 hours margin; persisted runtime re-estimation and clean stop are
   enforced without adaptive allocation.
6. **Disk requirement:** 10 GiB start headroom and 5 GiB post-run floor for a
   maximum 5 GiB new-run allocation; 86.454 GiB was free, so preflight passed.
7. **Interruption test:** PASS across three processes: 1 completed, then 1
   skipped/2 completed, then all 3 skipped.
8. **Tests:** 65 holdout-guarded focused Phase 5B tests passed; lint, format and
   compilation passed; final Git checks passed as recorded in `PROGRESS.md`.
9. **Final-holdout status:** sealed for scientific evaluation with a recorded
   byte-level access incident; P1.6A made no read/hash/score/semantic access.
10. **P1.6B scientific TCN start:** runner/resume/resource preflight is ready,
    but P1.6B still requires its separate explicit execution authorisation and
    a fresh live disk/budget check. P1.6A did not start it, and its CLI cannot.

PHASE 5B-P1.6A LONG-RUNNER READY
