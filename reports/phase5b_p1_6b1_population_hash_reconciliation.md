# Phase 5B-P1.6B1 Development Population Hash Reconciliation

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features

**中文名称:** 新加坡区域 PM2.5 短时浓度预测与趋势解释

**Investigation:** 2026-09-14; completed 2026-09-15 (Asia/Singapore).

**Scope:** Diagnostic/integrity only. No correction, scientific fitting, outer-validation fitting or scoring, launch, resume, commit or push.

## 1. Finding and classification

**BENIGN CONTRACT-CONSTRUCTION BUG**

The P1.6B0 launch-time identity check constructs operands that do not describe the frozen checksum population:

1. It constructs rows through the last authorised outer-validation issue, **2024-12-02 12:00 SGT**, but compares them with `whole_common_period_row_hash`, whose population continues through **2024-12-31**. At the first failing horizon, h1, the current population has **347,085 rows**, versus **350,615** in the frozen whole-period identity. The 3,530-row difference is the first concrete mismatch. It is an interval/cardinality mismatch before considering numeric values or serialisation.
2. It computes `whole_target_hash` from **the target column alone**. The frozen target hash was computed from **the four row keys followed by the target column**. This is a second, independent operand mismatch; changing only the population interval would leave it unresolved.

The original whole-common-period hashes remain valid historical evidence for their declared population. They were not incorrectly recalculated in this task. The defect is the new launch check's construction and use of those contracts. “Benign” here means an established construction defect rather than evidence of altered development observations; it does not make bypassing the guard permissible. Scientific execution remains blocked.

The authorised bounded history is unchanged from the preserved P1 snapshot: current CSV serialisation, preserved file bytes and its recorded SHA-256 all equal:

`38c89225d613cc11ea59a9913b9df4b11ca7b6ed0b451e09ee103ed8c84cb750`

Exact timestamp/value/missingness comparisons, all **54** P1 stage records and all **18** outer-fold count/key-order checks also pass. These findings establish bounded input continuity, not a claim about unread portions of the underlying source container.

## 2. Safe reproduction and exact failing path

`ScientificTCNExecutor.prepare()` in `src/pm25_forecasting/deep/scientific.py:780` installs the guard, loads the development history at lines 807–811, builds the per-horizon rows at lines 834–842 and hashes them at lines 850–851. The conditional at lines 852–855 raises:

```text
ValueError: Derived development population hash differs from frozen contract
```

The preserved failed-run JSON records that exact error and `scientific_fit_started=false`. The launch stopped on h1; the h3/h6 results below are additional diagnostic reproductions, not stages reached by that launch.

The separate `scripts/diagnose_phase5b_p1_6b1_population_hash.py` reproduces the same row construction and failing conditional without invoking `prepare()`, the scientific CLI, a trainer or an orchestrator. It installs the existing production open-audit guard before importing `deep.data`, prohibits model/training/PyTorch imports, and writes only aggregate evidence to standard output. Its output was saved as `reports/tables/phase5b_p1_6b1_population_hash_diagnostic.json`.

The loader request remains **end exclusive `2024-12-02T19:00:00+08:00`**. It uses the existing `load_development_history()` → `load_issue_history_wide()` route. The latter uses manifest-derived `nrows`, selects timestamp/quality/five-region columns, validates its last timestamp, then retains the requested context window. It does not hash the source file or use an unbounded PM2.5 read. Its physical prefix begins at the manifest's `2014-04-01T01:00:00+08:00`; the retained scientific history begins at `2016-12-25T00:00:00+08:00`. This distinction is explicit: the existing CSV loader traverses an earlier prefix before retaining the window.

No whole-period December suffix was loaded to force reproduction of the historical whole-period checksum. Its counts/bounds/checksums are cited from the frozen metadata. The only complete observational file hashed was the **separate, already materialised development-only P1 snapshot**, whose recorded end is 2024-12-02 18:00 SGT. No holdout-bearing container was hashed.

## 3. Expected and actual hashes

`KEYS = [issue_time_sgt, target_time_sgt, region, horizon_hours]`.

### Row identity

