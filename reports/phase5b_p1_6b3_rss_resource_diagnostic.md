# Phase 5B-P1.6B3 RSS resource diagnostic

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**  
**Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**  
**新加坡区域 PM2.5 短时浓度预测与趋势解释**

Date: 2026-09-15. Diagnostic only; no fix applied and no training resumed.
Run: `run_cb3acf5a487bfdb9b829`.

## Finding

**Primary classification: C — genuine application memory leak in the Windows RSS monitor.** Every check retains another ctypes structure/pointer type in a process-global cache. This is a monitoring-code defect, not evidence of a TCN tensor/model leak. It was reproduced without observations, torch, a model, an optimizer or training. Attribution of the original crossing to this leak is strongly supported by its magnitude and 1,364,548 recorded checks; the exact original RSS curve and peak were not saved.

The smallest recommended correction is to reuse one Windows memory-counter structure/pointer type and API binding, while retaining the 12 GiB ceiling. Do not increase the ceiling to accommodate this accumulation. The correction, telemetry improvement and same-run compatibility treatment below are proposals only.

## 1. Exact interruption and current state

| Field | Verified value |
|---|---|
| Fit ID | `fit_ef524882e79d2e55647cb3f31a8aa978af7aebc97f8ac3a71d3438f18134b6a7` |
| Position | Fit 58 of 91; zero-based sequence 57 |
| Stage | `outer_refit` |
| Fold | `validation_fold_03` |
| Horizon | 3 hours |
| Seed | `20260713` |
| Configuration | `tcn_01` |
| Attempt | 1 |
| Frozen selected epochs for this refit | 27 |
| Last successful heartbeat | Epoch 10, batch 1,039 |
| Last heartbeat, SGT | 2026-09-15 20:07:47.381360 |
| Interruption, SGT | 2026-09-15 20:07:47.403839 |
| Charged interrupted-fit elapsed | 265.56519759999355 seconds |
| Reason | `12 GiB process RSS ceiling reached` |

Ledger state is **57 COMPLETE, 1 INTERRUPTED, 0 FAILED, 33 PENDING, 0 RUNNING**, with null active session. The durable ledger records **31,242.489320500055 seconds**; adding the preserved B0 preparation cost of 9.514957899984438 seconds gives **31,252.00427840004 seconds** in global budget accounting. This explains the user's approximately 31,252 seconds.

The session ran from approximately 11:27:12 to 20:07:47 SGT. The initial diagnostic inventory found no Python/Pythonw process. This task performed no scientific fit, observational load, outer-score evaluation or final-holdout access.

## 2. Available RSS history and the telemetry gap

The SQLite ledger contains **1,364,548 FIT_HEARTBEAT events**, 58 starts, 57 completions, one interruption and one preparation charge. Every heartbeat's JSON keys were inspected: only `epoch`, `event`, `fit_elapsed_seconds`, `step`, `steps` occur. There is **no numeric RSS, working-set, private-bytes or GPU-memory field**. The two-line runner log records preparation and start only. A scoped search of this run's JSON/log files found only the RSS failure message, with no numeric memory history.

`FitContext.heartbeat()` measures RSS and returns a dictionary containing `rss_bytes`, but persists only the caller-supplied batch/epoch details. The training loop ignores the returned dictionary. The crossing exception occurs before the measured number is persisted. Consequently:

- RSS after each of the 57 completed fits is unavailable; it must not be invented.
- The exact crossing bytes, original peak and crash-time free RAM are unavailable. The recorded guard established only RSS > 12 GiB.
- A monotonic original working-set curve versus a coincident final transient peak cannot be proved from saved samples.
- Monotonically accumulating retained type objects can be reconstructed from code and heartbeat counts, and the leak is independently measurable.

On Windows, the repository's `rss_bytes` is `PROCESS_MEMORY_COUNTERS.WorkingSetSize`: current working-set bytes, not private committed bytes or CUDA allocated/reserved memory [2]. The per-fit table below supplies the best available event history and clearly labels a probe-based retention estimate separately from unavailable original RSS.

## 3. Reproduced root cause

