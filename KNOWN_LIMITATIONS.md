# Known Limitations

Last updated: 2026-09-30.

## Current v0.9.3 editorial and institutional-format boundary (2026-09-30)

- v0.9.3 is the local current human working draft; v0.9.2 is the unchanged
  previous committed baseline. Earlier dated draft-status descriptions below
  retain their historical context and are superseded by this registration.
- The saved draft has 19 pages. Microsoft Word counts 14,372 overall words
  and 12,918 in chapters I-XIII; the institutional inclusion rule is unknown,
  so final word-limit compliance is pending and no exclusions are assumed.
- Conventional Harvard author-date citations are consistently implemented.
  Exact institutional punctuation/access-date formatting remains pending.
  Three original references remain uncited after controlled replacements;
  they were retained to honour source preservation, not given invented claims.
- Student ID, supervisor name, institution wording and final submission date
  remain the four existing cover placeholders by explicit user instruction.
  Canvas template, declaration wording, official page/typography requirements
  and submission deadline are unconfirmed. The inherited geometry is A4 despite
  the historical `_A5` filename suffix; no unsupported format change was made.
- Source-access qualifications in the full revision package are preserved in
  the integration report; this integration did not conduct a new full-paper
  audit, plagiarism-software assessment or formal accessibility certification.
- No optional G4 cuts, scientific execution or new holdout access occurred.
  The working draft is not a final-submission sign-off; v1.0 remains reserved.

## Current consolidated status boundary (2026-09-20)

- TCN `tcn_01` and GRU `gru_01` completed their matched development
  evaluations. Both beat persistence but underperform `FG0_PM25` at every
  horizon, so neither replaces FG0 and no further neural tuning is authorised.
- The matched 2017-2024 weather development experiments completed and found a
  small incremental wind gain. Final-period weather update provenance remains
  unresolved, so no weather-enhanced final evaluation was performed.
- The final scientific holdout was evaluated exactly once under
  `phase6a_fg0_pm25_final_evaluation_v1` and the release was validated. No
  second scientific evaluation, rerun, retuning, refit or score-changing
  mutation is authorised.
- D3A completed host-side edge/runtime feasibility evidence. Physical SBC,
  Raspberry-Pi or ESP32 execution remains optional and was not performed.
- Phase 7D completed the authoritative local Streamlit plus localhost
  Mosquitto/MQTT demonstration path. Public hosting and physical hardware remain
  optional and unexecuted.

## Phase 7D demo and deployment-closure limitations (2026-09-19)

- Phase 7D is a localhost demonstration closure, not a production, 24/7 or
  official public-warning service. No public site was deployed.
- MQTT duplicate suppression is in-memory for one subscriber process. QoS 1
  duplicates are ignored when semantically identical and conflicting duplicates
  are rejected, but durable cross-process state and out-of-order recovery remain
  future D4 work.
- The elevated cue is a display-only strict comparison against 55 µg/m³. No
  supported operational rapid-rise threshold or confidence model exists, so
  those fields remain explicitly unavailable rather than inferred.
- Live mode still depends on the official source and a complete contiguous
  168-hour history. There is no persistent offline cache or third-party source.
- The real MQTT smoke covers one controlled localhost run. Its latency is not a
  general network, broker or production reliability guarantee.
- A future public showcase needs a host-specific startup/source-rate/failure
  smoke and secret storage if an API key is used. The scientific release
  directory need not and should not be exposed merely to run the live demo.
- ESP32/Raspberry-Pi-class hardware remains optional. No hardware execution,
  purchase or physical-terminal evidence is claimed by Phase 7D.

## Phase 7C operational deployment-refit limitations (2026-09-19)

- `fg0_pm25_deployment_refit_v1` is an operational pack, not the fitted model
  used for `phase6a_fg0_pm25_final_evaluation_v1`. Its use of observations that
  were formerly in the final holdout is legitimate only because scientific
  evaluation had already closed; those observations cannot now provide an
  independent post-refit accuracy estimate.
- Live/current remains FG0 PM2.5-history-only point forecasting. No weather,
  `FG_WIND` residual bands, TCN/GRU, calibrated post-refit uncertainty or
  warning model is attached.
- The refit maximises the available labelled population per horizon, so its
  final issue times differ (23:00, 21:00 and 18:00 SGT on 2026-05-31) while all
  maximum target times are 2026-06-01 00:00 SGT.
- Official-source errors and incomplete/gapped 168-hour history still fail
  closed. Persistent offline cache and third-party fallback remain unimplemented.
- The 90-minute stale limit remains a provisional operational default. Trend
  cues remain deterministic presentation logic, not a health, causal or
  official-alert statement.
- Historical replay deliberately remains on the fold-06 strict-replay pack;
  replay and live predictions may differ because their fitted artefacts serve
  different evidence roles.

## Phase 7B Streamlit live/current limitations (2026-09-19)

- At Phase 7B completion, the live UI used the verified
  `strict_replay_fg0_fold06_model_pack_v1` development-fold model pack. Phase
  7C later superseded the live/current identity with
  `fg0_pm25_deployment_refit_v1`; historical replay remains on the fold-06 pack.
- The configured 90-minute stale threshold remains a
  `PROVISIONAL_OPERATIONAL_DEFAULT`, not a supervisor-approved product limit.
- The live view fails closed on official-source or runtime errors. There is no
  third-party fallback, persistent cache, offline recovery or automatic source
  switching, so no cards are available during a failed refresh.
- Live mode provides FG0 point forecasts only. Development-stage `FG_WIND`
  residual bands are not transferred, and no unsupported interval is shown.
- Rising/stable/falling is the only live risk cue. It is deterministic
  presentation logic, not a warning, health classification, official threshold
  or causal statement.
- The five overview cards are optimised for a wide dashboard; Streamlit stacks
  or compresses them on narrow viewports, while the region-detail view remains
  the readable single-region fallback.

## Phase 7A live/current runtime limitations (2026-09-19)

- At Phase 7A completion, the operational runtime used the verified
  `strict_replay_fg0_fold06_model_pack_v1` development-fold model pack. Phase
  7C later switched live/current to `fg0_pm25_deployment_refit_v1`; neither pack
  is the immutable final scientific model artefact set.
- The 90-minute stale threshold is a
  `PROVISIONAL_OPERATIONAL_DEFAULT`. The frozen qualitative stale-anchor policy
  does not establish a supervisor-approved product threshold.
- No third-party fallback, persistent cache, offline recovery or automatic
  source switching is implemented. Official API failure fails closed.
- The exact FG0 input needs 168 contiguous hourly observations for all five
  regions. Any gap blocks inference; values are not filled or synthesized.
- The documented date-based API route needs multiple paced calls to assemble
  the history and remains subject to public-source availability and rate limits.
- The live source-aware result is consumed by the Phase 7B Streamlit mode; its
  source/runtime limitations remain unchanged.
- Live predictions remain experimental project forecasts, not official NEA
  forecasts or validated high-PM2.5 warnings. Known rare-event and rapid-rise
  weaknesses remain.

## Phase 6C final-evaluation limitations (2026-09-18)

This section controls current Phase 6 status. Older dated sections below retain
their pre-release context but do not override the completed one-time evaluation
or authorise another access.

- The final holdout was accessed once under the frozen Phase 6A protocol and
  scientific evaluation is complete. A second scientific evaluation, retuning,
  refitting, score alteration, threshold/event redefinition, route change or
  weather/neural substitution is not authorised.
- The prior byte-level procedural access incident remains historical
  provenance. The valid one-time evaluation does not erase it or justify a
  zero-byte-access claim.