| Horizon | Expected whole-period row hash | Actual bounded row hash |
|---|---|---|
| 1h | `b7261c1612eaebc9cb860b4c020bdd01fb145527642a310d038145348e2c6348` | `bc9c79db91c7717ac1815e1d1aaf66c7db848ce9dbc4eb154b9c3fb6d1305903` |
| 3h | `45df260c72a6965ec5b244c4e8f9eb74af81c98047544681b0e8db9b0a1b3202` | `8a1e18d5b73b777b29f9a04fc27f1a208e62f4619f22171732e8c3abd440e77d` |
| 6h | `5a35fd6bf236f4af75d2695bb6c0603a2cf49d4860375163e0020bcc63e79bb8` | `5b9d61c221a430041185f177c12024aed8f470396e49a96d69e68032b4cf15be` |

### Target identity

| Horizon | Expected whole-period hash of KEYS + target | Actual bounded target-only hash used by launch |
|---|---|---|
| 1h | `9795bc300d5ad8be24f135c96820d7f47c989510ada3cb69f020231cd6249704` | `15c100350c5f8fbcbe9d607e650fa4aa14a5132c41e06b5542fc47fc79f923fa` |
| 3h | `4ad088231c831314298443bf0792bd6ed4d483c7889497d8c5a7228c365378bb` | `02ffd12201ef1cc611a62a1f741060d9de37390671fbe902420cb09b50b7ac19` |
| 6h | `a3913b6af384a32341a5b5fc3376334c9288f75013aa31389732739d5307ff30` | `128bcc8a975b50c3c1b5413b5d73109bfcb5ca940b5ab26722887d04b0df3dde` |

The JSON also records diagnostic bounded **KEYS + target** hashes (`ef669bbd…`, `e370b670…`, `8b8b03cc…`). They demonstrate the column-definition distinction on the same bounded rows. They are **not adopted replacement contract values**, and no expected hash was changed.

## 4. Population identity comparison

All times in this section are SGT (`+08:00`).

| Property | Frozen whole-common-period identity | Current bounded launch identity |
|---|---|---|
| First issue | 2017-01-01 00:00, all horizons | Same |
| Row counts h1 / h3 / h6 | 350,615 / 350,605 / 350,590 | 347,085 / 347,085 / 347,085 |
| Last issues h1 / h3 / h6 | 2024-12-31 22:00 / 20:00 / 17:00 | 2024-12-02 12:00, all horizons |
| First targets h1 / h3 / h6 | 2017-01-01 01:00 / 03:00 / 06:00 | Same |
| Last targets h1 / h3 / h6 | 2024-12-31 23:00, all horizons | 2024-12-02 13:00 / 15:00 / 18:00 |
| Maximum outer-validation issue | 2024-12-02 12:00 | Same; this is earlier than the whole-period matrix end |
| Excess whole-period rows h1 / h3 / h6 | 3,530 / 3,520 / 3,505 | Excluded by authorised bounded construction |
| Row checksum columns, in order | issue, target time, region, horizon | Same four KEYS |
| Target checksum columns, in order | KEYS, then target_pm25_ugm3 | target_pm25_ugm3 only |
| Comparison sort | issue_time_sgt, then alphabetic region | Same |
| Region order in comparison | central, east, north, south, west | Same |
| Index contribution | Excluded by `index=False` | Excluded; RangeIndex 0–347084 |
| Missing targets | Producer rejects missing target rows in its final dataset | Zero retained target nulls; 20 excluded target rows per horizon |
| Weather/mask-dependent target removal | Not permitted by frozen manifest | None |

The complete five-column diagnostic comparison schema is:

| Column order | Current dtype |
|---|---|
| issue_time_sgt | datetime64[ns, Asia/Singapore] |
| target_time_sgt | datetime64[ns, Asia/Singapore] |
| region | object |
| horizon_hours | int64 |
| target_pm25_ugm3 | float64 |

The frozen full feature matrices contain additional fields, but those are not selected into these row/target hashes. Freeze-time code explicitly selects the ordered KEYS and KEYS + target lists. Its manifest does not record a complete dtype or index-class inventory; no unsupported claim of independently recovered July in-memory dtypes is made. It explicitly converts timestamp columns to named `Asia/Singapore`, sorts the same way and excludes index labels from hashes. Current bounded rows and targets exactly match those rebuilt from the P1 snapshot; all current stage hashes also match P1's recorded hashes.

### Retained history, sequence and missingness