In `src/pm25_forecasting/deep/orchestration.py`, `current_rss_bytes()` defines a new local `ProcessMemoryCounters` class at line 1124 on every invocation. At line 1145, `ctypes.POINTER(ProcessMemoryCounters)` creates a pointer type for that newly defined type. CPython caches pointer types [1]. Every class definition creates a distinct type/cache key, so the cache strongly retains a new structure/pointer pair on every check. Reusing the class would reuse the pointer type.

The monitor is called after every batch and epoch, and at executor completion. The cache survives fit boundaries and garbage collection. Recreating the WinDLL/API wrappers also creates unnecessary churn, but the unbounded structure/pointer cache is the demonstrated permanent retention mechanism. CUDA cache flushing does not address these Python objects; garbage collection cannot release objects rooted in the cache.

A separate, bounded CPython 3.12.10 process called the unchanged repository monitor 20,000 times, with garbage collection after each 5,000-call block. An observer using one stable ctypes type measured working set and counted cached local monitor types. The probe had a 512 MiB stop cap and imported no data/training modules. Another 20,000 calls to that stable observer served as a control. The control existed only in the diagnostic process; it did not patch production code.

| Probe phase | Calls | Retained monitor types | Pointer-cache entries | Measured RSS MiB |
|---|---:|---:|---:|---:|
| Baseline | 0 | 0 | 4 | 25.691 |
| Original, after GC | 5,000 | 5,000 | 5,004 | 62.977 |
| Original, after GC | 10,000 | 10,000 | 10,004 | 100.512 |
| Original, after GC | 15,000 | 15,000 | 15,004 | 137.852 |
| Original, after GC | 20,000 | 20,000 | 20,004 | 174.547 |
| Stable control, after GC | 20,000 additional | 20,000 | 20,004 | 174.547 |

The original monitor added **156,086,272 bytes = 148.855 MiB**, approximately **7,804.3 bytes/check**, and retained exactly 20,000 new monitor types after GC. The stable control added **zero cache entries and zero measured RSS bytes**. Exact samples are preserved in `reports/tables/phase5b_p1_6b3_rss_diagnostic.json`.

Applying the short-probe slope to the inferred crossing check (1,364,549) gives approximately **9.918 GiB of monitor-related growth**. This is a scale estimate, **not measured original-run RSS**; allocator layout and working-set trimming can affect it. It is quantitatively sufficient to explain most of a 12 GiB process footprint alongside framework/data/normal fit allocations. P1's TCN smoke peak was 1.641 GiB, although that short smoke is not an exact full-run baseline [4].

There were already **1,352,817 successful checks before fit 58**. That fit added 11,731 successful checks, approximately 87.3 MiB at the probe slope, before the crossing. This is evidence of accumulation across the 57 successful fits, rather than retention arising only in the interrupted fit. No row-count expansion occurs between fits 55–58; the failure was late in epoch 10, not at dataset construction. A large allocation unique to that fit is not needed to explain the stop. Exact historical RSS fluctuations remain unknown.

## 4. Competing explanations and row counts

| Candidate | Assessment |
|---|---|
| A. Larger later-fold data | Not primary: preceding three fits have identical counts; earlier successful full-inner fits used more rows. |
| B. Retained/cached allocator memory | Normal allocator residency may contribute to baseline RSS. The reproduced permanent type retention is not merely reusable allocator capacity. |
| C. Genuine memory leak | **Identified in the Windows RSS monitor**, through unbounded ctypes pointer-type retention. Strongest explanation of the accumulated excess. |
| D. Transient peak | A coincident contribution cannot be excluded without numeric historical telemetry, but is not required to explain the stop. |
| E. Another cause | Per-batch event volume produced a 309,166,080-byte ledger, but no evidence attributes approximately 10 GiB of RAM to it. No hardware-RAM exhaustion or CUDA OOM is evidenced. |

