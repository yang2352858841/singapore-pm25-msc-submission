# Phase 5B-P1 Neural Implementation Validation

Project: **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**  
Subtitle: **Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**  
Protocol: `phase5b_deep_temporal_v1`  
Validation date: 2026-09-06 (Asia/Singapore)

## Verdict

**PHASE 5B-P1 IMPLEMENTATION CONDITIONALLY READY**

The frozen sequence pipeline, compact TCN, stateless unidirectional GRU,
training loop and checkpoint boundary passed the authorised implementation and
bounded CUDA smoke checks. Both smoke fits completed before the interrupted
session stopped. The remaining condition is resource feasibility under the
unchanged 48-hour total training ceiling: a linear extrapolation from the
smallest TCN smoke configuration gives 78.36 hours for 163 fits if every fit
uses the largest fold for all 60 epochs. This is not a measured upper bound,
and the two width-64 TCN configurations have not been timed. It therefore
cannot support full Phase 5B execution or a protocol change.

This validation does not authorise the full search. It ran two fits only: one
`tcn_01` fit and one `gru_01` fit, each at horizon 1, seed `20260713`, 10,240
chronological training rows, batch size 256 and a maximum of two epochs. No
smoke MAE is reported or used for model or architecture selection.

## Recovered interrupted-run state

The completed run is
`experiments/deep/phase5b_p1/20260906T030416`. Its log records:

- `tcn_01` start at 03:04:28 and completion at 03:04:31;
- `gru_01` start at 03:04:31 and completion at 03:04:31;
- successful checkpoint, repeated-inference and CPU-fallback checks for both;
- final smoke completion before the earlier Codex session was interrupted.

The earlier `20260906T030241` directory is a completed preflight-only run. It
contains no training result and is retained as diagnostic provenance.

## Environment

| Item | Observed value |
|---|---:|
| Isolated environment | `.venv-neural` |
| Python | 3.12.10 |
| PyTorch | 2.14.0+cu126 |
| CUDA runtime | 12.6 |
| cuDNN | 91002 |
| GPU | NVIDIA GeForce RTX 4060 Laptop GPU |
| GPU memory reported by host | 8,188 MiB |
| NVIDIA driver | 616.56 |
| Precision | float32; mixed precision and TF32 disabled |
| Deterministic controls | deterministic algorithms on; cuDNN benchmark off; fixed seed |

The existing environment remained usable. It was not reinstalled or
redesigned, and `pip check` reported no broken requirements.

## Input, chronology and isolation gates

The real-data preflight first exposed one representation mismatch: equivalent
Singapore timestamps were represented as fixed-offset `UTC+08:00` in one
source and `Asia/Singapore` in the other. Exact timestamps and targets already
matched. Normalising the timezone dtype, without changing an instant or target,
resolved the mismatch.

After normalisation:

- all 18 fold/horizon FG0 population, target and retained-checkpoint identity
  checks passed;
- all 54 epoch-prefix, inner-validation and outer-validation chronology and
  embargo checks passed;
- every sequence was exactly `[t-168h, t-1h]` in canonical five-region order;
- scalers were fit only on the applicable training population, with fit
  intervals and source hashes retained in checkpoint metadata;
- the 30-day internal tail was the only validation population supplied to the
  smoke training loop; outer validation was not supplied to fitting, early
  stopping or model selection;
- bounded development loading ended before the final holdout; no final-holdout
  file was read, hashed or scored.

The holdout status remains **sealed for scientific evaluation with a recorded
byte-level access incident**. This task made no new holdout access.

## Implementation checks

The 35 focused tests passed. They cover exact sequence chronology and shape,
canonical regional ordering, target alignment, missing-value masks,
training-only scaler isolation and provenance, split-stage embargoes, TCN
causality, model input rejection, stateless GRU behavior, finite gradients,
parameter ceilings, deterministic prediction, and checkpoint tamper/load
validation.

Repository validation used the neural environment and an opt-in audit hook
that rejects raw or processed PM2.5 container opens before the operating system
opens the file. A full guarded collection produced 251 passes and 37 explicit
guard blocks: 32 setup errors and five test failures, all caused by legacy
integrity checks that intentionally read or hash a holdout-bearing PM2.5
container. The compatible remainder was then selected by exact class or test
node while retaining the guard; 251 holdout-safe tests passed. This consists of
228 passes in the main selection plus 23 safe Phase 4B tests. The 37 excluded
checks were not skipped during the diagnostic full run: each visibly proved
that the guard prevented its prohibited open.