- Final FG0 MAE is worse than the frozen six-fold development reference by
  3.6083734027840975%, 5.225387788384699% and 4.1508594056734935% at 1 h,
  3 h and 6 h. This is compatible with development selection optimism or
  temporal change and cannot be answered with post-score tuning.
- FG0 still improves on matched persistence at all horizons and in all five
  regions, but Central has the highest regional MAE/RMSE at every horizon.
  Regional differences are descriptive and do not authorise a fallback model.
- Fixed `target_pm25_ugm3 > 55` support is only 20 rows per horizon, with zero
  recall at every horizon. Precision and F1 are undefined where no positive
  prediction occurs. FG0 is not a validated high-PM2.5 warning model.
- Elevated/extreme targets and rapid rises are strongly underpredicted. Rapid
  falls are systematically overpredicted. Near-zero aggregate bias must not be
  used to conceal these conditional errors.
- The final route is PM2.5-only. Development-stage FG_WIND, SHAP, residual-band,
  TCN and GRU evidence cannot be transferred to the final FG0 release without
  explicit scope labels.
- Report v0.9.2 is the committed current human dissertation baseline, not the
  final submitted dissertation. Report v0.9 is the unchanged historical
  editorial predecessor. Report v0.8 is the unchanged historical
  full-system pre-editorial reference; v0.7 is the unchanged historical final-
  science reference from before Phase 7 engineering integration. Student and
  supervisor details, the official Canvas template and word-limit
  interpretation, the submission date, video and viva materials remain pending.
  Version v1.0 is reserved. The operational refit remains a separately
  identified non-scientific artefact and does not create a new holdout score.

## Phase 6B2 amendment-aware preflight limits (2026-09-18)

- `READY` means the no-access gate is ready for a separate deliberate one-time
  scientific authorisation. The dry-run does not itself authorise execution,
  fit a model or release a score.
- Disk and RAM readiness are point-in-time observations. The fail-closed output
  directory, staging directory and execution-lock checks must still pass when
  the one-time command is deliberately run.
- The historical v1 config remains preserved evidence, but its execution token
  asserting supervisor confirmation is retired and rejected. Current execution
  requires the exact Phase 6B2 token bound to both Phase 6A and Phase 6B1.
- Publication recovery remains valid only for an already complete, hash-verified
  staging directory created by the same amendment-aware execution. It cannot
  fit, predict, rescore or repair an incomplete scientific run.
- At this pre-release milestone no final-holdout result had been viewed and the
  one-time scientific evaluation had not yet run. It later ran exactly once;
  no second evaluation is authorised, and the earlier byte-level incident
  remains recorded.

## Phase 6B1 supervisor-unavailable contingency limits (2026-09-18)

- The supervisor is currently unavailable, but the supplied evidence does not
  record the reason or a return date. The project must continue reasonable
  contact attempts and must not imply approval. If an explicit controlling
  university rule later requires approval, execution fails closed.
- Supervisor acknowledgement of the PM2.5-only FG0 route is now preferred and
  documented if available, not a methodological blocker. Separate explicit
  one-time execution authorisation and a fresh no-holdout-access preflight
  remain required.
- The historical Phase 6B execution acknowledgement text asserts supervisor
  confirmation and must not be used. A narrow amendment-aware successor guard
  must be preflighted before execution. This is a technical/governance
  reconciliation only and cannot alter the scientific protocol.
- Stale-live-input handling and risk-cue depth remain downstream operational
  questions. Hardware and Vision remain optional. None can change final
  scientific scores.
- At this pre-release milestone no final-holdout result had been viewed and the
  one-time scientific evaluation had not yet run. The amendment was frozen
  before score release; the later completed evaluation and any later supervisor
  feedback cannot be used to alter the released score.

## Phase 6A frozen-strategy limitations (2026-09-17)

- At the Phase 6A freeze, `FG0_PM25` was selected from development evidence and
  had not yet been fitted or scored under the final protocol. The protocol was
  later executed exactly once; the immutable Phase 6 release now controls
  final-performance claims.
- The final route intentionally omits weather because final-period issue-time
  provenance remains unresolved. This preserves evaluability but does not
  negate the small development-stage `FG_WIND` gain.
- The frozen p03 configuration was selected consistently on development folds;
  development selection optimism remains possible. Phase 6 cannot retune or
  choose a different model after score release.
- Existing empirical residual bands are FG_WIND development evidence and must
  not be attached to FG0 final forecasts. They are descriptive, not formal
  conformal/probabilistic guarantees, and conditional coverage is poor during
  rapid rises and extreme conditions. No new FG0 interval method was created.
- The preferred stale policy permits an explicitly stale forecast anchored to
  the last valid observation without forward-filling unseen hours. Supervisor
  confirmation remains outstanding, and a broader product-level elapsed-age
  threshold is not frozen.
- Lightweight trend/elevated/caution cues are not a warning system. Fixed-55
  event support is rare and recall is weak; no official alert or medical-advice
  claim is permitted.
- North has no observed local-wind support, Central is mapping-sensitive and
  stronger South/East/West wind support remains interpretation evidence only.
  No region-specific weather substitution is required by the FG0 final route.
- A later deployment/demo refit may differ from the scientific model and must
  be separately labelled. It cannot retroactively change final scientific
  evaluation claims.
- Phase 6A itself made no new final-period access and retained the recorded
  byte-level incident. The frozen protocol was later executed exactly once and
  no further scientific evaluation is authorised.

## Phase 5B closed learned-temporal evidence limits (2026-09-17)

- GRU `gru_01` underperforms frozen `FG0_PM25` by 7.8748%, 11.5410% and
  11.9182% MAE at 1h, 3h and 6h; its RMSE is 8.5221%, 11.4922% and 11.8384%
  higher. TCN also underperforms FG0 at every horizon. These are development
  results on the corrected six-fold population, not final-holdout evidence or
  a general claim that neural sequence models are unsuitable for PM2.5.
- The bounded resource protocol evaluates one architecture per family, three
  fixed seeds and a 30-epoch ceiling. This supports the preregistered comparison
  but not an exhaustive neural search. The boundary cannot be expanded after
  outer results; no further neural tuning or family is authorised.
- Neural seeds share the same forecast targets and are not independent
  observations. Macro RMSE is the mean of five regional RMSE values, not pooled
  row RMSE. Summary support is mean per-cell support, not 18 independent copies
  of the development population.
- Recomputing authoritative metrics from the serialized prediction CSVs has a
  maximum `2.38e-08` difference because metrics were calculated from in-memory
  predictions before CSV float serialization. Checkpoint hashes, per-cell
  result hashes, aggregate/cell row unions and summary recomputation pass; this
  bounded numerical difference is not an identity or population mismatch.
- At Phase 5B closure, `FG0_PM25` became the PM2.5-only development
  candidate/default. Phase 6A subsequently froze it as the primary final
  scientific route, and the one-time Phase 6 evaluation later confirmed
  positive skill versus persistence. This does not make it a warning model or
  approve a weather route. The weather-enhanced final route remains
  provenance-blocked.
- Phase 5B closure made no final-period access. The final scientific evaluation
  occurred later exactly once under the frozen Phase 6A protocol.

## Phase 5B GRU live-start condition (2026-09-16)

> Historical pre-run limitation. The completed-run limitations above supersede
> it for current status; this section remains as execution provenance.

- The predeclared GRU contract, matched population and hardened execution path
  are prepared, but the final live dry-run recorded only 1,022,012,618 bytes of
  free GPU memory. This is below the conservative 6 GiB scientific-start floor,
  so that pre-run host state was not safe for launch. This was a transient
  resource condition, not a modelling result or reason to modify the GRU plan.
- At this historical pre-run gate, the GRU ledger, run root and outer metrics
  did not yet exist. The later authorised GRU run completed all 91 fits and the
  matched comparison closed without replacing FG0.