| Successful comparator / interrupted fit | Stage | Fold / horizon / seed | Training rows | Validation rows |
|---|---|---|---:|---:|
| Fits 34–36, COMPLETE | full_inner_refit | fold 06 / h1,h3,h6 / search seed | 325,425 | 10,800 |
| Fits 49–51, COMPLETE | outer_refit | fold 02 / h3 / all three outer seeds | 293,055 | 10,800 |
| Fit 55, COMPLETE | outer_refit | fold 03 / h1 / 20260713 | 303,855 | 10,800 |
| Fit 56, COMPLETE | outer_refit | fold 03 / h1 / 20260714 | 303,855 | 10,800 |
| Fit 57, COMPLETE | outer_refit | fold 03 / h1 / 20260715 | 303,855 | 10,800 |
| **Fit 58, INTERRUPTED** | **outer_refit** | **fold 03 / h3 / 20260713** | **303,855** | **10,800** |

Counts are mapped from immutable fit-plan records to the frozen bounded population contract. No observations were reloaded. The interrupted fit has 21,570 fewer training rows than successful fold-06 full-inner fits. Its input minibatch remains 256 × 168 × 10 float32 (approximately 1.64 MiB). `SequenceDataset.batch()` materializes only a minibatch, not the full overlapping sequence cube. The 10,800 validation rows are the held-aside comparison cohort; no outer validation dataset is passed to `fit_stage` for this outer refit.

## 5. Origin of the 12 GiB ceiling

The ceiling first appears in P0 commit `3912e86` (2026-09-05) in the deep-temporal protocol/base configuration. The protocol explicitly calls the thresholds “project stop budgets, not measured runtime forecasts” [3]. It is a conservative project safety budget, not a measured sustained full-run requirement or a hardware-derived maximum.

P1 later measured 1,761,882,112 bytes for TCN and 1,809,555,456 bytes for GRU with 10,240 training rows and two epochs. P1.5 retained 12 GiB without establishing sustained 91-fit RSS stability [4,5]. The affected Windows monitor was introduced later by P1.6A commit `ac90994` (2026-09-07). The earlier short smoke therefore did not test this later million-call monitoring leak. Runner, B0 and B2 contracts inherited the ceiling.

This machine reports **31.176 GiB usable physical RAM**, consistent with approximately 31.2 GiB. At diagnostic inspection it had **12.828 GiB available**, without a training process. These are current Win32_OperatingSystem readings, not crash-time memory. More installed RAM does not make unbounded retention safe.

## 6. Smallest proposed correction — not applied

1. Define/cache the Windows counter structure, pointer type and API signatures once per process; keep counter instances local. Preserve WorkingSetSize semantics, ABI widths and failure behavior. Do not clear the private ctypes global cache as a workaround.
2. Retain **12 GiB**. Do not change architecture, batch size, sequence length, folds, horizons, seeds, rows, fit count, epoch allocation or scientific compute reservations. Consider a modest increase only if subsequent authorised, leak-free evidence demonstrates a stable legitimate footprint near the limit.
3. Add a no-training regression test with thousands of monitor calls: type-cache size must stay bounded after GC, RSS growth must stay within a small tolerance, and values must agree with a stable Windows observer.
4. Persist numeric RSS at a modest cadence and fit boundaries, plus actual RSS/configured ceiling on interruption. Keep safety checks per batch; logging need not create another event per batch. This closes the diagnosed telemetry gap.
5. Version and validate the monitoring-only compatibility treatment below before a separately authorised resume. Do not silently relax a source hash or rewrite frozen provenance.

No correction has been applied. The one-type control was only an observer in a disposable diagnostic process.

## 7. Same-run resumability and preservation

Read-only validation of current code/config/plan/runtime and **all 57 completed checkpoint bundles** passes. `inspect_run_state` reports **EXACT_RUN_VALID_FOR_RESUME**, `valid_for_resume=true`. No writable runner, scientific executor or lease was instantiated. Lock acquisition was deliberately skipped for read-only inspection; independent process inventory found no Python/Pythonw process. A future authorised resume must acquire its normal lease and pass fresh live gates.

The runner validates completed checkpoint member hashes and skips COMPLETE rows. It retries the interrupted fit with the same fit ID/next attempt number, then the 33 pending fits. Resume is at the fit boundary: fit 58 restarts at epoch 1 for its frozen **27 selected epochs**, not at epoch 10. Its 265.565 seconds and all prior work remain charged. There are **34 incomplete fit identities**, not extra candidates; the 91-fit plan is unchanged.