- **69,595 hourly rows**, from `2016-12-25T00:00:00+08:00` through `2024-12-02T18:00:00+08:00`.
- Columns in actual order: `timestamp_sgt, north, south, east, west, central, quality_flag`.
- Timestamp dtype: `datetime64[ns, Asia/Singapore]`, using `zoneinfo`; five regional columns: `float64`; quality flag: `object`.
- RangeIndex 0–69594; ordered and unique hourly timestamps. No timestamp or quality-flag nulls; **four missing values per region**.
- Bounded six-column timestamp/value frame hash: `d3e982fe7e919f8fb7aed1d382fead8c487388bebc86db1460d0e28de3ba4ba1`. Quality flags are excluded from this particular hash but included in the exact P1 CSV/dataframe comparison.
- Sequence storage: **69595 × 5 float64**, ordered `north, south, east, west, central`. Timestamp arrays, value arrays and finite-value masks exactly match P1. Each model input remains the fixed 168-hour history ending at `t-1`; no scaler or network was fitted on these observations.
- Neural row order is issue then `north, south, east, west, central`. The comparison copy uses alphabetic region order. The diagnostic uses each order for its corresponding historical hash; it does not conflate them.
- All 54 `(fold, horizon, epoch/inner/outer stage)` records match P1 in training count, validation count, training-key hash, training-target hash and validation-key hash. All 18 outer cells match the frozen comparison's training count, validation count and retained-reference ordered-key checksum. No prediction or accuracy metric was computed.

## 5. Freeze-time origin and code history

The expected hashes originate in **Phase 3.3B-2**, then were inherited by **Phase 5B-P0**, rather than first being created by P1, P1.5, P1.6A or P1.6B0.

| Stage / commit | Date (SGT) | Relevant action |
|---|---|---|
| Phase 3.3B-2 `636ee0e5e44884ecd0733d6f6e7a8abf73a79853` | 2026-07-28 17:25:39 | Introduced producer and `phase3b2_model_input_manifest.json` with whole-period row/target checksums |
| P0 `3912e86c7cad83e65e0705e9387e3db925cb956c` | 2026-09-05 22:45:37 | Copied those identities into `phase5b_model_comparison_contract.csv`; original protocol names the source manifest |
| P1 `b20d78f253f260d30956bf16309c781fe05493f0` | 2026-09-06 12:21:27 | Introduced current bounded sequence construction and its passing comparison against filtered frozen rows |
| P1.5 `45294da` | 2026-09-06 12:37:59 | Amended compute allocation; preserved scientific population and hash fields |
| P1.6A `ac90994` | 2026-09-07 14:58:58 | Added plan/ledger orchestration; no observational population reconstruction |
| P1.6B0 / HEAD `4db302b3266d812903f656cf9e90e50f6c175fd3` | 2026-09-07 21:06:11 | Added the defective bounded-versus-whole-period and target-only checks |

Relevant source anchors:

- `phase3b2_weather_comparison.py:223–276`: selected CSV loading; timestamp normalisation; sorted reference/modelling inputs.
- `phase3b2_weather_comparison.py:282–296`: select horizon, left-join reference on issue/region, sort issue/region and reject missing targets.
- `phase3b2_weather_comparison.py:311–313`: row hash uses KEYS; target hash uses KEYS + target.
- `phase3b2_weather_comparison.py:72–80`: common hash primitive used both at freeze and launch.
- `phase3b2_model_input_manifest.json:22–28`, `657–663`, `1292–1298`: frozen counts and timestamp bounds for FG0 h1/h3/h6; hash dictionaries at `1917–1928`.
- `phase5b_deep_temporal.json:134–147`: reference lineage and whole-population hash source.
- `run_phase5b_p1_smoke.py:75–89`: compares generated bounded rows with frozen rows **filtered to the same end**; it does not compare against a whole-period checksum.
- `run_phase5b_p1_smoke.py:139–150`: records the 54 stage identities in canonical neural region order.
- `scientific.py:839–855`: new failing check, attributed by Git blame to P1.6B0.

Git history/diffs show no subsequent change to the Phase 3 hash producer, its input manifest, the P0 comparison CSV or the P1 sequence builder. Thus the bounded population builder did not drift after P1; the incompatible check was introduced later in P1.6B0.

### Exact hashing rules

Both paths call the same `stable_frame_hash` implementation:

1. Encode the ordered column-name list with `json.dumps(columns, separators=(",", ":"))`, UTF-8.
2. Compute `pd.util.hash_pandas_object(frame[columns], index=False)` with the installed pandas defaults.
3. Convert the row hashes to a `uint64` NumPy array and append `row_hashes.tobytes()` in array order to the digest. The current Windows x64 runtime uses little-endian native uint64 bytes.
4. SHA-256 the concatenated column-list bytes and row-hash bytes.