- The 11.399307110549 h GRU allocation and 23.778583168688 h projected Phase 5B
  total are estimates rather than guarantees. The 12 GiB process RSS, per-fit,
  disk and 48 h global guards remain active throughout any future run.
- The later launch required and passed its governed start conditions. The
  completed GRU evidence does not authorise another launch, neural tuning or a
  second final scientific evaluation.

## Phase 5B TCN methodological limitations and resolved engineering incidents (2026-09-16)

### Methodological limitations

- TCN underperforms frozen `FG0_PM25` by 6.8968%, 8.7803% and 8.6148% MAE at
  1h, 3h and 6h. At the TCN-only milestone this was not a conclusion about the
  then-pending GRU baseline; the current Phase 5B closure above supersedes that
  historical qualification.
- The amended neural protocol uses one architecture per family and a 30-epoch
  ceiling because of the frozen 48-hour compute budget. This bounded search may
  constrain neural optimisation, but the constraint was predeclared and no
  post-hoc expansion is authorised after outer evaluation.
- The three seeds repeat the same forecast targets and do not create independent
  observations. Macro RMSE is the mean of regional RMSE values, not a pooled-row
  RMSE. At this TCN-only milestone the final route was still unfrozen; the later
  GRU closure and Phase 6A Strategy Freeze resolved it to `FG0_PM25`.

### Resolved engineering incidents

- The initial bounded-population contract construction bug was corrected by a
  versioned keyed-target contract before successful scientific fitting.
- The Windows RSS ctypes monitor leak was corrected while retaining the 12 GiB
  guard and scientific allocation.
- The Windows metric-publication failure was recovered from a checksum-valid
  partial with no retraining.
- The deterministic-inference/TF32 aggregation mismatch was resolved by
  restoring the frozen numerical settings and preserving the failed attempt.
- These incidents did not alter scientific data, checkpoints, fit allocation or
  final model scores. Recovery retrained no scientific fit.

## Phase 5B-P1.6B5 completed TCN development evidence (2026-09-16)

- Current successor has 91 COMPLETE fits and complete validated aggregation.
  Earlier B4 root-absent/readiness entries below describe their historical time;
  B5 itself performed no training. GRU and the whole Phase 5B programme are not
  declared complete by this TCN-only result.
- TCN improves on persistence but has higher MAE/RMSE than frozen FG0 at all
  three horizons. Results cover development folds only, not final-holdout
  performance, statistical significance, deployment readiness or GRU accuracy.
  Three seeds repeat target observations and are not independent new samples.
- The original WinError 5 handle owner remains unknown. Controlled child-handle
  delete-sharing denial reproduces the error, but no evidence identifies the
  historical process, antivirus or indexer. Publication subsequently succeeded.
- Fresh-process inference defaults differ from the frozen training process.
  Deterministic settings and disabled TF32 must be restored before inference.
  The first default-profile recovery's 37 cells and failed repeat are preserved
  as excluded failed-attempt evidence, not released scientific results.
- Macro RMSE averages regional RMSEs; it is not pooled-row RMSE. Summary n is
  mean per-cell support, not total independent observations. Frozen repeat
  inference is excluded from the primary 54-cell accuracy aggregation.
- The original training ledger is immutable; aggregation cost is tracked in a
  separate sidecar. Projected global cost and reserved GRU time remain estimates,
  not guarantees. The 12 GiB RSS ceiling and all scientific allocations remain.
- No final-period access occurred during this milestone. The one-time final
  scientific evaluation happened later under Phase 6A. Full evidence:
  reports/phase5b_p1_6b5_windows_metrics_publication_recovery.md.

## Phase 5B-P1.6B4 readiness limits (2026-09-16)

- The Windows monitor leak is fixed and regression-tested, but no scientific
  training was resumed to measure a corrected full-run RSS curve. B3's historical
  approximately 9.9 GiB monitor contribution remains an extrapolation; the 12 GiB
  guard remains active and fail-closed on Windows measurement failure.
- Successor `run_ceffc178f5554b5bf5b4` has passed its no-training preflight. Its
  57 inherited completions are attested, not yet materialised in a real successor
  ledger; the real run root remains absent. Future continuation requires explicit
  authorisation and fresh live gates; partial fits restart rather than restore
  optimiser state. All inherited original checkpoint bytes/provenance survive.
- The 11.715775877 h remaining-TCN and 31.796195287 h global projections preserve
  the conservative 1.25 factor, 1.5 h fixed overhead and GRU reservation. They are
  runtime estimates, not guarantees of later fold speed or peak memory.
- New successor compatibility code is covered by checkpoint tampering and
  synthetic resume/abrupt-WAL tests, not by an unauthorised scientific continuation.
  Failed integrity, source, population, environment, budget or disk gates block.
- No final-period read, hash or score occurred during this milestone. The
  one-time final scientific evaluation happened later under Phase 6A.

Last updated: 2026-09-17.

## Phase 5B-P1.6B3 monitor leak and interrupted run (2026-09-15)

- Current run now has 57 completed fits, one interrupted and 33 pending; the
  older B2 no-training/root-absent entries below describe their historical
  inspection time. No training was performed by this B3 diagnostic.
- Windows `current_rss_bytes()` dynamically creates cached ctypes types on
  every check, causing experimentally confirmed unbounded retention. Keep
  resume stopped pending a separately authorised monitoring-only correction.
- Existing heartbeats omit numeric RSS; exact per-fit RSS, crossing bytes,
  original peak and any coincident transient cannot be recovered. The
  report's probe-scaled retention is an estimate, not measured run RSS.
- All 57 completed checkpoint bundles validate and remain preserved. Current
  code is structurally resumable, but still leaks. Corrected-code same-run
  continuation requires explicit compatibility versioning; ordinary executor
  source changes invalidate the pinned code/run/runtime identity.
- No scientific plan/configuration/architecture or RSS threshold changed, and
  no final-period access occurred during this milestone. The one-time final
  scientific evaluation happened later under Phase 6A. Evidence is in
  `reports/phase5b_p1_6b3_rss_resource_diagnostic.md` and its diagnostic JSON.

## Phase 5B-P1.6B2 corrected population readiness (2026-09-15)

- The B1 construction defect and metadata-only preflight gap are corrected
  for the new versioned B2 executor. The B1 entry below remains historical
  evidence of the pre-correction state; its old dry-run description does not
  describe B2. Frozen whole-period evidence has not been redefined.
- Current population certification passes bounded history/masks/keys/targets,
  all 54 P1 stages and 18 retained FG0 key/target cells. This does not certify
  unread suffixes or create scientific performance evidence. No scientific
  fit or score release has occurred; there is no trained B2 checkpoint.
- The new run root remains absent. The old failed run remains evidence with
  91 pending fits and zero attempts and cannot be resumed by corrected code.
  Its 9.514957899984438 seconds are retained in budget accounting. The fixed
  40.241531-hour plan remains unchanged; with prior cost the live conservative
  projection is 40.244174 hours, with 7.755826 hours of margin.
- Readiness was conditional on unchanged inputs/runtime/code and live resource
  gates for the later authorised launch. This milestone authorised no training
  and performed no final-period access. The one-time final scientific
  evaluation happened later under Phase 6A; full-container audits remain
  prohibited.
- Evidence: `reports/phase5b_p1_6b2_population_contract_correction.md` and
  `reports/tables/phase5b_p1_6b2_corrected_preflight.json`.

## Phase 5B-P1.6B1 population integrity limitation (2026-09-15)

- The scientific launch is blocked before its first fit by an established
  contract-construction bug: bounded rows through December 2 are compared with
  whole-period hashes through December 31, and launch hashes target-only where
  the frozen target checksum includes row keys. No correction was applied.