**Compatibility qualification:** unchanged code is structurally resumable now, but still leaks, so resuming it is not recommended. Fixing `orchestration.py` changes the pinned executor hash. B2 binds that hash into run identity and authorised runtime: a naive edit is rejected, while ordinary identity regeneration selects another run. Thus **corrected-code same-run resume is not yet enabled**. It needs an explicitly authorised, versioned monitoring-only compatibility amendment recording original/corrected code hashes, verifying unchanged scientific primitives/plan/population/runtime, retaining original run/checkpoint identities, and validating completed bundles without rewriting them. This must be reviewed/tested; the diagnostic neither bypasses the guard nor claims the amendment exists.

The 57 completed fits are intact and do not require retraining to address this monitor defect. The accompanying JSON lists SHA-256 hashes for **245 preserved durable run/code/config/plan/preflight files**. SQLite shared-memory coordination state is excluded from durable-file hashing; the WAL was empty. The pre-existing modified B2 preflight file was retained. No scientific source, configuration, model, ledger or plan was changed.

## 8. Best available per-fit history

**Recorded check counts/times are real; numeric original-run RSS is unavailable for every row.** Completed fits have executor-complete heartbeats that passed the RSS guard, but numeric RSS was discarded. The final column below is solely the isolated-probe slope times cumulative successful calls. It excludes normal process memory and is **not the original total RSS curve**. Full fit IDs and exact records are in the companion diagnostic JSON. Stage labels: epoch = epoch_selection, inner = full_inner_refit, outer = outer_refit. All timestamps are SGT on 2026-09-15.