There is no CSV serialisation, implicit sorting, dtype conversion, index hashing or missing-value imputation inside this primitive. Row/column order matters; dtype-dependent value hashing is delegated to pandas. Missingness counts are not separately prepended; any selected missing values would enter pandas' hashing. The historical expected target hash has a different column-list prefix from launch's target-only hash, independently of the differing time span.

The P1 snapshot checksum is a **different** hash: SHA-256 over the materialised `history.to_csv(index=False)` bytes, with its original CSV header and line endings. Current serialisation reproduces those bytes exactly. It is supporting bounded-data provenance, not the checksum compared at the failing guard.

## 6. Data-change alternatives and evidence limits

| Candidate explanation | Finding |
|---|---|
| A: changed underlying development values | Not found in the authorised bounded history; exact P1 CSV and values match |
| B: changed row ordering | Not found for the bounded history/population; both relevant ordering conventions and all historical stage/key checks match |
| C: dtype/timezone/index normalisation | Not the failing guard's cause; same hash primitive and target timezone route, with exact P1 bounded checks passing |
| D: processed-file regeneration/replacement | File metadata/history gives no indication of post-freeze regeneration; bounded content matches P1 |
| E: scientific population construction changed | P1 builder is unchanged; the later B0 integrity comparison incorrectly uses whole-period anchors against its bounded output |
| F: freeze/launch hash definition differs | Confirmed: same primitive but different selected target columns and different population interval |
| G: another cause | No additional cause needed to explain this failure |

The diagnostic's first strict P1 dataframe comparison rejected the timezone implementation chosen by the diagnostic CSV parser (`pytz` versus the existing loader's `zoneinfo`, despite identical displayed timezone names). The diagnostic parser was corrected to restore the loader's exact timezone object. No production normalisation or frozen file changed. The independent identical CSV checksum and subsequent exact dataframe/stage checks distinguish this diagnostic parsing issue from the original launch failure.

Unchanged-data claims are limited to the retained P1 development history and derived population. The whole container and the later December common-period suffix were intentionally not reverified. Frozen full-period dtype details unavailable in the manifest remain unavailable; they are not fabricated to fill an audit table.

## 7. Git and safe file provenance

Initial Git status/diff were clean at HEAD `4db302b`. On continuation, the only new files were the diagnostic script and JSON from this investigation; that state was retained. There were no pre-existing tracked modifications to overwrite.

Processed wide-file **metadata only**, recorded during the initial inspection:

| Field | Value |
|---|---|
| Size | 16,288,953 bytes |
| Creation UTC | 2026-07-10T10:00:06.1081612Z |
| Last write UTC | 2026-07-13T07:46:27.4639702Z |
| Last access UTC at that inspection | 2026-09-14T15:22:57.0568453Z |

The last write predates the freeze. Access time is not regeneration evidence. Its path history records `0b1646d`; the existing Git index blob ID was read as metadata, not recomputed from the container. Metadata alone is not proof of content immutability; the independently matching bounded P1 snapshot provides the stronger scoped evidence.

Current SHA-256 values below were computed **only for code/configuration and non-observational manifest/table files**:

| File | SHA-256 |
|---|---|
| `src/pm25_forecasting/deep/data.py` | `594174966c58187599d9272c91939e9a686801c144bb996b78059d217f20f2b6` |
| `src/pm25_forecasting/deep/scientific.py` | `43f4696575f62a08a9e1117e38ef82d041b3be76beb452a848551c2c95cafd74` |
| `src/pm25_forecasting/deep/orchestration.py` | `79e2cf64e3f2137c730ae650db442bdd15efdb6bba9a253cfc1a98b15d47f916` |
| `src/pm25_forecasting/features/pm25_features.py` | `8c2caf3c0ebbb6deb07e8c0592708d221e9cac642b05856cd4f1fba6fe99f087` |
| `src/pm25_forecasting/evaluation/phase3b2_weather_comparison.py` | `5c1b9f8cf945c7af4781b50888919ff05f28366eb10120e5118302697ce7cf9c` |
| `scripts/run_phase5b_p1_smoke.py` | `a38ca28c9450a43b3856912c839120ae84412fb58caf9f9c8dc73742e10e9233` |
| `configs/phase5b_deep_temporal.json` | `c652a86bb39dbc2aea47b3ef48c03a0dabc3917a8c51b3b5b40802ec4f2a24eb` |
| `configs/phase5b_deep_temporal_amended.json` | `8219887977f35a217f0903605637d5d1a3e29d48a7c2a32e7d88f3cb8d0033ba` |
| `configs/phase5b_p1_6a_tcn_runner.json` | `0a57f43d2b46a12f1a18bf501523252e369a4b4eb375fa16ea36655c3c05a6ff` |
| `configs/phase5b_p1_6b_tcn_execution.json` | `274c464e7e6fccb142cd5ffb186547377e1224207aa4c7fb62d1775a44388e07` |
| `reports/tables/phase5b_model_comparison_contract.csv` | `a54a321660087f00805c5a99eea059427cb80fd495dce08b6720ffc17a2df5ce` |
| `experiments/manifests/phase3b2_model_input_manifest.json` | `68edd4ef4f1e8917c8e407f6c801b0250bc415335dbefa0063a3eb0679e0c8fd` |
| `experiments/manifests/phase5b_p1_6a_tcn_authorised_fit_plan.json` | `4dba557abc74f1e277de0af92d2df68a6ff59ccf01c2d974c35e6c93fa48c78e` |

## 8. Scientific run state after the failed launch

Run root **exists**:

`experiments/deep/phase5b_tcn/phase5b_deep_temporal_v1_1_compute_amendment/run_1e686ddb6cd861d97591`

| State | Count |
|---|---:|
| COMPLETE | 0 |
| RUNNING | 0 |
| INTERRUPTED | 0 |
| FAILED | 0 |
| PENDING | 91 |

The preparation failure is a **run-level failure record**, not a failed scientific fit. SQLite and the saved snapshot agree: total fit attempts, started-fit rows, checkpoint/result rows and fit elapsed time are all zero. `active_session=null`. Only **9.514957899984438 seconds** of `SCIENTIFIC_DEVELOPMENT_INPUT_PREPARATION` are charged. Historical P1 TCN/GRU smoke fits remain historical engineering evidence and are not counted as scientific fits.

Seven files are present: preparation failure JSON, SQLite ledger, ledger snapshot, one-line runner log, frozen fit-plan copy, run manifest and scientific run identity. The `checkpoints/.partial` directory exists and is empty. Checkpoints, family locks, metrics and summaries contain no scientific outputs. Run creation was 2026-09-14 15:22:48 UTC, with preparation failure/closure around 15:22:58 UTC.

The parent `.locks/run_1e686ddb6cd861d97591.process.lock` marker persists as one byte. It contains no PID. The initial process inventory contained no Python/Pythonw process; together with the null ledger session and the lease release code this provides no evidence of an active scientific runner. Marker existence alone does not mean an OS lock is held. No OS-lock acquisition/probe or cleanup was performed.

SQLite was inspected directly with `mode=ro&immutable=1` after confirming no WAL file existed. No runner/ledger constructors, recovery routines or resume helpers were invoked. All partial state is preserved. A repeated read-only final inspection again found 91 PENDING and zero other fit states.

## 9. Minimum scientifically defensible correction — proposal only

1. Preserve the original full-period manifests, comparison hashes, failed-run directory and the **Dec 2 exclusive loader cap**. Extending data access to December 31 merely to satisfy a hash is not the proposed solution.
2. Create a **versioned bounded-population identity contract** for the already authorised issue range and its required context/targets. Explicitly declare timestamp bounds, per-horizon row counts, ordered hash-column lists, comparison/sequence region ordering, timezone/dtype normalisation, missing-target rules, hashing/runtime version and source evidence.
3. Derive and independently verify that proposed contract using the preserved P1 development snapshot, recorded 54 stage hashes and retained FG0 lineage. This task has established exact P1 history/population continuity and 18 outer count/key checks. Before adopting a correction, also rerun the existing read-only retained FG0 target-identity checks under the same bounded protocol. Do not populate expected values simply by accepting whatever the current loader emits.
4. Compare the bounded population only with bounded anchors. For target identity use the explicitly specified **KEYS + target** convention consistently. The old whole-period hash remains a separate lineage reference rather than the runtime equality operand.
5. Explicitly version/rebind the reviewed executor and execution contract. Executor code is hash-bound; corrected code cannot silently resume under the old identity. Preserve this zero-fit failed run and its recorded preparation time; a later authorised successor must record its relationship and account for that time according to the unchanged global budget. The exact successor-run/resume handling requires an explicit governed correction, not deletion or rewriting here.