- Current dry-run checks metadata/environment but does not execute this
  population check. Its earlier readiness result is insufficient evidence for
  a new launch. A shared read-only bounded identity gate is proposed.
- The bounded development history exactly reproduces the P1 snapshot and all
  54 stage/18 outer count-key checks. This does not certify unread source
  suffixes or recover dtype metadata absent from the historical full-period
  manifest. No full-container checksum is permitted to close those limits.
- The failed run root exists with 91 pending fits, zero attempts, no active
  ledger session and 9.514957899984438 seconds of charged preparation time.
  Its files and empty partial directory must be preserved. A corrected executor
  requires explicit versioned provenance and run/time-accounting treatment;
  same-identity resume cannot silently accept changed code.
- See `reports/phase5b_p1_6b1_population_hash_reconciliation.md`. No scientific
  fit or final-period access occurred during that reconciliation. The one-time
  final scientific evaluation happened later under Phase 6A.

## Phase 5B-P1.6B0 executor limitations (2026-09-07)

- P1.6B0 validates integration with metadata, synthetic ledgers and mocks. It
  does not validate sustained CUDA thermals, complete-population preparation
  time or full scientific convergence. Those remain runtime observations.
- Resume remains fit-boundary rather than intra-fit: an interrupted fit starts
  fresh under the same ID and retains prior elapsed charges. A hard loss can
  lose at most the current fit state and the interval since its last heartbeat.
- The environment binding intentionally requires the exact P1.6A package
  inventory as well as Python/PyTorch/CUDA/GPU identity. Even a seemingly
  harmless package drift blocks same-run resume pending explicit governance.
- The 28.842224h TCN and 40.241531h global values remain conservative planning
  projections, not guaranteed runtime bounds. The executor stops cleanly on a
  material projected overrun and does not consume the GRU reservation.
- The scientific run root is deterministic. A damaged or unrelated directory
  at that exact path blocks both silent overwrite and a new launch; it requires
  explicit adjudication rather than an improvised run ID.
- Outer evaluation is resumable at atomic per-fit output boundaries but does
  not resume within one inference cell. An evaluation failure does not erase
  the already complete 91-fit ledger or family lock.
- Live VRAM, disk, budget and run state can change after this implementation
  check. A fresh `dry-run` is required immediately before manual launch.
- No final-period access occurred during this milestone. The one-time final
  scientific evaluation happened later under Phase 6A.

## Phase 5B-P1.6A orchestration limitations (2026-09-07)

- P1.6A establishes fit-boundary restart, not intra-fit model/optimizer-state
  resume. An interrupted fit is quarantined and retrained from fresh state
  under the same deterministic fit ID; prior elapsed time remains charged.
  A hard process loss can leave at most the current fit incomplete and lose up
  to the five-second persisted-heartbeat interval from global accounting.
- The development proof used three deterministic no-model/no-data JSON jobs.
  It validates orchestration, durable completion and checkpoint corruption
  handling, but not sustained CUDA thermals, scientific input loading,
  full-fold training throughput or scientific prediction reproducibility.
- The 28.842224h TCN and 40.241531h global projections remain conservative
  extrapolations from the two-epoch P1 smoke evidence, not measured upper
  bounds. The runner re-estimates from completed-fit elapsed time and must stop
  on a material projected overrun; successful completion is not guaranteed.