| Fit # | Stage | Fold | h | Seed | Status | Last check SGT | Cumulative checks | Probe-scaled retention GiB; NOT measured run RSS |
|---:|---|---:|---:|---:|---|---|---:|---:|
| 1 | epoch | 1 | 1 | 20260713 | COMPLETE | 11:37:28 | 27,249 | 0.198 |
| 2 | epoch | 1 | 3 | 20260713 | COMPLETE | 11:49:02 | 58,690 | 0.427 |
| 3 | epoch | 1 | 6 | 20260713 | COMPLETE | 12:00:37 | 90,131 | 0.655 |
| 4 | epoch | 2 | 1 | 20260713 | COMPLETE | 12:08:15 | 110,842 | 0.806 |
| 5 | epoch | 2 | 3 | 20260713 | COMPLETE | 12:20:17 | 143,543 | 1.043 |
| 6 | epoch | 2 | 6 | 20260713 | COMPLETE | 12:30:20 | 170,794 | 1.241 |
| 7 | epoch | 3 | 1 | 20260713 | COMPLETE | 12:42:49 | 204,755 | 1.488 |
| 8 | epoch | 3 | 3 | 20260713 | COMPLETE | 12:55:23 | 238,716 | 1.735 |
| 9 | epoch | 3 | 6 | 20260713 | COMPLETE | 13:01:42 | 255,697 | 1.858 |
| 10 | epoch | 4 | 1 | 20260713 | COMPLETE | 13:07:25 | 270,960 | 1.969 |
| 11 | epoch | 4 | 3 | 20260713 | COMPLETE | 13:11:18 | 281,527 | 2.046 |
| 12 | epoch | 4 | 6 | 20260713 | COMPLETE | 13:21:16 | 308,530 | 2.242 |
| 13 | epoch | 5 | 1 | 20260713 | COMPLETE | 13:32:06 | 337,715 | 2.455 |
| 14 | epoch | 5 | 3 | 20260713 | COMPLETE | 13:41:58 | 364,468 | 2.649 |
| 15 | epoch | 5 | 6 | 20260713 | COMPLETE | 13:48:13 | 381,493 | 2.773 |
| 16 | epoch | 6 | 1 | 20260713 | COMPLETE | 14:01:18 | 416,746 | 3.029 |
| 17 | epoch | 6 | 3 | 20260713 | COMPLETE | 14:15:19 | 454,517 | 3.304 |
| 18 | epoch | 6 | 6 | 20260713 | COMPLETE | 14:19:32 | 465,849 | 3.386 |
| 19 | inner | 1 | 1 | 20260713 | COMPLETE | 14:26:37 | 484,966 | 3.525 |
| 20 | inner | 1 | 3 | 20260713 | COMPLETE | 14:38:25 | 516,827 | 3.756 |
| 21 | inner | 1 | 6 | 20260713 | COMPLETE | 14:50:17 | 548,688 | 3.988 |
| 22 | inner | 2 | 1 | 20260713 | COMPLETE | 14:55:01 | 560,833 | 4.076 |
| 23 | inner | 2 | 3 | 20260713 | COMPLETE | 15:06:27 | 588,434 | 4.277 |
| 24 | inner | 2 | 6 | 20260713 | COMPLETE | 15:14:29 | 607,203 | 4.413 |
| 25 | inner | 3 | 1 | 20260713 | COMPLETE | 15:27:21 | 639,292 | 4.647 |
| 26 | inner | 3 | 3 | 20260713 | COMPLETE | 15:39:35 | 670,235 | 4.871 |
| 27 | inner | 3 | 6 | 20260713 | COMPLETE | 15:42:39 | 678,258 | 4.930 |
| 28 | inner | 4 | 1 | 20260713 | COMPLETE | 15:44:55 | 684,199 | 4.973 |
| 29 | inner | 4 | 3 | 20260713 | COMPLETE | 15:45:23 | 685,388 | 4.982 |
| 30 | inner | 4 | 6 | 20260713 | COMPLETE | 15:52:11 | 703,209 | 5.111 |
| 31 | inner | 5 | 1 | 20260713 | COMPLETE | 15:59:50 | 722,906 | 5.254 |
| 32 | inner | 5 | 3 | 20260713 | COMPLETE | 16:07:56 | 740,141 | 5.380 |
| 33 | inner | 5 | 6 | 20260713 | COMPLETE | 16:11:43 | 747,528 | 5.433 |
| 34 | inner | 6 | 1 | 20260713 | COMPLETE | 16:23:45 | 772,989 | 5.618 |
| 35 | inner | 6 | 3 | 20260713 | COMPLETE | 16:39:37 | 811,180 | 5.896 |
| 36 | inner | 6 | 6 | 20260713 | COMPLETE | 16:40:06 | 812,454 | 5.905 |
| 37 | outer | 1 | 1 | 20260713 | COMPLETE | 16:47:31 | 832,327 | 6.050 |
| 38 | outer | 1 | 1 | 20260714 | COMPLETE | 16:55:00 | 852,200 | 6.194 |
| 39 | outer | 1 | 1 | 20260715 | COMPLETE | 17:02:26 | 872,073 | 6.339 |
| 40 | outer | 1 | 3 | 20260713 | COMPLETE | 17:14:48 | 905,194 | 6.579 |
| 41 | outer | 1 | 3 | 20260714 | COMPLETE | 17:27:12 | 938,315 | 6.820 |
| 42 | outer | 1 | 3 | 20260715 | COMPLETE | 17:39:37 | 971,436 | 7.061 |
| 43 | outer | 1 | 6 | 20260713 | COMPLETE | 17:52:09 | 1,004,557 | 7.301 |
| 44 | outer | 1 | 6 | 20260714 | COMPLETE | 18:04:37 | 1,037,678 | 7.542 |
| 45 | outer | 1 | 6 | 20260715 | COMPLETE | 18:17:05 | 1,070,799 | 7.783 |
| 46 | outer | 2 | 1 | 20260713 | COMPLETE | 18:21:49 | 1,083,406 | 7.875 |
| 47 | outer | 2 | 1 | 20260714 | COMPLETE | 18:26:34 | 1,096,013 | 7.966 |
| 48 | outer | 2 | 1 | 20260715 | COMPLETE | 18:31:19 | 1,108,620 | 8.058 |
| 49 | outer | 2 | 3 | 20260713 | COMPLETE | 18:42:06 | 1,137,271 | 8.266 |
| 50 | outer | 2 | 3 | 20260714 | COMPLETE | 18:52:56 | 1,165,922 | 8.474 |
| 51 | outer | 2 | 3 | 20260715 | COMPLETE | 19:03:41 | 1,194,573 | 8.683 |
| 52 | outer | 2 | 6 | 20260713 | COMPLETE | 19:11:00 | 1,214,056 | 8.824 |
| 53 | outer | 2 | 6 | 20260714 | COMPLETE | 19:18:18 | 1,233,539 | 8.966 |
| 54 | outer | 2 | 6 | 20260715 | COMPLETE | 19:25:48 | 1,253,022 | 9.107 |
| 55 | outer | 3 | 1 | 20260713 | COMPLETE | 19:38:21 | 1,286,287 | 9.349 |
| 56 | outer | 3 | 1 | 20260714 | COMPLETE | 19:50:49 | 1,319,552 | 9.591 |
| 57 | outer | 3 | 1 | 20260715 | COMPLETE | 20:03:21 | 1,352,817 | 9.833 |
| 58 | outer | 3 | 3 | 20260713 | INTERRUPTED | 20:07:47 | 1,364,548 | 9.918 |