This is a construction/integrity correction; it does not require changing scientific folds, targets, features, candidate, epochs, seeds or fit allocation. None of these proposed changes was implemented. The newly added standalone script is diagnostic only and does not change the scientific executor or its guard.

## 10. Dry-run gap and required improvement — proposal only

`build_preflight_report()` (`scientific.py:542–664`) checks metadata boundaries, frozen plan, environment, disk, budget and run state. Its docstring explicitly says no observational data; `data_boundaries=True` and `holdout_guard_configured=True` do not validate actual population identity. `dry_run_safe` therefore can be true while `prepare()` will fail before fitting. P1.6B0 tests used mocked launch preparation, and P1's successful check used a correctly filtered reference rather than this new whole-period comparison.

Proposed change: extract a **single read-only bounded input certification function**, shared by dry-run and launch. It must install the holdout guard before data imports, enforce the exact same exclusive cutoff, construct the same rows and execute the same bounded row/target/stage/retained-reference identity checks. It must return aggregate evidence without importing model/training code, creating a scientific run root, opening a writable ledger, acquiring a run lease, staging a checkpoint or emitting scores.

Dry-run must report an explicit `development_population_identity` PASS/FAIL gate with expected/actual hashes, schema and bounds. A mismatch must make readiness false and the CLI exit unsuccessfully. Metadata-only operation, if retained separately, must clearly say population identity is unchecked and must not claim scientific readiness. Launch must revalidate the same identity against current inputs before creating scientific state; a previously saved PASS is insufficient if inputs or code changed.

Future validation must include adversarial cases for wrong population end, target-column definition, one changed target, row reorder, dropped/extra row, timezone/index normalisation, over-cap request and a tampered bounded contract. Both CLI paths must reject identically, with no scientific state creation and no model fit. With the present uncorrected operands, the shared check must reproduce this failure; only a reviewed successor contract may legitimately make it pass.

## 11. Validation, deliverables and preserved boundaries

Completed checks:

- Aggregate-only bounded diagnostic: all three original hash comparisons reproduce failure; exact P1 CSV/history/mask identity passes; 54 stage and 18 outer count/key checks pass.
- Negative guard diagnostics: over-cap request and direct unbounded PM2.5-container open rejected before open. No prohibited payload was read by these tests.
- `.venv-neural\Scripts\python.exe -m pytest -q tests/test_phase5b_data.py -p no:cacheprovider`, with `PYTHONPATH=src;scripts` and `PYTEST_PLUGINS=phase5b_holdout_guard`: **22 passed in 1.72 seconds**. These use synthetic observations/metadata, including synthetic scaler checks, and run no scientific neural fits.
- Scoped Ruff lint, format check and diagnostic syntax parsing: **PASS**. Initial lint requested an explicit strict zip and formatting; only the new diagnostic script was adjusted.
- Final JSON/schema/hash transcription, scoped Git whitespace and protected-path checks are recorded in `PROGRESS.md`.

Deliverables are this report, the aggregate JSON and the standalone read-only diagnostic script. Additive entries in `PROGRESS.md`, `DECISIONS.md` and `KNOWN_LIMITATIONS.md` record the blocking defect and proposed next step. Frozen code/configuration/data/models/manifests/results and historical phase reports are unchanged. No training, scientific resume, outer scoring, final-holdout access, commit or push occurred.

Final holdout status: **sealed for scientific evaluation with a recorded byte-level access incident**. No new final-holdout read, hash, score or semantic inspection occurred during this reconciliation. Phase 6 remains unauthorised.

## 12. Decision table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Classify as BENIGN CONTRACT-CONSTRUCTION BUG | Different population intervals and target hash columns; exact bounded P1 continuity | Attribute failure to speculative data drift/timezone change | Guard still blocks legitimate scientific execution | Separate reviewed correction required |
| Preserve frozen whole-period hashes and failed state | Hashes describe a different, valid historical population; zero fit attempts | Overwrite expected hashes or delete the run | Lost provenance or unaudited identity change | Propose a versioned bounded contract and execution successor |
| Require real identity certification during dry-run | Current metadata PASS did not exercise failing preparation | Let another launch discover the first mismatch | Another pre-fit failure and misleading readiness | One shared read-only bounded certification path |

P1.6B1 POPULATION HASH CAUSE IDENTIFIED