- The disk snapshot is point-in-time: 86.454 GiB free on `D:\` versus a 10 GiB
  start requirement. P1.6B must repeat the check. The 5 GiB new-run ceiling is
  a policy cap, while the 78.656 MiB typical estimate is not a guaranteed upper
  bound for logs or diagnostics.
- Scientific execution is deliberately unavailable from the P1.6A CLI and
  blocked by default in the orchestrator. A separately authorised P1.6B task
  must supply the scientific fit executor, enable that boundary explicitly,
  and use a fresh versioned run directory. P1.6A did not train or score.
- Full runtime provenance matching is intentionally strict. A package,
  interpreter or platform difference blocks in-place resume and requires an
  explicit new-run decision; it cannot be silently treated as equivalent.
- No final-period access occurred during this milestone. The one-time final
  scientific evaluation happened later under Phase 6A.

## Phase 5B-P1.5 compute-amendment limitations (2026-09-06)

- Current schedule is `phase5b_deep_temporal_v1_1_compute_amendment`: one
  measured architecture per family, 30 epochs maximum, 91 fits per family.
  Earlier P0/P1 schedule statements below remain dated historical evidence.
- The 40.241531h projection includes a 25% variable allowance and 2h fixed
  overhead allowance, with 7.758469h headroom. It extrapolates two-epoch P1
  diagnostics; full-fold throughput, thermal stability, input/scaler and
  checkpoint/loading overhead are not measured upper bounds. Hard runtime
  accounting and stop guards remain necessary; completion is not guaranteed.
- Singleton architectures eliminate architecture-ranking evidence. A 30-epoch
  cap may truncate optimisation. Results can assess only these constrained
  pipelines; a weak result cannot establish that all TCN/GRU designs lose.
  The inner 90-day singleton score cannot adapt the frozen training schedule.
- P1 still loads the historical config and accepts up to 60 epochs; its smoke
  CLI is not a scientific scheduler. P1.6 must explicitly integrate and test
  the successor, strict fit/epoch/resource limits and family score-release
  barrier before scientific training. P1.5 changes no training implementation.
- All folds/horizons/outer seeds, leakage controls and exact promotion rules
  remained unchanged. No final-period access occurred during this milestone;
  the one-time final scientific evaluation happened later under Phase 6A.

## Phase 5B-P1 implementation limitations (2026-09-06)

- The sequence, TCN, GRU, training and checkpoint implementation passed focused
  tests and one bounded two-epoch CUDA smoke fit per smallest configuration.
  These runs are implementation diagnostics only; they do not supply forecast
  evidence or support architecture selection.
- Only `tcn_01` and `gru_01` were timed on 10,240 training rows at horizon 1.
  The width-64 TCN and width-128 GRU configurations, other horizons, larger
  folds, early-stopping behavior and sustained thermals were not measured.
- Linear largest-fold 60-epoch estimates are 78.36 hours for 163 `tcn_01` fits
  and 31.24 hours for 163 `gru_01` fits. They exclude validation, I/O, input
  construction and thermal effects and are not measured upper bounds. The TCN
  estimate exceeds the frozen 48-hour total ceiling, so full execution remains
  resource-conditional.
- Exact repeated and checkpoint-reloaded inference was observed on this host.
  Bitwise training reproducibility across hosts, drivers or PyTorch releases
  was not established. GPU utilisation percentage was not sampled; process
  RSS is whole-process peak rather than incremental model memory.
- No final-period access occurred in P1. The one-time final scientific
  evaluation happened later under Phase 6A.

## Phase 5B-P0 protocol limitations (2026-09-05)

- The deep temporal protocol is frozen with verdict
  `PHASE 5B PROTOCOL CONDITIONALLY READY`; TCN/GRU training had not begun at
  that milestone. Both families later completed their governed 91-fit
  development evaluations and neither replaced FG0.
  PyTorch is absent from the current project environment. Isolated dependency
  pinning, throughput/resource feasibility, synthetic leakage/causality tests,
  scaler provenance and exact reference-row/prediction verification remain
  pre-training requirements under a separately authorised Phase 5B-P1 task.
- The primary population is the six nested 2017-2024 common-period folds,
  not the older eight-fold Phase 3 population or final holdout. Prior
  development use still permits project-level selection optimism despite
  properly isolated per-fold inner selection.
- The joint 168h sequence has the same modality/cutoff/history envelope as
  FG0 but retains hourly detail absent from its engineered summaries. Results
  will compare representation plus model; they cannot isolate architecture
  alone. Inner-training lag correlations support retaining that envelope,
  without establishing weekly seasonality or an optimal sequence length.
- Training-only mean imputation and observed masks preserve target rows, but
  may learn missingness associations. They do not alter D3A's exact-history
  deployment/freshness rule. Existing FG_WIND residual bands cannot be applied
  to neural forecasts without separate calibration evidence.
- The 326-fit/48-hour total budget, RAM limits and practical-gain thresholds
  are predeclared project choices, not measured deep-model runtime or literature
  guarantees. Incomplete runs are inconclusive, and unstable deep improvement
  leaves XGBoost eligible. Host timing does not establish Raspberry Pi feasibility.
- P0 made no final-period access; at that milestone Phase 6 had not started or
  been authorised. The one-time final scientific evaluation happened later
  under Phase 6A. No frozen scientific artefact was rewritten by P0.

## Scope and Terminology Limitations

- The authoritative current title is **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**. Older titles remain inside frozen historical proposal, report and presentation artefacts solely to preserve provenance.
- The primary task is time-series regression of future regional PM2.5 concentration. Rising/falling/stable labels are trend interpretations derived from continuous forecasts, not a primary classifier.
- High-PM2.5 event metrics are secondary evaluations of regression outputs and do not create a separate classification model or operational alert system.
- Weather-enhanced results refer only to the incremental issue-time-safe weather feature group. The PM2.5-history backbone remains the principal information source.

## Data Limitations

- Phase 5A-P0.1 found no current official route that reconstructs 2025-2026
  weather with the frozen per-record issue-time provenance. Public annual
  collections end in 2024; all five real-time schemas omit record update or
  revision timestamps; dataset-level update history does not provide an old
  response or historical-as-of value. Observation time, dataset `lastUpdatedAt`
  and HTTP retrieval time are not substitutes. Route C remains a separately
  authorised development-only bridge proposal and cannot by itself recreate
  final-period provenance.

- Historical PM2.5 values are official regional public observations, not raw sensor signals.
- Historical PM2.5 CSV columns are displayed as text on data.gov.sg and require numeric parsing checks.
- Weather observations are station-level, while PM2.5 target values are five-region aggregates.
- Weather station observations can have gaps, later corrections and local siting effects according to data.gov.sg pages.
- The official annual weather collections currently verified cover only part of 2016 through 2024. The clean common candidate period is 2017-2024, retaining about 71.64% of PM2.5 development hours and fully supporting six of eight existing rolling folds; folds 7-8 require a separate reproducible 2025 route.
- Phase 3.2 originally enumerated 45 official annual weather files (including partial 2016) at approximately 48.69 GiB and 285,808,679 records without downloading them; Phase 3.3A has now resolved archive QC for the approved 2017-2024 subset only.
- Phase 3.3A downloaded the approved 40 files for 2017-2024 (274,052,576 records; 40.79 GiB delivered CSV). The earlier 45-file/48.69 GiB figure includes five partial-2016 datasets outside the approved acquisition window.
- All 40 delivered CSV byte sizes differ from catalogue `datasetSize`; each file nevertheless matches its frozen official datastore record count and passes schema/readability/SHA-256 validation. Catalogue size semantics remain undocumented.
- Archive QC identifies 33,307,495 missing native-cadence records between station activation/last-observation bounds, 186 conflicting duplicates, 70,380 invalid relative-humidity values, 21,376 out-of-order source rows and 4,082 negative recorded update delays. These require explicit treatment at the repeated gate; none was silently corrected or zero-filled.
- The repeated gate deterministically treats all 70,380 invalid humidity values as flagged analytical missing values, resolves all 171 conflicting station-time groups by a unique latest usable update timestamp without physical-row-order dependence, and excludes all 4,082 negative update delays from latency estimates and features. The exact cause of the negative delays remains unverified.
- Exact-complete station-hour region coverage is uneven. Minimum coverage with at least two stations is 74.7619% for temperature, 69.5072% for humidity, 72.8639% for wind speed and 73.3487% for wind direction; values below the two-station minimum remain missing. Rainfall falls below the predeclared 95% one-station coverage floor and is rejected from Phase 3.3B feature engineering.
- Sparse multi-year weather samples contained no null or invalid observed rows, but this is not an archive completeness estimate. Omitted station records, absent timestamps, source nulls, regularisation gaps and insufficient-station aggregates remain distinct categories.
- Weather timestamp interval meaning is unresolved: **TIMESTAMP SEMANTICS NOT DOCUMENTED**. Official pages document SGT/ISO 8601 and measurement intervals but not whether each label represents interval start, interval end or an instant.
- Exact weather publication delay and hour-boundary availability are unresolved: **WEATHER PUBLICATION LATENCY NOT DOCUMENTED**. W2 (observations through `t-2`) is a conservative project assumption, not an official guarantee.
- No official weather-station-to-five-region membership map or machine-readable air-quality-region polygon was found. The deterministic nearest-label-centroid fallback is approximate; 29 of 88 sampled stations are flagged as boundary-uncertain under frozen rules.
- Full-archive review contains 91 station IDs. All 29 sampled boundary flags persist and `S103` is newly exposed, producing 30 archive-scale boundary flags. `S113` has two coordinate versions, 26 station IDs have multiple name versions and 27 stations have additional metadata/manual-review flags.
- Current PM2.5 API cadence is not fully resolved because official pages state both every-15-minute and hourly update descriptions.
- LTA Traffic Speed Bands has no verified long historical archive suitable for core modelling.
- The 2026-07-10 historical PM2.5 snapshot contains three conflicting duplicate timestamps and three missing source timestamps. The auditable hourly table represents all six affected hours as missing rather than inventing or averaging values.
- One malformed source timestamp (`2016-04-04 010:00:00`) is inferred as 2016-04-04 00:00 SGT only because its two neighbouring source rows prove an hourly sequence; the correction remains explicitly flagged.
- Source timezone is interpreted as Asia/Singapore from the Singapore regional reporting context and configuration. The historical dataset page does not expose an explicit timezone field in the displayed schema.
- Historical timestamp interval semantics remain undocumented. NEA defines the value as an average over the past hour, and the final `2026-06-01 00:00` label is consistent with an hour-end interpretation for May coverage, but hour-end labelling is an explicit project assumption pending source confirmation.
- Official publication latency remains undocumented. The official real-time response exposes separate observation and update timestamps, but the reviewed documentation does not define a guaranteed delay, formally equate update time with public availability, or guarantee simultaneous regional availability. The primary exact-boundary forecast origin therefore conservatively uses observations only through `t-1`; this is an operational assumption rather than a verified latency measurement.

## Modelling Limitations

- Research Architecture v2.1 is a plan, not experimental evidence. TCN, GRU,
  visual/multimodal and graph models have not been trained or evaluated.
- TCN and GRU may add compute and tuning burden without stable development-fold
  improvement. Deep learning is not assumed to outperform the frozen XGBoost
  reference.
- Historical remote-sensing/haze imagery has not passed a feasibility gate.
  Archive overlap, timestamp semantics, publication latency, cloud contamination,
  licensing, preprocessing cost and issue-time validity remain unverified; no
  visual feature is currently authorised.
- Phase 5C is conditional on `V0 PASS`. If V0 fails, vision remains future work
  and cannot be forced into the MSc core for architectural novelty.
- The Phase 5D forecast orchestrator is planned as a deterministic policy but
  its rules, precedence, freshness thresholds and route coverage have not been
  implemented or tested. Routing cannot make an otherwise ineligible model or
  modality scientifically valid.
- The optional Phase 5E graph study may be unjustified for only five regional
  nodes and is explicitly first to be removed under scope pressure.

- The original Phase 4B moving-block implementation built blocks inside folds but pooled all candidates before sampling, so replicate-level fold issue counts were not preserved. Phase 4B-C corrects this in separate outputs; the original table remains provenance only and must not be cited as the fold-preserving result.
- The proposal-aligned fixed `>55 µg/m³` event is extremely rare in outer validation: 90/64,800 rows (`0.1389%`) at every horizon. Precision, recall, F1 and PR-AUC therefore have limited support; FG_WIND predicts no fixed-55 positives at 6h, giving undefined precision and zero recall/F1.
- `TRAINING_RELATIVE_P90_EVENT` and `TRAINING_RELATIVE_P95_EVENT` are fold/horizon-relative outer-training diagnostics, not the proposal-aligned fixed band. Their thresholds and results must not be described as official fixed-55 performance.
- `POST_HOC_FG_WIND_CONDITIONED_ERROR_TAIL` is selected using FG_WIND outer-validation error magnitude. It can describe FG_WIND worst cases but cannot support comparative superiority/inferiority claims against FG0.
- Each calibration execution contains 194,400 unique fold-horizon row instances. The two reproducibility executions process the same population independently; 388,800 is a computational execution count, not 388,800 independent observations.
- The Phase 4B empirical residual bands are transfer-calibrated: calibration scores come from pre-calibration-tail models, while outer-validation point forecasts come from frozen models trained on complete outer-training windows. These fitted models are not identical, so the bands do not inherit formal split-conformal finite-sample guarantees. Serial dependence, non-exchangeability and distribution shift remain.
- Low-wind diagnostics reuse frozen Phase 4 bins and are descriptive associations. The `[12,30)` bin contains only 75 rows per horizon, so its deltas are particularly unstable. Missing-wind rows are structurally different and remain separate.
- No frozen issue-time-safe predeclared rainfall evaluation stratifier exists. The Phase 4B-C rainfall failure slice is therefore not executable without prohibited archive rebuilding; rainfall remains excluded from forecasting.
- Temporal drift summaries are descriptive. Fold 02 under-coverage and Fold 03 over-coverage coincide with different target levels, fixed-55 prevalence, rapid-rise shares and calibration quantiles, but do not establish a causal drift mechanism.
- Phase 4B empirical residual bands are development-fold error summaries, not formal probabilistic guarantees. The 90-day calibration tails are historical out-of-sample tails for fixed models, but serially dependent residuals weaken exchangeability assumptions.
- Primary 90% aggregate coverage is reasonably near nominal (88.86%, 88.13% and 87.68% at 1h/3h/6h), yet supported region-, target- and ramp-conditioned cells materially under-cover. A single aggregate band hides important conditional uncertainty.
- Extreme-event recall is low and falls with horizon; training-derived 95th-percentile events produced only 1054, 731 and 584 true positives out of 3312 events at 1h, 3h and 6h. These diagnostics do not create or validate an operational warning system.
- Paired moving-block bootstrap intervals support a small FG_WIND MAE advantage over FG0 on these development folds, but they are dependence-aware empirical summaries rather than formal statistical-significance tests and cannot remove development-selection optimism.
- Scientific coverage uses un-clipped lower bounds. Nonnegative clipping is an operational display diagnostic only and changes some coverage results; it must never silently replace the scientific interval.

- Phase 3.3B-2 finds consistent but small development-fold value from the frozen wind group: macro MAE improvement versus FG0 is only about 0.54-0.91% by horizon. This is not evidence of a large practical effect. Final-period weather provenance remained unresolved, so the one-time Phase 6 evaluation correctly used FG0 and did not test the weather-enhanced route.
- The mapping-exclusion sensitivity materially weakens the wind advantage. Central has zero usable wind values after frozen high-uncertainty stations are excluded; Central's sensitivity mean is worse than FG0 at 1h and 6h even though the aggregate macro sign remains favourable. The robust verdict therefore means robust under the preregistered aggregate rule, not invariance to every mapping/region/horizon condition.
- Frozen `FG_FLAGS_ONLY` is a standalone 28-predictor availability-pattern model and intentionally excludes the 96-column FG0 reference. Phase 3.3B-2A now resolves the incremental-control gap with the preregistered 110-feature `FG0_PLUS_WIND_CONTROLS` group: its 14 wind count/availability fields slightly worsen macro MAE versus FG0 at every horizon, so they do not reproduce the FG_WIND gain.
- Phase 3.3B-2A finds incremental wind-measurement value beyond controls, but the mean macro MAE differences remain small: about `0.0311`, `0.0393` and `0.0251` µg/m³ versus the control group at 1h, 3h and 6h. Fourteen of 90 region-fold comparisons still degrade, including one each for North and Central; the finding is a development-fold model association, not a large practical or causal meteorological effect.
- All FG0 and weather-value groups selected `xgb_p03_deeper_regularized` in every outer fold/horizon. This consistency is reassuring within the three-option search but does not establish global hyperparameter optimality.
- Phase 3.3B-2 uses development folds for both scientific candidate choice and performance characterisation through correctly nested per-fold parameter selection. Nested selection removes direct outer-fold tuning leakage but cannot remove development-selection optimism; the later one-time final evaluation found higher FG0 MAE than the six-fold development reference.

- Phase 3 XGBoost results remain rolling-validation evidence rather than final performance. The later one-time Phase 6 release is the separate authority for final FG0 performance.
- Original Phase 3 is preserved as asymmetric historical evidence: its persistence baseline used `y(t)` while XGBoost's newest PM2.5 feature was `y(t-1)`. Its negative 1h conclusion is not the controlling fair comparison.
- The completed Phase 3.1 audit reports positive mean macro persistence-relative MAE skill at 1h, 3h and 6h under both fair scenarios. The 1h conclusion changes from the original asymmetric result; the 3h and 6h conclusions do not. These remain rolling-validation findings, not final-holdout claims.
- Scenario A assumes current own-region `y(t)` is available and adds it to every XGBoost feature group, but deliberately excludes current cross-region observations because simultaneous availability was not established. Scenario B assumes a one-hour observation cutoff and uses the unchanged original lagged XGBoost feature set with matched `y(t-1)` persistence.
- Selected pooled XGBoost improves over persistence at 3h and 6h for all five regions and all eight macro folds, but model selection and performance characterization use the same eight development folds. The later final evaluation cannot erase the original development-selection optimism and is reported separately.
- The selected deeper configuration wins by modest validation margins over the other two candidates. The small three-configuration search is transparent but does not establish global hyperparameter optimality.
- Macro selected-model MAE varies across folds: 2.9520-4.2354 at 1h, 3.2757-4.8845 at 3h, and 3.4375-5.2976 at 6h. Region-level variability is larger, particularly for East at longer horizons.
- Training error was not used as a selection criterion and a formal train-validation generalization-gap study was not performed. Fold instability and parameter sensitivity are reported, but classic overfitting cannot be ruled out from a train-error comparison.
- Group-D cross-region columns include nine deliberately masked own-source columns per pooled row so only the other four regions are active. This stable representation is auditable but less memory-efficient than a dynamic four-source encoding.
- Elevated-PM2.5 events may be rare; event metrics must report support counts and avoid overclaiming.
- Direct pooled modelling may underperform for specific regions; per-region fallback is only a later comparison.
- Weather features may add missingness and mapping noise rather than forecast skill.
- Phase 3.2 conditionally approved the five weather variables only for bulk acquisition and QC preparation; it did not itself authorise weather modelling.
- Phase 3.3A completed acquisition and archive QC and made the repeated weather gate ready for review; the later gate, rather than Phase 3.3A alone, authorised the matched development experiment.
- The repeated Phase 3.3A gate conditionally authorised Phase 3.3B development feature engineering for temperature, humidity, wind speed and wind direction over 2017-2024 only. The matched six-fold experiment later completed and found small weather/wind development value. Rainfall remained rejected under the frozen exact-complete-hour rule.
- The prior eight-fold Phase 3.1 summary is not directly comparable with the frozen six-fold weather study. Phase 3.3B reran its PM2.5-only reference on the identical 2017-2024 rows and folds for the matched comparison.
- Phase 2 metrics cover eight rolling validation folds only and are not final-performance evidence. The final period was evaluated later exactly once under the frozen Phase 6A protocol; the Phase 6 release controls final claims.
- The shifted rolling-median baseline uses the latest 24 observations ending at issue time; it is leakage-safe but is a fixed baseline choice rather than a tuned optimum.
- The original Phase 2 v1 split and metrics are superseded: h=3/h=6 training-target boundaries failed and 50 validation targets entered the declared holdout. Corrected v2 artifacts passed post-correction certification with `PASS WITH MINOR CORRECTIONS`; Phase 3 may use v2 only and must never cite the earlier claims.

## Interpretation Limitations

- Phase 4B-C preserves North's zero-usable-local-wind limitation and Central's frozen-mapping dependency. New wind/drift slices do not make North an observed-wind analysis and do not make Central mapping-independent.
- SHAP and ablation explain model-associated feature contributions, not causal pollution sources.
- Correlated PM2.5 lags, cross-region values and weather variables can redistribute attribution.
- Any future scenario sensitivity analysis will be model sensitivity only, not emissions-source apportionment.
- Phase 4 SHAP remains development-fold evidence only. The later one-time Phase 6 evaluation did not regenerate SHAP on the final period, so explanation stability was not independently re-estimated there.
- North has zero usable wind speed or direction on every frozen outer-validation row. Nonzero North wind-feature SHAP is missing-path attribution and pooled-model structure, not observed local-wind evidence.
- Central wind coverage is 95.27% under the primary approximate mapping but zero after frozen high-uncertainty-station exclusion. Central family ranks, attribution and MAE are therefore materially mapping-dependent.
- Observed and missing-path attributions coexist because XGBoost routes missing values through learned tree paths. Nonzero SHAP on a missing measurement must not be described as an observed physical effect.
- SHAP family rankings are highly stable within horizons, but individual-feature rankings change more across horizons, especially 1h versus 6h (Spearman 0.7010). Correlated lag and rolling predictors may exchange attribution.
- Wind contribution patterns by speed bin and direction sector are descriptive associations within observed development-fold support. The sparse 12-30-knot bin and low-resultant direction subsets do not support extrapolation or causal claims.
- The absolute wind-model gain remains small even where SHAP attribution is non-trivial. Attribution magnitude and forecast-accuracy improvement answer different questions and must not be equated.

## Deployment/Demo Limitations

- D3A completed a Windows AMD64 host-side edge/runtime feasibility benchmark,
  including exact prediction fidelity, latency, model size, memory, startup and
  dependency-footprint evidence. It did not select or execute physical edge
  hardware, prove ARM64 behaviour or establish a production freshness policy.
- `OFFLINE EDGE` requires a sufficiently fresh cached issue-time-valid input
  state. It does not permit unlimited or recursively extended forecasts without
  new observations. `STALE` output must never be represented as a fresh live
  forecast.
- An ESP32 is not assumed to run the selected model. It may remain a display or
  lightweight endpoint if D3A shows that on-device inference needs a Linux
  SBC/Raspberry Pi-class platform or other hardware.
- D3A evaluated host-side fidelity, latency, model size, memory and startup.
  Physical on-device CPU/power, network independence, persistent cache,
  stale-state recovery and offline-to-online recovery remain unevaluated. No
  deployment measure substitutes for MAE, RMSE, persistence skill or the
  immutable one-time final-evaluation evidence.

- Deployment Track D0 remains the architecture freeze. Strict historical
  replay, dual-mode Streamlit and MQTT are implemented and tested. Phase 7D
  completed a real localhost Mosquitto publish/subscribe smoke with five unique
  regional messages, QoS acknowledgement and duplicate-delivery validation.
  No ESP32/Raspberry-Pi firmware or physical hardware was implemented or tested.
- The five proposed virtual regional deployment nodes are logical message endpoints only. They are not virtual sensors, physical sensors or monitoring stations and provide no environmental measurements.
- Environmental observations are not simulated, but HISTORICAL_REPLAY accelerates authorised development-period observations through a simulated clock and transport. It must remain labelled `MODE: HISTORICAL REPLAY — NOT LIVE SENSOR DATA` and must exclude the completed final-evaluation period.
- Phase 7A implements the official-source PM2.5 LIVE core, including source
  provenance, public/API-key-aware rate pacing, freshness classification,
  stale anchoring and fail-closed source/history errors. Third-party fallback,
  persistent cache/offline recovery remain future authorised work. Phase 7B
  now provides the separate fail-closed Streamlit live/current mode.
- MQTT QoS 1 is at-least-once delivery, so duplicates are expected. D1 now emits
  a deterministic SHA-256 message identity from
  `region + issue_time + model_version`; durable consumer-side dedupe storage,
  conflicting-message quarantine, out-of-order handling and reconnection
  behaviour remain unimplemented until D4. D1 requires `retain=false`, so it
  does not depend on retained-message freshness.
- Proposed delivery and latency targets in the IoT evaluation plan are local engineering acceptance criteria, not forecast-accuracy evidence or production service guarantees.
- Any optional PM2.5 Forecast IoT Terminal would be a forecast-display endpoint, not a monitoring station or warning device. An optional buzzer would have no public-warning meaning; actuator and purifier control are out of scope.
- A local PM sensor is outside the completed demonstration scope. If separately authorised, it must be labelled `LOCAL SENSING DEMONSTRATION ONLY`, cannot represent regional NEA ground truth and cannot retrain the frozen model.
- Simplified ThingsBoard telemetry, a buzzer, an enclosure, optional sensing and any physical terminal rank below the completed scientific release, report/dissertation and authoritative local Streamlit + MQTT demo; optional deployment scope must be cut first if it threatens final deliverables.
- The strict development-fold historical-replay Streamlit demonstrator is
  implemented. It is not a live dashboard, an official forecast, or
  final-holdout evidence.
- A pinned `pyproject.toml`, `requirements.txt` and project-local `.venv` now define the Phase 3 environment. Reproduction has been verified on Windows 11 / Python 3.12.13; portability to Python 3.11 and non-Windows platforms is specified but has not yet been independently exercised.
- Ruff 0.14.3 is installed in the project environment and passes. This resolves the earlier Phase 2 tooling gap without changing historical Phase 2 records.
- The three saved XGBoost artifacts are explicitly `validation_selected_not_production`; they must not be presented as final or official forecast models.
- Repeated back-to-back regeneration exposed Windows `OSError [Errno 22]` while pandas attempted to truncate the existing 75 MB derived long CSV. The source and prior derived file remained intact; processed-table output now uses a sibling temporary file and checksum comparison so unchanged large targets are not reopened for truncation.
- Live API failure must be expected and handled later through cached/offline demo data.
- Final weather-model evaluation remains blocked because verified annual bulk archives end in 2024. The possible 2025-2026 realtime native-cadence backfill is estimated at about 125,904 paginated requests and has rate-limit, revision, resumability and checksum-reproducibility risks; no holdout weather dataset has been constructed.
- Phase 3.3B-1 actual issue-time availability is lower than archive-level one-station coverage and remains uneven. Minimum regional availability is 72.1039% for temperature, 67.2513% for humidity, 70.4555% for wind speed and 70.0077% for wind direction; all four are conditional rather than primary under the frozen 80%/60% engineering thresholds.
- North is the minimum-coverage region for every approved weather variable. Central is also below 80% for humidity and wind direction. Phase 3.3B-2 must retain NaNs/flags and report regional results rather than treating the all-approved group as uniformly observed.
- Of 171 archived conflict groups, issue-time resolution selected 166 latest eligible values and left 5 unavailable; 10 post-issue correction candidates were rejected. These results validate the as-of rule but do not establish that `reading_update_timestamp` is a guaranteed public-release timestamp.
- Of 70,380 archive-audited invalid humidity records, 69,400 reached the issue-time eligible analytical path and became flagged NaN; none was clipped. Records excluded earlier by availability controls do not enter feature counts.
- The full deterministic build is computationally expensive on the current Windows environment (about 40 minutes per raw pass and roughly 7 GiB peak working set during annual wind pairing). Large feature and lineage CSVs are Git-ignored and require the 40 local raw archives to rebuild.
- The builder emits pandas forward-compatibility warnings for some all-NA concatenation/fill operations. Current pinned pandas 2.3.3 outputs are byte-identical across two exhaustive builds, but a future pandas upgrade requires a new reproducibility gate.
- The artefact is not an official NEA forecast, public-health decision system or production alert service.

## Ethical/Communication Limitations

- The project uses open, non-personal environmental data only at this stage.
- If user studies or interviews are added later, separate ethics review and consent handling will be required.
- Any public-facing wording must direct users to official NEA/MOH information for authoritative decisions.

# Runnable vertical slice v0 strict-replay artefact limitation (2026-09-05)

- The Phase 3.3B-2 checkpoint database preserves fold-06 `FG0_PM25` predictions, provenance metadata and booster SHA-256 values, but not serialized booster bytes.
- All 54 serialized boosters in the existing Phase 4 SHAP archives are 114-feature `FG_WIND` models. None matches the three frozen 96-feature fold-06 FG0 booster hashes.
- Therefore strict model-loaded FG0 historical replay is blocked until the original booster bytes are recovered or a deterministic recreation/refit is separately authorised and proven equivalent. Recorded outer-prediction replay remains a distinct route and must not be represented as model-loaded inference.

## Strict-replay reconstruction resolution (2026-09-05)

- The separately authorised deterministic reconstruction has now passed: all three recreated fold-06 FG0 boosters reproduce the retained predictions within `1e-12`, reproduce every frozen MAE/RMSE value exactly, and match the historical recorded booster SHA-256 values exactly.
- Strict model-loaded FG0 development-fold replay is therefore technically unblocked by the dedicated pack under `models/strict_replay/fg0_validation_fold_06/`. The artefacts remain recreated development-fold models, not recovered originals, final-production models, or official forecasts.
- The reconstruction used Python 3.12.10 rather than the frozen run's Python 3.12.13. XGBoost and the other key numerical package versions match, and exact booster hashes resolve equivalence for this host; portability still requires its own verification on a different environment.

## Runnable strict replay v0 limitations and access incident (2026-09-05)

- The fold-06 FG0 CLI and JSON engine are implemented for historical development replay only. They are not live forecasts, final-holdout evidence, production models, or official NEA forecasts. Streamlit and D1 MQTT consumers are now implemented, but remain development-replay presentation/transport layers over the same canonical runtime.
- The v0 `RISING`/`FALLING`/`STABLE` value is presentation-only direction of the +6h forecast relative to the latest available `t-1` observation with zero tolerance. It is not a trained classifier, official category, alert rule, or scientifically selected threshold. No empirical uncertainty interval is attached to this route.
- During repository inspection, a `Get-FileHash` command mistakenly read the complete processed PM2.5 wide CSV bytewise, including its final-holdout suffix. No holdout record was parsed, shown, scored, or used for model, feature, threshold, or code selection, and the strict replay runtime itself reads only a bounded prefix ending at `t-1`. Nevertheless, the implementation session cannot claim zero file-level access to the holdout-bearing artifact; this procedural incident requires explicit retention in the project record and review before any future Phase 6 seal claim.

## Final-holdout access adjudication (2026-09-05)

- **Byte-level procedural access:** occurred. The whole-file checksum caused the
  holdout-bearing container to be read bytewise. The project must not again
  claim that the final holdout has had zero byte access or has been untouched in
  every procedural sense.
- **Semantic/value inspection:** not established. Under the incident evidence,
  no final-holdout PM2.5 record or value was parsed, displayed, or otherwise
  inspected semantically.
- **Scientific evaluation access:** not established. No final-holdout
  prediction or metric was produced, no model was selected, no hyperparameter
  was tuned, and no scientific conclusion was changed from holdout evidence.
- Historical adjudication: the procedural seal was compromised while
  scientific blindness remained preserved before evaluation. Phase 6 later ran
  exactly once under the frozen protocol. Current wording must say `ACCESSED
  ONCE UNDER THE FROZEN PHASE 6A PROTOCOL`, retain the byte-level incident and
  never claim zero access.
- Current prevention rule: no further scientific final-period access, rerun,
  rescore or post-score tuning is authorised. Integrity checks should use the
  frozen release manifests and existing evidence rather than re-reading the
  underlying holdout-bearing source container.
- No replacement holdout is created or inspected as a response to this
  incident. The scientific-blindness verdict must be revisited if later evidence
  shows semantic inspection, scoring, model selection, hyperparameter tuning,
  or a changed scientific conclusion.

## D3A edge-inference feasibility limitations (2026-09-05)

- D3A is a Windows AMD64 host baseline, not a Raspberry Pi or Linux ARM64 benchmark. Public specifications and available AArch64 wheels make a 64-bit Raspberry-Pi-class trial plausible, but they do not prove package installation, latency, RSS, thermal behaviour or numerical fidelity on a physical SBC.
- The current native runtime rereads bounded historical CSV input and revalidates/reloads all three boosters for every request. Mean warm request latency is 553.15 ms, of which history loading plus feature construction accounts for 506.81 ms; these measurements must not be extrapolated as native XGBoost cost alone.
- The warm host process ends near 302.58 MiB RSS and has a 339.84 MiB p95 sampled request peak. A 512 MB low-end SBC has unproven and likely narrow headroom once the OS and any broker/display process are included.
- The current full research virtual environment occupies 855.90 MiB and is not a minimal edge image. D3A identifies a candidate direct dependency set but does not remove packages, build an ARM image or prove its installed footprint.
- `OFFLINE EDGE` is valid only when the cache already contains the exact contiguous five-region `t-168h` through `t-1h` Scenario-B input window. Once that cutoff cannot be met, the device is `STALE`; it may not fabricate, forward-fill or recursively predict new observations.
- No broader live-source elapsed-age threshold has been frozen. D3A preserves the executable exact-cutoff rule and defers live freshness/recovery policy evidence to a separately authorised task.
- No model was converted. Conversion remains unjustified unless a real SBC exposes a measurable native-XGBoost constraint and the converted route independently passes the frozen `1e-12` region/horizon fidelity gate plus the full `ForecastResult` contract.
- D3A made no final-period access. The final scientific evaluation occurred later exactly once under the frozen Phase 6A protocol, and the recorded byte-level incident remains historical provenance.

## 2026-12-07 — Private GitHub release boundary

The MSc release tip uses the Viva-confirmed Futuristic Demo Edition. LIVE wind
remains unavailable. Fresh LIVE forecasts require sufficient official PM2.5
history. The two bundled replay modes cover selected development times.
P001 remains open, and the existing Git history retains sensitive objects
from earlier commits. Review the release scope before any external handoff.