## 9. Validation, limits and references

- Ledger/identity/checkpoint inspection: PASS; 57 complete bundles valid, one interrupted, 33 pending. No fits executed.
- Isolated original-monitor reproduction: 20,000 types retained and 148.855 MiB growth after GC. Stable control: no further cache/RSS growth over 20,000 calls.
- All 58 attempted fits mapped to frozen stage counts. No PM2.5 observation container opened, read, hashed or enumerated.
- Production code/config/plan unchanged; no fix, training, outer-score release, commit or push. The final holdout remains **sealed for scientific evaluation with a recorded byte-level access incident**; no new access here.
- The stopped process heap and original numeric RSS values are unavailable. Baseline allocator/framework contributions and any coincident transient peak cannot be quantified. The monitor leak is experimentally established and quantitatively sufficient to be the primary cause.
- This diagnostic used the bounded probe and read-only integrity checks, not scientific/model/pipeline tests. Report/JSON consistency, preservation hashes and `git diff --check` were checked.

[1] Python Software Foundation, [Python 3.12 ctypes POINTER reference](https://docs.python.org/3.12/library/ctypes.html#ctypes.POINTER), accessed 2026-09-15. Supports pointer-type caching. Installed runtime: CPython 3.12.10; local ctypes imports `_pointer_type_cache` from `_ctypes`.

[2] Microsoft, [PROCESS_MEMORY_COUNTERS](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters), accessed 2026-09-15. Supports current working-set byte semantics.

[3] `reports/phase5b_deep_temporal_protocol.md:143`, base config and original P0 commit `3912e86`.

[4] `reports/phase5b_p1_neural_implementation_validation.md`, resource table; `reports/tables/phase5b_p1_smoke_benchmark.csv`.

[5] `reports/phase5b_p1_5_compute_budget_adjudication.md`, resource facts; `configs/phase5b_deep_temporal_amended.json`.

[6] Current run's ledger, snapshot, plan/run/identity manifests, preparation audit, 57 checkpoint bundle manifests and two-line runner log. Companion `reports/tables/phase5b_p1_6b3_rss_diagnostic.json` contains extracted facts and probe samples.

[7] `orchestration.py`: dynamic type at 1124, POINTER at 1145, RSS guard at 1203, persistence at 1215, checkpoint validation and skip-completed runner loop. `scientific.py`: code/run identity and resume binding. `training.py`: per-batch callback. `data.py`: lazy SequenceDataset batches. All paths are under `src/pm25_forecasting/deep/`.

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Propose a bounded-lifetime Windows RSS monitor; retain 12 GiB | Isolated cache-growth reproduction, 1.36 million checks and identical adjacent counts | Raise ceiling to absorb retained type objects | Original RSS curve unavailable; source change needs governed compatibility | Future authorised monitor-only patch, telemetry and checkpoint-preserving resume validation; nothing applied now |

P1.6B3 RSS CAUSE IDENTIFIED