Ruff's complete lint check passed. The eight Phase 5B-P1 Python files passed
the formatter check. A repository-wide formatter check reports 52 older files
that do not match the currently installed formatter; they were not reformatted
because they are outside this task. Both `.venv-neural` and the existing
project environment passed `pip check`. The three new report tables passed
JSON/CSV schema, row-count, candidate-set, scientific-result and parameter-cap
checks.

The TCN uses six left-padded causal residual blocks with dilations
`1,2,4,8,16,32` and receptive field 253. The GRU is unidirectional and creates
a zero hidden state for each forward call. All six frozen candidates build
below the 200,000-parameter ceiling:

| Candidate | Trainable parameters |
|---|---:|
| `tcn_01` | 37,345 |
| `tcn_02` | 141,825 |
| `tcn_03` | 141,825 |
| `gru_01` | 17,089 |
| `gru_02` | 58,305 |
| `gru_03` | 157,377 |

## CUDA smoke diagnostics

| Diagnostic | `tcn_01` | `gru_01` |
|---|---:|---:|
| Training rows | 10,240 | 10,240 |
| Internal-tail rows | 3,600 | 3,600 |
| Epoch 1 training seconds | 1.3119 | 0.3748 |
| Epoch 2 training seconds | 0.8781 | 0.3500 |
| Steps per epoch | 40 | 40 |
| Total fit-loop seconds | 2.3519 | 0.8335 |
| Last gradient norm, epoch 1 | 236.4494 | 70.4176 |
| Last gradient norm, epoch 2 | 149.4432 | 106.8906 |
| Finite loss and gradients | pass | pass |
| Trainable parameters | 37,345 | 17,089 |
| Checkpoint size | 168,873 B | 76,607 B |
| CUDA inference mean, batch 5 | 2.9655 ms | 1.3910 ms |
| CUDA inference p95, batch 5 | 3.4190 ms | 1.4491 ms |
| CPU fallback inference, batch 5 | 3.1388 ms | 5.3238 ms |
| Process peak RSS | 1.641 GiB | 1.685 GiB |
| CUDA peak allocated | 239.73 MiB | 365.83 MiB |
| CUDA peak reserved | 288.00 MiB | 556.00 MiB |
| Same-checkpoint repeat max absolute difference | 0 | 0 |
| Pre-save versus reloaded max absolute difference | 0 | 0 |

The reported gradient norms are the finite pre-clipping values; the frozen
maximum norm of 1.0 was then applied. The exact zero inference differences
validate deterministic repeated inference and tensor-only NPZ/JSON checkpoint
save/load on this host. They do not establish bitwise reproducible training
across hosts, drivers or PyTorch releases.

Process RSS is the observed whole-process peak, not incremental model memory.
CUDA peak statistics were reset before each fit and are practical host
measurements. GPU utilisation percentage was not sampled during the short
fits.

## Runtime projection and resource condition

Projection uses the steady second epoch's seconds per batch and the largest
frozen outer-training population. It assumes 60 epochs for every fit and does
not model early stopping.

| Projection | `tcn_01` | `gru_01` |
|---|---:|---:|
| Measured steady seconds per step | 0.021952 | 0.008751 |
| Largest-fold seconds per epoch | 28.8445 | 11.4982 |
| Largest-fold 60-epoch fit | 0.4807 h | 0.1916 h |
| 163 such fits | 78.3610 h | 31.2367 h |

These are linear planning estimates from the smallest configuration only.
They exclude validation, checkpoint I/O, input construction, thermal variation
and wider-model effects. The GRU estimate is below 48 hours, but GRU full
execution is outside this P1 validation. The TCN estimate exceeds the frozen
ceiling, so full TCN execution remains unauthorised until a separately scoped
resource gate resolves feasibility without silently reducing candidates,
folds, horizons, seeds, sequence length or epoch limits.

## Evidence and boundary

Machine-readable results are in:

- `reports/tables/phase5b_p1_smoke_benchmark.csv`;
- `reports/tables/phase5b_p1_model_parameters.csv`;
- `reports/tables/phase5b_p1_implementation_validation.json`.

Run-level checkpoints, logs, environment lock, bounded materialisation and
leakage audit remain in the ignored timestamped experiment directory. They are
diagnostic implementation evidence, not scientific forecast results.

No full Phase 5B search, 326-fit programme, XGBoost refit, final-holdout access,
Vision work, deployment work, Raspberry Pi work or ThingsBoard work occurred.
