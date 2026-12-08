# Progress

## 2026-09-30 - Controlled v0.9.3 scholarly integration and final audit

- Created the versioned v0.9.3 successor from the verified v0.9.2 baseline using
  the full scholarly package, applying B, C2, D1-D3, E, F and G1 exactly once.
  No optional G4 cuts were applied. Final checks resumed from the saved layout;
  the dissertation was not reintegrated or changed during the final audit.
- Preserved exactly two RQs, their answered/partial status, all 19 tables, six
  figures, ten equation images, full-precision released results and all
  scientific/live/replay identities. The v0.9.2 SHA-256 remains
  `8aabdf24b71d312e65eb00f378f3f8ab5502b32355348749422536c91d8ca66f`.
- Verified 63 author-date citation occurrences resolve to 31 cited sources;
  the bibliography retains all 24 original sources plus ten additions, with
  34 unique entries and three original sources preserved uncited. No numeric
  citation keys, duplicate displaced prose or broken references remain.
- Word 16 read-only `ComputeStatistics(0)` and native PDF export confirm 19
  pages, 14,372 overall words and 12,918 in chapters I-XIII. Every final page
  was visually covered; a bibliography-spacing correction removed the sparse
  twentieth page without deleting text. Packaged LibreOffice conversion was
  unavailable; native Word export and the packaged Poppler rasterizer were used.
- Final audit: ZIP/XML integrity, baseline/package/output SHA-256, identical
  table/drawing XML and media bytes, released summary CSV precision, heading/
  caption/reference ranges, placeholders, comments and tracked changes; all pass.
  `git diff --check`, `git diff --stat`, `git status --short` and final diff review
  record the authorised editorial changes. No ML tests, pipelines, training,
  refit, inference, rescoring or protected prediction access were performed.
- Files changed: six current governance records, the new v0.9.3 DOCX,
  `reports/V093_SCHOLARLY_REVISION_INTEGRATION_REPORT.md` and
  `reports/tables/v093_scholarly_revision_integration_validation.json`.
- Preserved four cover placeholders by user instruction. Exact institutional
  Harvard punctuation/access-date variant, counting rule, Canvas template,
  declaration and deadline remain pending; no final-submission verdict is made.
  Changes remain local, uncommitted and unpushed.
- Next action: human review and official requirement reconciliation before a
  separately authorised final-submission version or repository commit/push.

## 2026-09-30 - Current dissertation baseline registration corrected

- Registered the committed
  `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.9.2_A5_Academic.docx`
  as `CURRENT_HUMAN_DRAFT` in the current governance and document register.
  Retained the dated v0.9 progress and decision entries as historical records;
  v0.9 is now `HISTORICAL_REFERENCE`.
- Resolved discrepancy D1 from `reports/pre_viva_evidence_audit.md` through
  current-draft registration wording only. The dissertation, research
  questions, scientific results and models were not changed. No training,
  refitting, rescoring, holdout-data access, commit or push occurred.
- Files changed: `PROJECT_MASTER_STATE.md`, `DOCUMENT_REGISTER.md`,
  `DOCUMENT_AUTHORITY_MATRIX.md`, `DECISIONS.md`, `PROGRESS.md` and
  `KNOWN_LIMITATIONS.md`.
- Verification: inspected the six-file diff, checked current-draft references
  and preserved dated v0.9 history, confirmed the dissertation SHA-256 remains
  `8aabdf24b71d312e65eb00f378f3f8ab5502b32355348749422536c91d8ca66f`,
  and ran `git diff --check` and `git status --short`. No code or experiment
  test was needed for this documentation-only registration correction.
- Next action: use the pre-viva source-of-truth table for slide and script
  drafting. No remaining D1 registration blocker was found.

## 2026-09-23 - v0.9 submission-oriented editorial dissertation draft ready

- Created
  `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.9_A5.docx` as a versioned
  successor without modifying v0.8. The revision is editorial only: no training,
  refit, rescore, tuning, model change or holdout access occurred.
- Preserved the exact two dissertation RQs, the
  `phase6a_fg0_pm25_final_evaluation_v1` identity, `FG0_PM25`,
  `xgb_p03_deeper_regularized`, seed 20260713, the ordered 96-feature Scenario B
  route, released MAE/RMSE/skill values, regional ordering, rare-event and
  rapid-change failures, TCN/GRU non-replacement and the development-only wind
  conclusion.
- Added a critical literature review and research-gap synthesis, explicit
  methodological alternatives and metric rationale, a layered testing
  narrative, a substantive legal/social/ethical/professional analysis, clearer
  empirical/methodological/engineering contribution framing, future-work
  boundaries and direct RQ answers in the conclusion.
- Removed internal status, claim-writing, project-status and version-planning
  scaffolding from the main dissertation. Added 19 numbered table captions and
  prose references, explicit references to all six figures, 24 mechanically
  closed references and labelled identity/template/submission placeholders.
- Microsoft Word reports 10,114 words and 16 pages. Exported the complete DOCX,
  inspected every page at full resolution, corrected the Figure 2 caption flow
  and the final regional-performance table caption, and confirmed no clipping,
  overlap, broken figure, split small table or stranded caption remains.
- Registered v0.9 as `CURRENT_HUMAN_DRAFT`, reclassified v0.8 as the unchanged
  `HISTORICAL_REFERENCE` full-system pre-editorial draft and retained v1.0 for
  final submission after the official Canvas template/word-limit, identity,
  date, video and viva requirements are confirmed. No commit or push occurred.

## 2026-09-19 - v0.8 full-system dissertation draft integrated and verified

- Created
  `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.8_A5.docx` as a versioned
  successor without modifying v0.7. The report preserves the exact frozen Phase
  6 model, protocol, seed, 96-feature contract, released MAE/RMSE/skill values,
  regional findings and rare-event limitations.
- Integrated Phase 7A official-source five-region ingestion and fail-closed
  168-hour runtime, Phase 7B separate `LIVE / CURRENT` and `HISTORICAL REPLAY`
  modes, Phase 7C `fg0_pm25_deployment_refit_v1` population and non-scientific
  boundary, and Phase 7D localhost Streamlit/MQTT closure with QoS 1 and
  `retain=false`.
- Added a two-lane scientific/operational architecture, explicit final answers
  for the two proposal-traceable scientific research questions, supporting
  TCN/GRU comparison and Phase 7 engineering evidence, and
  contribution/discussion/limitations integration with reproducibility/version
  appendices. Kept
  `phase6a_fg0_pm25_final_evaluation_v1`,
  `fg0_pm25_deployment_refit_v1` and
  `strict_replay_fg0_fold06_model_pack_v1` visibly distinct.
- Rendered the final DOCX through Microsoft Word and inspected all 14 pages at
  full resolution. Corrected the only detected layout defect, a split research-
  question table row, then re-rendered and re-inspected every page. No clipping,
  overlap, broken figure, malformed table or stranded heading remains.
- Registered v0.8 as `CURRENT_HUMAN_DRAFT` and v0.7 as
  `HISTORICAL_REFERENCE` in the current governance chain. No training, refit,
  rescoring, scientific-result change, commit or push occurred.

## 2026-09-19 - Phase 7D demo and deployment closure ready

- Preserved the immutable scientific identity
  `phase6a_fg0_pm25_final_evaluation_v1`, live operational identity
  `fg0_pm25_deployment_refit_v1` and replay identity
  `strict_replay_fg0_fold06_model_pack_v1` without training, refit, rescore,
  tuning or model change.
- Added the versioned dual-mode MQTT v1 contract on five
  `pm25/v1/forecast/<region>` topics while preserving D1 v0. Payloads carry
  source/freshness, observation, 1h/3h/6h forecasts, trend/caution, complete
  model identities and canonical provenance.
- Added deterministic informational cues: existing trend direction, strict
  greater-than-55 elevated comparison, explicit unavailable rapid-rise and
  confidence states, and no warning/health/causal language.
- Real Mosquitto smoke passed at `localhost:1883`: ten QoS-acknowledged live
  deliveries, five unique IDs, two identical deliveries per ID, exact runtime
  projection match and `retain=false`.
- Hardened Streamlit to `127.0.0.1:8501`, canonicalised the browser title and
  verified clean launch from the exact README/runbook command.
- Browser visual QA passed for historical replay and live/current. Replay kept
  its not-live label and fold-06 model; live showed official/current values,
  15 project forecasts, freshness, elevated cues and distinct operational /
  scientific identities. Automated failure UI showed diagnostics without
  fabricated cards.
- Created `docs/DEMO_RUNBOOK.md`,
  `reports/phase7d_demo_and_deployment_closure.md`, MQTT smoke JSON and visual
  QA JSON. Assessed public hosting as conditional/not deployed; no existing
  low-risk host workflow was present. Hardware remains optional.
- Validation: 99 focused Phase 7A/7B/7C, replay, MQTT and release-protection
  tests passed in 7.76s. Ruff, Python compilation and Git whitespace checks
  passed. No commit or push occurred.
- Verdict: `PHASE 7D DEMO SYSTEM READY`.

## 2026-09-19 - Phase 7C FG0 operational deployment refit ready

- Froze the distinct operational identity `fg0_pm25_deployment_refit_v1` while
  retaining `phase6a_fg0_pm25_final_evaluation_v1` as the immutable scientific
  identity and `strict_replay_fg0_fold06_model_pack_v1` for historical replay.
- Reused exactly `FG0_PM25`, `xgb_p03_deeper_regularized`, seed 20260713 and the
  ordered 96-feature Scenario B hash. Performed no search, early stopping,
  model-family selection, weather/neural fit or scientific scoring.
- Trained exactly three pooled direct models on the maximum legitimate labelled
  population. Row counts are 533,245 (1 h), 533,235 (3 h) and 533,220 (6 h),
  with maximum target time 2026-06-01 00:00 SGT and horizon-purged final issue
  times 23:00, 21:00 and 18:00 SGT on 2026-05-31.
- Published the compact no-overwrite pack under
  `models/deployment/fg0_pm25_deployment_refit_v1/` and the machine manifest at
  `reports/tables/phase7c_fg0_deployment_refit_manifest.json`.
- Switched Phase 7A/7B `LIVE / CURRENT` and the live CLI default to the
  deployment pack. Preserved the historical replay implementation and pack.
- Fixed-input compatibility passed for both model packs with the same 96-feature
  contract, canonical `ForecastResult`, five regions, three horizons and
  deterministic repeated output.
- The official-source smoke accepted exactly 168 contiguous hours and five
  regions, returned 15 forecasts with `FRESH / SUCCESS`, and exposed the new
  deployment identity without runtime error.
- Validation: 43 deployment/live/Streamlit/release-protection tests and 35
  historical replay/reconstruction tests passed (78 total); Ruff and Python
  compilation passed. The Phase 6 execution manifest and every protected member
  hash remain unchanged. `git diff --check` and final inventory are recorded in
  the Phase 7C report/handoff.
- No scientific rerun, rescore, commit or push occurred.
- Verdict: `PHASE 7C DEPLOYMENT REFIT READY`.

## 2026-09-19 - Phase 7B Streamlit live/current mode ready

- Extended the existing `streamlit_app.py` with explicit `HISTORICAL REPLAY`
  and `LIVE / CURRENT` modes. Historical replay retains the visible label
  `HISTORICAL REPLAY — NOT LIVE SENSOR DATA` and its verified runtime path.
- Added a pure live presentation adapter that accepts only the Phase 7A
  `LiveForecastRun`, validates five regions and 15 forecast points, and builds
  source status, region cards, time-labelled detail rows, provenance and
  failure messages without feature engineering or inference.
- The live UI calls `run_live_forecast(root=ROOT)` once, displays official
  current observations separately from project forecasts, and shows source
  observation/retrieval time, age, freshness and the operational model.
- Displays the immutable scientific identity
  `phase6a_fg0_pm25_final_evaluation_v1` separately from operational identity
  `strict_replay_fg0_fold06_model_pack_v1`, with no deployment refit claim.
- Implements fail-closed UI handling for official-source, timeout, malformed,
  missing-region, insufficient-history, timestamp, feature-contract,
  model-load and inference failures. Failed runs clear prior live output and
  show diagnostics without fabricated region cards.
- Kept live output to point forecasts plus the frozen rising/stable/falling
  cue. No FG_WIND residual bands, unsupported uncertainty interval, warning,
  health classification or causal language was added.
- Real-source Streamlit smoke passed: observation
  `2026-09-19T01:00:00+08:00`, retrieval
  `2026-09-19T01:35:00.492332+08:00`, age about 35.0 minutes, `FRESH`, five
  official observations and 15 forecasts. Both modes and the model-provenance
  expander rendered without browser errors.
- Validation: 83 focused Streamlit/live/replay/MQTT/reconstruction tests passed;
  repository Ruff and Python compilation passed. Git whitespace and inventory
  checks are recorded in the Phase 7B report.
- Created `reports/phase7b_streamlit_live_mode_integration.md`. No scientific
  training, refit, tuning, final-holdout access/rescoring, v0.7 report edit,
  commit or push occurred.
- Verdict: `PHASE 7B STREAMLIT LIVE MODE READY`.

## 2026-09-19 - Phase 7A live/current PM2.5 runtime ready

- Audited and reused the existing `ForecastResult`, strict historical replay,
  Streamlit presentation boundary, MQTT transport, exact FG0 feature builder,
  fold-06 strict-replay model pack and source registry. No second feature or
  inference pipeline was introduced.
- Registered and implemented the official data.gov.sg / NEA v2 PM2.5 source.
  The adapter validates exactly five regions, numeric finite values, one shared
  hourly timestamp, update timestamp, duplicates, missing regions, malformed
  payloads and a complete 168-hour hourly history. External APIs are mocked in
  the normal test suite.
- Added the source-aware `live_pm25_runtime_v1` result around the canonical
  `forecast_result_v1`. It records source URL/identity, observation/update/
  retrieval timestamps, age/freshness, fallback status and separate current
  observations while returning five-region 1h/3h/6h forecasts and derived
  trends.
- Reused the exact 96-feature Scenario B contract and verified fold-06 FG0
  boosters. The runtime explicitly distinguishes the immutable scientific
  identity `phase6a_fg0_pm25_final_evaluation_v1` from operational model
  `strict_replay_fg0_fold06_model_pack_v1`; they are different artefact sets.
  No deployment refit occurred.
- Isolated the provisional 90-minute stale threshold in configuration. Stale
  input may produce an anchored, prominently labelled forecast only when the
  exact real history exists; no unseen hour is forward-filled or synthesized.
- Real official-source smoke passed: observation
  `2026-09-19T00:00:00+08:00`, official update
  `2026-09-19T00:30:51+08:00`, retrieval
  `2026-09-19T00:40:39.155757+08:00`, age 40.65259595 minutes, `FRESH`, 168
  contiguous observations and 15 finite forecasts.
- Validation: 14 focused tests passed; 50 existing historical
  replay/Streamlit/MQTT/reconstruction tests passed; repository Ruff,
  compilation and dependency checks passed. A diagnostic broad suite remains
  affected by unrelated historical neural-environment/artefact assumptions,
  recorded in the Phase 7A report.
- Created the Phase 7A report and exact CLI:
  `.\.venv\Scripts\python.exe scripts\run_live_forecast.py live`.
- No scientific model training/refit/tuning, final-holdout rescoring, weather
  live path, scientific metric change, commit or push occurred.
- Verdict: `PHASE 7A LIVE PM2.5 RUNTIME READY`; Streamlit integration remains
  downstream.

## 2026-09-18 - v0.7 final-science report integrated and governance synced

- Verified
  `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.7_A5.docx` against the
  completed Phase 5B closure, Phase 6A Strategy Freeze, Phase 6C summary and
  existing release-validation manifest. It correctly records GRU completion,
  TCN/GRU non-replacement, frozen `FG0_PM25`/p03/96-feature Scenario B science,
  one-time final evaluation, positive persistence-relative skill, moderate
  development-to-final degradation, North/Central regional ordering, zero
  fixed-55 recall, rapid-rise/high-target weakness and the non-warning boundary.
- Found one genuine integration omission: the report presented rounded final
  metrics but did not carry the exact released MAE, RMSE and persistence-skill
  values. Added those nine exact values in one final-results paragraph. No
  other report content or package part was changed.
- Registered v0.7 as `CURRENT_HUMAN_DRAFT`, specifically the current
  human-reviewed final-science working technical report and not the final
  submitted dissertation. Reclassified v0.6 as `HISTORICAL_REFERENCE`; v0.5.1,
  v0.5 and v0.4 remain unchanged historical references.
- Updated current governance/status wording in Master State, authority matrix,
  document register, limitations, README, terminology, historical replay and
  IoT evaluation documentation. Scientific modelling, Phase 5B, Strategy
  Freeze, the one-time final evaluation and Phase 6C are complete. Live/current
  implementation, final presentation work and any separately authorised
  deployment refit remain downstream.
- Replaced operative current references to a sealed/pending holdout with the
  accurate state: the final holdout was accessed once for the frozen scientific
  evaluation; scientific evaluation is complete; the earlier byte-level
  procedural access incident remains historical provenance; and no post-score
  tuning is authorised. Dated pre-release decisions, progress entries,
  limitations and frozen reports remain unchanged as historical evidence.
- Validated all five report paths, exact report evidence, DOCX XML, authority
  statuses and the existing Phase 6C manifest. The report contains no tracked
  insertions/deletions or comments. It rendered to 13 A5 pages through read-only
  Word export and Poppler; every page was visually inspected with no clipping,
  overlap, broken table, missing-glyph or header/footer defect.
- The authoritative release under
  `reports/final/phase6a_fg0_pm25_final_evaluation_v1` remains unchanged. Its
  existing manifest confirms one scientific evaluation, integrity `PASS`,
  `FG0_PM25`, `xgb_p03_deeper_regularized`, seed 20260713, 96 features and zero
  deployment refits. No training, refit, rescoring, raw holdout access,
  scientific-result mutation, commit or push occurred.
- Validation: current-status stale-statement search passed; report/package and
  authority/register checks passed; existing-manifest identity checks passed;
  `git diff --check`, `git status --short` and `git diff --stat` were reviewed.

## 2026-09-18 - Phase 6C final holdout release validated

- Validated the existing immutable release
  `reports/final/phase6a_fg0_pm25_final_evaluation_v1` without invoking
  `--execute`, publication recovery, training, refitting, prediction or
  rescoring.
- Confirmed protocol `phase6a_fg0_pm25_final_evaluation_v1`, Strategy Freeze
  `phase6a_pre_final_strategy_freeze_v1`, Phase 6B1 amendment identity, exact
  `FG0_PM25`/p03/96-feature contract, three horizon models, five regions and
  execution/publication timestamps.
- Reconciled all configured release paths, every execution-manifest SHA-256,
  the release-marker manifest hash, current config/runner/engine and frozen
  governance/feature/config identities. CSV schemas and counts passed: 3 macro,
  15 regional, 18 persistence, 195 month and 131,400 protected prediction rows.
- Confirmed exactly one scientific execution: one immutable release marker,
  one persistent execution lock, no staging directory and no second result.
  State/guard inspection proves a second execution is rejected; it was not
  attempted. Publication recovery is not required.
- Final FG0 macro MAE/RMSE: 3.6284726664301465/4.905233572924574 at 1 h,
  4.202227215527399/5.600485443527473 at 3 h and
  4.496690088058716/5.924236568905668 at 6 h. MAE skill versus matched
  persistence is 0.12561632277003942, 0.1728382458863813 and
  0.20353667658642882.
- Final MAE is 3.6083734027840975%, 5.225387788384699% and
  4.1508594056734935% worse than the frozen six-fold development reference.
  Fixed-55 recall is zero at every horizon; rapid rises and elevated/extreme
  targets remain major underprediction failures.
- Created the Phase 6C Markdown summary, exact report-ready CSV and validation
  manifest. Updated current governance only. Frozen Phase 6A/6B/6B1/6B2
  reports, report v0.6 and released scientific files remain unchanged.
- The final holdout is no longer sealed: it was accessed once for the frozen
  scientific evaluation. The prior byte-level procedural access incident
  remains historical provenance. No post-score tuning or deployment refit is
  authorised. No commit or push occurred.
- Verdict: `PHASE 6C FINAL HOLDOUT VALIDATED`.

## 2026-09-18 - Phase 6B2 amendment-aware final-holdout preflight ready

- Added versioned `configs/phase6b_final_evaluation_v2.json` without changing
  the historical v1 config. The successor binds the Phase 6A Strategy Freeze
  and Phase 6B1 amendment hashes, removes the false supervisor-confirmation
  claim and requires a deliberate explicit one-time scientific authorisation.
- Updated the fail-closed runner gate to validate the amendment identity/hash,
  reject the retired token even with the historical config, record the
  amendment in the execution lock/pre-score contract/manifest and require the
  same binding for publication-only recovery.
- Preserved every scientific execution semantic: FG0/p03/seed, exact 96-feature
  Scenario B contract, five regions, 1/3/6 h horizons, six-hour purge,
  pre-holdout-only fitting, fixed results/metrics, prohibited weather/neural/
  routing/deployment-refit paths and no post-score tuning.
- Ran the fresh metadata-only dry-run. Strategy and amendment identities,
  protocol/config, output/staging/lock state, absence of score release,
  environment, disk/RAM observations and zero evaluation count passed. It did
  not open or hash the holdout-bearing input; rows loaded/scored remain zero.
- Added the Phase 6B2 report and machine-readable preflight; updated only current
  governance/register entries. Historical Phase 6A/6B reports, JSON and v1
  config remain unchanged.
- Validation: five focused gate tests passed, including exact scientific-section
  equality and retired-token rejection; holdout-safe split/no-future tests,
  Ruff, formatting, compilation, JSON/schema checks and Git checks were run.
  The one-time execution and recovery commands were not run. No commit or push
  occurred.
- Verdict: `PHASE 6B2 FINAL HOLDOUT READY`. A separate deliberate one-time
  authorisation is still required at execution. The holdout remains sealed for
  scientific evaluation with a recorded byte-level access incident.

## 2026-09-18 - Phase 6B1 supervisor-unavailable contingency amendment ready

- Reviewed the repository-registered proposal evidence set and current
  governance without modifying any proposal or historical Phase 6 record. The
  current v4.0 proposal was rendered read-only to 11 pages and inspected; its
  exact XML text was also checked. It defines `FG0_PM25` as the PM2.5-only
  backbone, tests weather for incremental value, requires acquisition/QC for a
  weather-enhanced final route and prohibits post-hoc processing merely to
  preserve that route. It contains no supervisor-approval requirement for
  final-holdout execution or PM2.5-only use.
- Created
  `reports/phase6b1_supervisor_unavailable_contingency_amendment.md` and froze
  it before score release. It records the supervisor's current unavailability
  without inventing a reason, requires continued contact attempts and
  reclassifies acknowledgement as `PREFERRED / DOCUMENTED IF AVAILABLE`, not a
  methodological blocker absent an explicit controlling university rule.
- Preserved the exact Phase 6A FG0 scientific protocol. Stale-live-input and
  risk-cue depth remain downstream operational items; hardware and Vision
  remain optional. Later supervisor feedback must be documented but cannot
  retroactively alter a released scientific score.
- Updated only current governance: Master State, Research Architecture,
  authority matrix, document register, decisions, limitations, deployment
  scope and this progress ledger. Historical Phase 6A/6B reports and JSON,
  runner configuration and execution engine remain unchanged.
- Identified one fail-closed follow-up before execution: the historical runner
  acknowledgement token asserts supervisor confirmation and must not be used.
  A narrow amendment-aware successor acknowledgement and fresh no-access
  preflight are required under a separately authorised execution task; this
  does not reopen model selection or alter scientific protocol.
- Validation passed: proposal assertions, governance-reference checks,
  changed-path allowlist, protected scientific/runner artefact diff, absent
  final score directory/lock and `git diff --check`. No model was trained or
  refitted, no final evaluation ran, no holdout value/result was viewed and no
  commit or push occurred. The final holdout remains sealed for scientific
  evaluation with a recorded byte-level access incident.

## 2026-09-17 - Phase 6B final-holdout execution preflight conditionally ready

- Recovered the exact frozen Phase 6A protocol without opening the
  holdout-bearing PM2.5 input: pooled direct `FG0_PM25`, exact 96-feature
  Scenario B contract, `xgb_p03_deeper_regularized`, seed 20260713, three
  horizons, five regions, shared six-hour purge, fixed training/holdout
  boundaries, matched persistence, metrics and failure/event summaries.
- Confirmed no dedicated final-evaluation runner existed. Added the minimum
  fail-closed runner/config and tests. It prohibits weather, TCN/GRU, routing,
  deployment refit, search, early stopping and silent fallback; requires the
  exact acknowledgement and Strategy Freeze hash; uses an exclusive one-time
  lock, staging, immutable manifest and atomic publication; and supports only
  identity-preserving publication recovery.
- Ran the metadata-only dry-run. It checked the recorded input path by
  existence only, did not open or hash the PM2.5 container, loaded/scored zero
  holdout rows, trained/refit zero models and left the scientific evaluation
  count at zero. Config/schema identities and disk/RAM/environment readiness
  passed.
- Classified supervisor items: PM2.5-only FG0 fallback confirmation is the
  remaining pre-science human gate; stale-input and risk-cue depth are
  live/demo-only; edge/hardware and Vision are optional non-blockers.
- Created `reports/phase6b_final_holdout_execution_preflight.md` and
  `reports/tables/phase6b_final_holdout_preflight.json`. Final verdict:
  `PHASE 6B FINAL HOLDOUT CONDITIONALLY READY`.
- No one-time execution or recovery command was run. No final result file,
  scientific fit, holdout access, commit or push occurred. The final holdout
  remains sealed for scientific evaluation with a recorded byte-level access
  incident.

## 2026-09-17 - v0.6 pre-final report integrated and governance synced

- Verified `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.6_A5.docx`
  against the completed Phase 5B learned-temporal evidence and authoritative
  Phase 6A freeze report/JSON. It records GRU completion, Phase 5B closure,
  `FG0_PM25` selection, frozen `xgb_p03_deeper_regularized`, optional
  provenance-dependent weather, the unexecuted frozen final protocol and the
  exact recorded holdout-incident wording. It is the current working technical
  report, not the final dissertation.
- Found one genuine integration omission: v0.6 named the deployment-refit
  boundary without stating it. Added one minimal sentence confirming that any
  later deployment/demo refit requires post-evaluation separate authorisation,
  a new model/version identity, the explicit deployment-refit label and no
  retroactive change to final scientific claims. No other report content was
  rewritten.
- Registered v0.6 as `CURRENT_HUMAN_DRAFT`; reclassified v0.5.1, v0.5 and v0.4
  as preserved `HISTORICAL_REFERENCE` reports. Updated Master State and the
  authority matrix without changing Phase 6A authority.
- Corrected current-status wording in deployment scope, limitations and Codex
  instructions: Phase 6A is complete; weather does not block the PM2.5-only
  route; and the final holdout remains sealed pending separately authorised
  execution of `phase6a_fg0_pm25_final_evaluation_v1`.
- Documentation/governance work only. No model training/refit, final evaluation,
  scientific-result change, holdout access, commit or push occurred.
- Validation: the source DOCX and all three historical report paths exist;
  v0.6 rendered to 11 A4 pages and all pages were reviewed; the only DOCX
  package-part change is `word/document.xml`; Phase 6A references resolve;
  historical reports remain unchanged; current-status stale-statement checks,
  `git diff --check`, status and diff-stat review passed.

## 2026-09-17 - Phase 6A pre-final strategy freeze complete

- Completed the governance-only Phase 6A Strategy Freeze. Created
  `reports/phase6a_pre_final_strategy_freeze.md` and machine-readable
  `reports/tables/phase6a_strategy_freeze.json`.
- Froze pooled direct XGBoost `FG0_PM25` as the primary final scientific route:
  exact 96-feature Scenario B contract, ordered hash
  `9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4`,
  fixed `xgb_p03_deeper_regularized`, seed 20260713 and one model per 1 h, 3 h
  and 6 h horizon. No new search or post-hoc tuning is authorised.
- Froze protocol `phase6a_fg0_pm25_final_evaluation_v1`: pre-holdout-only fit,
  shared six-hour purge, five regions, matched Scenario B persistence,
  MAE/RMSE regional and equal-region macro summaries, persistence skill and
  predeclared descriptive failure/event summaries. It was not executed.
- Kept weather as development-stage evidence unless issue-time-valid
  final-period provenance is separately resolved before holdout access.
  Unresolved weather does not block final PM2.5-only evaluation.
- Froze separate live/current, stale-input, descriptive uncertainty,
  lightweight risk-cue, regional and deployment-refit policies. Existing
  FG_WIND residual bands are not transferred to FG0. Live implementation and
  any deployment refit remain downstream.
- Recorded the likely v0.6 successor plan without overwriting v0.5.1 and listed
  four supervisor-confirmation items. Optional hardware and Vision are not
  blockers.
- Updated current governance narrowly: Master State, Architecture, authority
  matrix, register, decisions, limitations and this progress ledger. Frozen
  historical evidence and report v0.5.1 remain unchanged.
- No model training, refit, live adapter, weather acquisition, holdout target
  read/hash/distribution/score, commit or push occurred. The final holdout
  remains sealed for scientific evaluation with a recorded byte-level access
  incident.
- Holdout-safe governance/report validation passed: both new paths exist; JSON
  parsed and met the required schema/value checks; all 11 evidence paths exist;
  exact p03 parameters match `configs/phase3_xgboost.json`; all 18 FG0
  fold/horizon selection cells use p03; split version, embargo and holdout
  boundary metadata match; all seven governance files contain the Phase 6A
  update; and only the nine intended paths are changed. New-file trailing-
  whitespace checks passed. `git diff --check` passed with line-ending notices;
  final `git status --short` and `git diff --stat` were reviewed.

## 2026-09-17 - Phase 5B learned-temporal comparison closed

- Validated the completed frozen GRU `gru_01` run
  `run_06f0a0b2aa6619352b63` without running or rerunning a scientific fit and
  without modifying any checkpoint. Ledger and plan contain the exact 91-fit
  schedule: 18 epoch-selection, 18 full-inner, 54 outer and one repeat; status
  is 91 complete and zero pending/running/interrupted/failed.
- Reconciled all 91 checkpoint manifests and 273 member files against their
  canonical ledger hashes, declared sizes and SHA-256 values. The 364 total
  checkpoint files, family-lock order, runtime/config/data identities and all
  54 outer-cell result hashes pass; no partial or failure residue exists.
- Reconciled the 54 outer cells to 583,200 aggregate predictions, 972 metrics
  and 54 summary rows with zero duplicate keys. Summary recomputation differs
  by at most `1.78e-15`; recalculation from serialized predictions differs by
  at most `2.38e-08` from pre-serialization authoritative metrics. The fixed
  repeat has 10,800 rows and maximum absolute difference 0.0. All 648 matched
  FG0/persistence reference rows equal the TCN-release references exactly.
- GRU macro MAE/RMSE at 1h/3h/6h is
  3.777887/5.057037, 4.454445/5.874567 and 4.832043/6.344364. GRU improves on
  persistence but is 7.8748%, 11.5410% and 11.9182% worse than FG0 by MAE. It
  has 0/6 fold wins and 0/3 positive-gain seeds per horizon, exceeds the 1%
  RMSE-degradation limit at every horizon and triggers systematic degradation
  for every region.
- Closed Phase 5B: TCN and GRU are complete and neither replaces FG0. No neural
  tuning or new family is authorised. `FG0_PM25` is the selected Phase 5B
  PM2.5-only development candidate/default for Strategy Freeze. If weather
  provenance remains unresolved, it is the available PM2.5-only fallback.
- Created the GRU milestone summary, matched four-model CSV, machine-readable
  manifest and learned-temporal closure report. Updated only current governance;
  TCN evidence and report v0.5.1 remain unchanged. The closure report records
  exact v0.5.1 sections for a future versioned successor.
- The final holdout was not read, hashed, scored or otherwise accessed. It
  remains sealed for scientific evaluation with a recorded byte-level access
  incident. No commit or push was performed.
- Validation: metric/table and checkpoint/result reconciliation passed; all
  required report paths exist; JSON/CSV checks passed; the historical GRU
  preflight test was narrowed to its recorded zero-fit/root-absent snapshot;
  39 relevant tests passed under the holdout guard and targeted Ruff passed.

## 2026-09-16 - Phase 5B GRU gate audited; conditionally ready, no training

> Historical pre-run gate record. The 2026-09-17 entry supersedes it for
> current completion status; the gate facts remain execution provenance.

- Recovered and froze the original pre-TCN GRU baseline as `gru_01`: stateless
  unidirectional one-layer width-64 GRU, 168-hour five-region sequence, 10
  sequence channels, 12 statics, 91 fits, 2,730 maximum fit-epochs and the
  unchanged 11.399307110549-hour runtime reservation.
- Added a GRU-specific scientific adapter and CLI over the hardened shared
  Phase 5B population, holdout, training, ledger, checkpoint, resource and
  publication primitives. Deterministic plan ID:
  `5fba4f14a6716c1f53260bc78379e19e215fd4a7c35f93f48e1156df26ab79d6`;
  deterministic run ID: `run_06f0a0b2aa6619352b63`.
- Executed only the no-training dry-run. Population, matched-information,
  boundaries, environment identity, disk and runtime budget passed. Scientific
  fits remained zero, no GRU run root/ledger was created, outer validation was
  not evaluated and the final holdout was not accessed.
- Live launch remains blocked because recorded free VRAM was 1,022,012,618
  bytes, below the conservative 6 GiB scientific-start floor. Close
  GPU-intensive applications and rerun the dry-run before any separately
  authorised launch. Verdict: `PHASE 5B GRU BASELINE CONDITIONALLY READY`.
- Runtime-only accounting: TCN actual/charged 12.379276058139 h; frozen GRU
  reservation 11.399307110549 h; projected Phase 5B total 23.778583168688 h;
  48 h ceiling; 24.221416831312 h projected margin. No unused TCN allowance was
  reassigned and observed TCN accuracy did not alter the GRU plan.
- Validation: 127 focused holdout-safe/model/orchestration/scientific tests
  passed; GRU lint/format and Python compilation passed; final repository diff
  checks were run. No launch, resume, commit, push, TCN artefact change or main
  report edit occurred.
- Evidence: `reports/phase5b_gru_gate_readiness.md`,
  `reports/tables/phase5b_gru_preflight.json`,
  `configs/phase5b_gru_execution_v1.json` and
  `experiments/manifests/phase5b_gru_authorised_fit_plan.json`.

## 2026-09-16 - v0.5.1 TCN milestone report integrated and governance synced

- Verified
  `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.5.1_A5.docx` as the
  current TCN-milestone working technical report. It remains provisional pending
  the frozen GRU baseline, Strategy Freeze and one-time final evaluation; it is
  not the final dissertation.
- Confirmed the human-reviewed consistency patches: explicit learned-temporal
  RQ6; revised TCN-complete/GRU-pending gate flow; accurate pooled direct-model
  wording; an available PM2.5-only final route if weather provenance remains
  blocked; exploratory optional regional weather policy; distinct fixed-55 and
  earlier elevated/extreme strata; caution-label dashboard wording; resolved
  Windows incidents moved out of primary scientific limitations; and corrected
  appendix/version ordering.
- Rendered all 11 A4 pages through read-only Microsoft Word export and bundled
  Poppler after the packaged LibreOffice renderer was unavailable. All pages
  were inspected with no clipping, overlap, broken table, figure or header/footer
  defect. The report itself required no rewrite.
- Updated `DOCUMENT_REGISTER.md`, `DOCUMENT_AUTHORITY_MATRIX.md` and
  `PROJECT_MASTER_STATE.md` so v0.5.1 is current and v0.5/v0.4 are historical.
  Preserved TCN 91/91 completion, the no-post-hoc-tuning decision, FG0 leadership,
  pending GRU, open final selection, optional/inactive Vision, downstream live
  forecasting and the exact sealed-holdout boundary.
- Documentation/governance integration only: no model training, GRU execution,
  scientific-result/checkpoint/manifest/fit-plan change, final-holdout access,
  commit or push.
- Validation: all three report versions exist and retain their pre-integration
  SHA-256 values; v0.5.1 contains every requested consistency patch; current
  register/authority references resolve; protected TCN, XGBoost, weather,
  SHAP-linked and failure-analysis evidence hashes are unchanged; stale-status
  search found no active contradiction; and `git diff --check`, status and stat
  review passed. Ruff was not applicable because no Python file was changed.

## 2026-09-16 - Phase 5B TCN milestone archived and documentation refreshed

> Historical TCN-only milestone. The 2026-09-17 entry supersedes its GRU-pending
> status and closes the complete learned-temporal comparison.

### Current Phase 5B status

| Work item | Status |
|---|---|
| Protocol | `COMPLETE` |
| P1 implementation validation | `COMPLETE` |
| P1.5 compute adjudication | `COMPLETE` |
| TCN scientific training | `COMPLETE — 91/91 FITS` |
| TCN aggregation | `COMPLETE — 54 OUTER CELLS / 972 METRIC ROWS / 54 SUMMARY ROWS VALIDATED` |
| GRU baseline | `NOT YET RUN` |

- Archived the TCN milestone in
  `reports/phase5b_tcn_development_milestone_summary.md`, added the exact
  report-ready comparison CSV and a machine-readable milestone manifest.
- Final equal-region macro metrics averaged over six folds and three seeds:
  TCN MAE 3.743637/4.344195/4.689419 and RMSE
  4.994892/5.759804/6.197937 at 1h/3h/6h; frozen FG0 MAE
  3.502104/3.993549/4.317478; persistence MAE
  3.972639/4.793364/5.399151.
- TCN improves on persistence but underperforms FG0 by 6.8968%, 8.7803% and
  8.6148% MAE. It does not meet the predeclared complexity threshold. TCN is
  scientifically complete and closed to post-hoc tuning; FG0 remains the
  leading PM2.5-only candidate pending the frozen GRU baseline.
- Refreshed Master State, Architecture, decisions, limitations and document
  governance. Created the versioned v0.5 report successor with supported TCN
  methodology, setup, results, critical analysis, limitations and
  reproducibility evidence. GRU-dependent final comparison/model-selection
  wording remains explicitly open.
- Documentation task only: no training, checkpoint/scientific-metric/protocol
  change, final-holdout access, commit or push. The final holdout remains sealed
  for scientific evaluation with a recorded byte-level access incident.
- Validation: the report-ready CSV exactly matches the authoritative outer
  metric summary and recomputed deltas; the milestone manifest parses; every
  cited evidence path exists; and the v0.5 DOCX contains the completed TCN
  metrics, provisional GRU wording and exact holdout status. Microsoft Word
  export plus bundled Poppler rendering produced 11 pages, all inspected after
  correcting the running header and table widths. `git diff --check` passes.

## 2026-09-16 - Phase 5B-P1.6B5 TCN aggregation complete

- Continued the completed successor run_ceffc178f5554b5bf5b4: 91 COMPLETE,
  zero pending/running/interrupted/failed. B5 performed zero scientific fits.
  All 364 checkpoint files remain byte-identical; all 423 original run files
  are unchanged or identically published from the original valid partial.
- Recovered the Windows publication partial without recomputing it. Added a
  separate aggregation-only entry point with validated idempotent publication,
  bounded Windows retries, blocked training entrypoints and unchanged guards.
  Historical WinError 5 handle ownership remains unknown; controlled Windows
  child-handle delete-sharing denial reproduces the error.
- Preserved the first recovery attempt's 37 newly inferred cells and failed
  repeat evidence. Restored the frozen deterministic/TF32-disabled inference
  settings and regenerated only those 37 cells plus repeat inference. Original
  17 cells and every checkpoint are unchanged; repeat maximum difference is 0.
- Completed 54 outer cells, 583,200 prediction rows, 972 metric rows and 54
  summary rows. Independent recomputation exactly matches every metric and
  summary row. An idempotent rerun with inference blocked reused all 54 cells.
- Development macro MAE (1h/3h/6h): TCN 3.743637/4.344195/4.689419 versus
  frozen FG0 3.502104/3.993549/4.317478. TCN improves on persistence but is
  worse than FG0 in MAE/RMSE at every horizon. No score-based retuning occurred.
- Validation: 137 tests passed in 26.68 s, including 19 B5 tests; Ruff lint,
  11-file formatting and Python compilation passed. Exact commands, numerical
  evidence and output paths are in the B5 report and eight evidence JSON files.
- Added aggregation module/CLI/tests, the B5 report and evidence; updated these
  three governance logs. Existing production sources, scientific plan, 12 GiB
  RSS ceiling and GRU reservation remain unchanged. Preserved the user's prior
  B4 preflight modification. No holdout access, commit or push occurred.
- Report: reports/phase5b_p1_6b5_windows_metrics_publication_recovery.md.
  Verdict: P1.6B5 TCN AGGREGATION COMPLETE. TCN training and aggregation are
  complete; GRU is not complete. Earlier B4 readiness entries are historical.
  Holdout remains sealed for scientific evaluation with a recorded byte-level
  access incident. No further recovery command is required.

## 2026-09-16 - Phase 5B-P1.6B4 monitor hotfix and no-training continuation readiness

- Fixed retained Windows ctypes type growth by reusing the RSS type/API binding;
  kept WorkingSetSize semantics, heartbeat frequency and the 12 GiB ceiling.
- Added versioned successor `run_ceffc178f5554b5bf5b4` for preserved predecessor
  `run_cb3acf5a487bfdb9b829`. Attests 57 completions and retains all 91 original
  fit IDs; exactly 34 remain (1 interrupted restart, 33 pending). Inheritance
  is transactional, explicitly labelled, idempotent and preserves elapsed cost.
- All 57 original bundles passed checksum, scientific metadata and finite tensor
  schema checks. All 236 attested predecessor durable files and 244 B3-protected
  files excluding the authorised monitor patch remain byte-identical. Original
  data/models/training/scientific/population source files are unchanged; the
  non-monitor orchestration AST is unchanged. Old B2 identity guards still block
  the changed executor; B4 uses a separate compatibility contract and CLI.
- Final no-training preflight passed population (54 stages / 18 reference cells),
  exact runtime/CUDA, disk, budget and state gates. Remaining TCN projection is
  11.715775877 h; preserved GRU is 11.399307111 h; total is 31.796195287 h with
  16.203804713 h margin below 48 h. No score-based decision or reallocation.
- Validation: seven relevant pytest modules, 118 passed in 21.81 s; 20,000-check
  Windows regression has zero retained-type growth; simulated over-12 GiB guard
  raises. Tampering, inheritance/skip/restart, identity and abrupt-WAL tests pass.
  Ruff lint and 17-file formatting check, compileall and git diff --check passed.
  Exact commands and complete file inventory are in the B4 report.
- Created the B4 report, successor preflight/validation JSON, continuation config
  and immutable predecessor attestation; added continuation module/CLI/tests and
  updated historical test fixtures. Preserved prior B3 work and the pre-existing
  modified B2 preflight. No scientific fit, outer evaluation, final-holdout access,
  commit or push. Real successor root remains absent: validated inheritance will
  be materialised only by a future explicitly authorised continuation command.
- Verdict: `P1.6B4 SCIENTIFIC CONTINUATION READY`. The report supplies the exact
  future command; training remains stopped in this task. Holdout remains sealed
  for scientific evaluation with a recorded byte-level access incident.

## 2026-09-15 - Phase 5B-P1.6B3 RSS diagnostic; no correction or resume

- Inspected existing `run_cb3acf5a487bfdb9b829` read-only: 57 COMPLETE,
  1 INTERRUPTED, 0 FAILED, 33 PENDING. Interrupted fit is outer_refit,
  validation_fold_03, horizon 3, seed 20260713; last recorded epoch 10/batch
  1039. Ledger elapsed 31242.489320500055 seconds; including preserved B0
  preparation, global accounting is 31252.00427840004 seconds.
- Identified a genuine application memory leak in the Windows RSS checker:
  every call creates a new ctypes Structure/POINTER type retained globally.
  The ledger records 1,364,548 checks but no numeric RSS samples. A bounded,
  separate no-data/no-training probe of unchanged code retained 20,000 types
  and added 148.855 MiB after GC; a stable-type observer control added zero
  cache entries/RSS over 20,000 calls. Original-run exact RSS is unavailable.
- Frozen counts show the interrupted fit has 303,855 training/10,800 validation
  rows, identical to the preceding three successful fits; successful fold-06
  full-inner fits used 325,425 training rows. No observations were loaded.
- Read-only current identity and all 57 checkpoint bundles pass. The unchanged
  run is structurally resumable; a future monitor fix needs an explicitly
  versioned compatibility treatment because executor code hash is identity-
  bound. Completed fits can remain preserved; no guard was bypassed.
- Proposed only: reuse Windows monitor type/API bindings, retain 12 GiB,
  add numeric telemetry and no-training retention regression checks. No fix,
  scientific fit, resume, final-holdout access, commit or push was performed.
- Created `reports/phase5b_p1_6b3_rss_resource_diagnostic.md` and supporting
  `reports/tables/phase5b_p1_6b3_rss_diagnostic.json`, including all 58 attempted
  fits' best-available check history and explicit limits on inferred RSS.
  Updated these three governance logs; retained the pre-existing modified
  B2 preflight. Production code/config/plan and 245 allowlisted durable
  run/code/config/preflight files are unchanged by SHA-256 verification.
- Validation: bounded ctypes probe, immutable/read-only SQLite extraction,
  existing read-only checkpoint validator, report/JSON consistency,
  `git diff --check` and scoped status review. No scientific/model tests run.
- Verdict: `P1.6B3 RSS CAUSE IDENTIFIED`. Next step is separately authorised
  monitor-only correction and same-run compatibility validation, not resume.

## 2026-09-15 - Phase 5B-P1.6B2 scientific population contract correction

- Continued B1 from the existing uncommitted tree; applied the separately
  authorised bug fix/versioning scope. No scientific training, outer fit,
  failed-run resume, final-holdout access, commit or push.
- Added an independently P1-derived `phase5b_bounded_population_v1` contract
  and successor execution config. The shared read-only certification path
  checks current bounded history, masks, keys, keyed targets, all 54 P1 stages
  and 18 retained FG0 key/target/checksum cells before dry-run readiness and
  before launch preparation. Frozen whole-period hashes remain unchanged.
- Corrected rows: 347,085 per horizon. Maximum issue/target/loader-exclusive
  are December 2 12:00 / 18:00 / 19:00 SGT. All 91 fits and 2730 maximum
  fit-epochs, seeds, model architecture, roles and reservations are unchanged.
- Old run `run_1e686ddb6cd861d97591` is preserved and explicitly non-resumable
  by B2. New deterministic identity: `run_cb3acf5a487bfdb9b829`. Its root is
  absent. The predecessor's 9.514957899984438 preparation seconds remain in
  the conservative budget view without changing the old ledger.
- Real command run: `.venv-neural\Scripts\python.exe
  scripts/run_phase5b_p1_6b_tcn.py dry-run --output
  reports/tables/phase5b_p1_6b2_corrected_preflight.json` (single command).
  Exit 0, population PASS, environment/CUDA/disk/budget PASS, 91 projected
  PENDING / 0 COMPLETE. No scientific ledger or checkpoint was created.
- Tests with `PYTHONPATH=src;scripts` and
  `PYTEST_PLUGINS=phase5b_holdout_guard`: focused population/scientific executor
  files 36 passed; existing deep data/resumability/budget files 52 passed.
  Total 88 passed, no scientific fits. Ruff check, Ruff format --check,
  `python -m py_compile` for the five changed/new Python files, and
  `git diff --check` pass. `git status --short` / `git diff --stat` reviewed.
- B2 files: new `deep/population.py`, creation script, population tests,
  bounded population config, successor execution config, correction report,
  preflight JSON and preservation audit JSON; updated scientific executor,
  its focused tests and these three governance logs. Initial B1 files remain.
- Preservation audit: all 28 allowlisted historical evidence files, including
  seven failed-run files and B1 diagnostics/script, are byte-identical.
  Immutable SQLite inspection reconfirms 91 PENDING, zero attempts and null
  active session. Holdout-bearing containers are excluded from that audit.
- Result: `P1.6B2 SCIENTIFIC POPULATION CONTRACT READY`. See
  `reports/phase5b_p1_6b2_population_contract_correction.md` for full hashes,
  exact validation commands, next dry-run and future launch command.
  Next action requires new explicit scientific-launch authorisation and
  fresh gates. The final holdout remains sealed for scientific evaluation
  with a recorded byte-level access incident; no new holdout access occurred.

## 2026-09-15 - Phase 5B-P1.6B1 population-hash reconciliation

- Continued the 2026-09-14 diagnostic from the existing working tree and
  verified bounded evidence. Initial status before the investigation was clean
  at `4db302b`; continuation retained the diagnostic script and JSON already
  created. The authorised task prohibits correction, launch/resume, scientific
  fitting, outer scoring, final-holdout access, commit and push.
- Classified the failure as `BENIGN CONTRACT-CONSTRUCTION BUG`. P1.6B0 hashes
  the bounded population ending 2024-12-02 12:00 SGT against inherited full
  common-period hashes extending through December 31. It also hashes target
  values alone where the frozen target checksum includes four row keys.
  First h1 difference: 347,085 bounded rows versus 350,615 frozen whole-period
  rows. The hash producer and P1 sequence builder have not subsequently changed.
- The retained 69,595-hour development history exactly matches the preserved
  P1 snapshot: CSV SHA-256 `38c89225d613cc11ea59a9913b9df4b11ca7b6ed0b451e09ee103ed8c84cb750`,
  timestamps, values, masks, all 54 stage records and all 18 outer count/key
  checks. The source loader stayed capped at exclusive
  `2024-12-02T19:00:00+08:00`; no full holdout-bearing container was hashed.
- Read-only ledger/snapshot inspection confirms the failed scientific root
  exists with 0 COMPLETE/RUNNING/INTERRUPTED/FAILED and 91 PENDING, zero attempts,
  null active session and 9.514957899984438 seconds of preparation-only time.
  No checkpoint or scientific output exists; the empty partial directory and
  all seven run files are preserved. No active scientific runner was evidenced.
- Created `reports/phase5b_p1_6b1_population_hash_reconciliation.md`,
  `reports/tables/phase5b_p1_6b1_population_hash_diagnostic.json` and
  `scripts/diagnose_phase5b_p1_6b1_population_hash.py`; added scoped entries to
  this log, `DECISIONS.md` and `KNOWN_LIMITATIONS.md`. The standalone diagnostic
  uses the existing bounded loader/guard and blocks neural model/training imports.
- Proposed only: a versioned bounded identity contract, consistent KEYS+target
  hashing, explicit execution-provenance succession and a shared read-only
  population check in dry-run and launch. No scientific guard, expected hash,
  population, configuration, frozen evidence or run state was corrected.
- Diagnostic validation: three reproduced failing hash comparisons; exact P1
  snapshot/54-stage/18-cell checks pass; over-cap and direct unbounded opens
  rejected before open. First diagnostic CSV parsing used a different timezone
  implementation; restoring the loader's exact timezone object fixed that
  diagnostic-only strict dtype comparison, with no production change.
- Commands: standalone diagnostic captured via subprocess into the JSON;
  safe code/config/metadata hashing; `git status --short`, `git diff --stat`,
  scoped history/blame; SQLite `mode=ro&immutable=1` after no-WAL check.
  `.venv-neural\Scripts\python.exe -m pytest -q tests/test_phase5b_data.py
  -p no:cacheprovider`, with `PYTHONPATH=src;scripts` and
  `PYTEST_PLUGINS=phase5b_holdout_guard`: **22 passed in 1.72 seconds**.
  Scoped Ruff lint/format and diagnostic syntax parsing passed. Synthetic
  scaler tests are diagnostics, not scientific fits. No broad model/pipeline
  or dashboard suite was needed for this diagnostic-only change.
- Verdict: `P1.6B1 POPULATION HASH CAUSE IDENTIFIED`. Scientific execution
  remains blocked pending a separately authorised correction and validated
  preflight. Final holdout remains sealed for scientific evaluation with a
  recorded byte-level access incident; no new access occurred.

- Final verification: report/JSON expected and actual hashes agree; all 13
  recorded safe code/config/manifest hashes are unchanged. All seven failed-run
  file hashes match the pre-documentation snapshot; ledger remains 91 PENDING.
  No Python/Pythonw process remained in the final inventory. `git diff --check`
  passed with line-ending notices only. Final status contains exactly three
  new diagnostic deliverables and these three governance-log changes; no
  tracked scientific source/configuration/data/model/manifest/result changed.

## 2026-09-07 - Phase 5B-P1.6B0 scientific TCN executor / CLI integration

- Read the attached implementation task, complete governance chain and Phase
  5B P0/P1/P1.5/P1.6A evidence. Starting Git status and diffs were clean.
- Added the dedicated `dry-run` / `launch` / `resume` entry point
  `scripts/run_phase5b_p1_6b_tcn.py`, the fail-closed adapter
  `src/pm25_forecasting/deep/scientific.py`, execution contract
  `configs/phase5b_p1_6b_tcn_execution.json`, 15 safe integration tests,
  machine-readable dry-run evidence and the P1.6B0 report.
- Bound execution to TCN / `tcn_01`, 91 fits, 2,730 maximum fit-epochs, plan
  `7ce43090c956332242e87503c1325cd75cb221f0155c8b5d15a294409686cbe0`
  and amended-config raw SHA-256
  `8219887977f35a217f0903605637d5d1a3e29d48a7c2a32e7d88f3cb8d0033ba`.
  Stable identity hash `1e686ddb6cd861d975913761abc825c3f0dd3265678abe624de4ad6690b3f062`
  resolves every launch/resume to `run_1e686ddb6cd861d97591`; reviewed executor
  code is bound by hash `4918b8c285705f33571377202d63a24a43542c051728885e832288ac9f7c5a1c`.
- Reused the P1 training primitive and P1.6A ledger/checkpoint/resume path.
  Added exact plan-bound acknowledgement, a single-process run lease,
  pre-load validation of all fit intervals, a production open-audit holdout
  guard, guarded bounded-development population reconciliation, full-inner
  nonadaptive metrics, family-lock-first outer evaluation and atomic aggregate
  outputs. Input-preparation/evaluation time is charged to the same ledger.
- Dry-run in `.venv-neural`: Python 3.12.10, PyTorch 2.14.0+cu126, CUDA 12.6,
  RTX 4060 Laptop GPU, 7,451,181,056 / 8,585,216,000 VRAM bytes free/total,
  85,248,958,464 bytes (79.394 GiB) disk free, zero complete / 91 remaining,
  budget 40.241531h against 48h with 7.758469h margin. Scientific root absent;
  acknowledgement not supplied; no training or observational read occurred.
- The first sandboxed test/format attempts hit the known Windows temporary-file
  policy. In the normal project environment, the final holdout-guarded focused
  suite passed **80 tests in 11.91 s**. Ruff lint/format, in-memory Python
  compilation and final Git whitespace checks are recorded below.
- No scientific fit, outer-validation evaluation, observational PM2.5 access,
  final-holdout access, commit or push occurred. Another fresh live dry-run is
  mandatory immediately before the user manually invokes `launch`.
- Verdict: `PHASE 5B-P1.6B0 SCIENTIFIC EXECUTOR READY`.

## 2026-09-07 - Phase 5B-P1.6A amended TCN runner preflight

- Read the attached task, complete AGENTS/governance chain, Phase 5B P0/P1/P1.5
  reports, original/amended configs and the requested fit-budget, smoke and
  parameter tables. Starting `git status --short` and `git diff --stat` were
  clean. No observational container was needed for the orchestration task.
- Added `src/pm25_forecasting/deep/orchestration.py`,
  `scripts/run_phase5b_p1_6a_preflight.py`,
  `configs/phase5b_p1_6a_tcn_runner.json`,
  `experiments/manifests/phase5b_p1_6a_tcn_authorised_fit_plan.json`,
  `tests/test_phase5b_runner_resumability.py`, the machine-readable P1.6A
  summary and `reports/phase5b_p1_6a_runner_resumability_preflight.md`.
  Added only generated Phase 5B run directories to `.gitignore`; no frozen
  P0/P1/P1.5 artefact was overwritten.
- Integrated the amended config byte anchor and exact TCN / `tcn_01` schedule:
  plan ID `7ce43090c956332242e87503c1325cd75cb221f0155c8b5d15a294409686cbe0`,
  91 fits = 18 epoch-selection + 18 full-inner + 54 outer refits + one repeat,
  with folds 01-06, horizons 1/3/6, fixed seeds, 30 epochs per fit and 2,730
  maximum fit-epochs. Repeated generation produced identical order and IDs.
- Implemented a WAL/`synchronous=FULL` SQLite ledger, JSON snapshots, full
  runtime/package binding, fit/config/data identities, cumulative runtime,
  atomic checkpoint-directory publication, completion-marker member hashes,
  completed-fit validation/skip, partial quarantine/same-ID restart, terminal
  failure records, crash-after-publish recovery and strict environment/config
  mismatch rejection. Scientific execution is blocked by default until a
  separately authorised P1.6B task.
- Integrated the 2h per-fit, 12 GiB RSS, 5 GiB new-run, 48h global and reserved
  GRU guards. Starting preflight was 0 complete / 91 remaining, 28.842224h TCN,
  11.399307h GRU reservation, 40.241531h projected total and 7.758469h margin.
  Disk was 92,828,803,072 bytes (86.454 GiB) free versus a 10 GiB start
  requirement, 5 GiB maximum new artefacts and 5 GiB post-run floor: PASS.
- Ran three separate development-only processes under plan ID
  `f986137fe3f8edaaf2fbfed70e1ac65d76cf2f5130bd51225f617a1aab54fab1`:
  process 1 completed 1/3 and stopped; process 2 skipped 1 and completed 2;
  process 3 completed none and skipped all 3. Final ledger: 3 COMPLETE and
  zero pending/running/interrupted/failed. Jobs wrote tiny deterministic JSON
  only: no model/data import, observational read, outer evaluation or holdout.
- Initial sandboxed pytest/formatter operations hit the known Windows temp/file
  policy. The approved normal-environment test exposed a Windows RSS `ctypes`
  signature defect and failed-fit resource-order defect; both were corrected.
  Added further scientific-execution and epoch-accounting fail-closed checks.
- Validation: with `PYTHONPATH=src;scripts` and
  `PYTEST_PLUGINS=phase5b_holdout_guard`, `.venv-neural\Scripts\python.exe -m
  pytest -q tests/test_phase5b_runner_resumability.py
  tests/test_phase5b_budget_amendment.py tests/test_phase5b_data.py
  tests/test_phase5b_models.py` passed **65 tests in 9.30s**. Scoped Ruff lint
  and format checks passed; Python compile checks passed. Final
  `git diff --check`, `git status --short` and `git diff --stat` are recorded
  below after all documentation edits. No commit or push.
- Outer score-like result fields and plan/seed mutation flags are rejected;
  all 91 valid checkpoints must be family-locked before score release. No
  scientific fit or accuracy result, scientific outer-validation evaluation,
  final-holdout read/hash/score/semantic enumeration, weather acquisition,
  model/frozen-result modification or P1.6B start occurred. Holdout remains
  sealed for scientific evaluation with its recorded byte-level access incident.
- Verdict: `PHASE 5B-P1.6A LONG-RUNNER READY`. P1.6B is technically ready from
  the runner/resume/resource perspective, but still requires its own explicit
  execution authorisation and a fresh live disk/budget check.

## 2026-09-06 - Phase 5B-P1.5 compute-budget adjudication

- Read the attached task, complete AGENTS/governance chain, original Phase 5B
  protocol/config and both contract tables, completed P1 report and all three
  P1 tables. Starting `git status --short`, `git diff` and `git diff --stat`
  were clean. No observational or scientific prediction payload was needed.
- Created `reports/phase5b_p1_5_compute_budget_adjudication.md`,
  `reports/tables/phase5b_p1_5_amended_training_budget.csv` (24 rows),
  `configs/phase5b_deep_temporal_amended.json` and the metadata-only
  `tests/test_phase5b_budget_amendment.py`; added narrow entries to these three
  governance logs. Original P0/P1 metadata bytes are hash-anchored and preserved.
- Froze tcn_01/gru_01, 30 epochs, 91 fits each; retained six folds, horizons
  1/3/6, both inner stages, all three outer seeds and the exact promotion rules.
  Original training proxy is 109.597706h; amended training is 30.593225h;
  with 25% plus 2h allowances the plan is 40.241531h, leaving 7.758469h.
  TCN is first (28.842224h), then separately authorised GRU (11.399307h).
- Scientific compromise: no architecture sweep and a lower epoch ceiling;
  possible undertraining remains explicit. The full family is locked before
  outer score release. Outer performance cannot change any allocation,
  candidate, seed, hyperparameter or continuation decision.
- Initial metadata read used Windows' default GBK and failed on UTF-8 config
  text; explicit UTF-8 resolved it before output generation. Ruff's in-place
  formatter hit a filesystem access denial; its formatted stdout was applied
  through workspace apply_patch instead. A rejected same-file delete/add
  formatting patch made no changes; a normal update patch resolved it.
  No escalation or dependency change was needed.
- Validation commands: `.venv\Scripts\python.exe -m pytest -q
  tests/test_phase5b_budget_amendment.py -p no:cacheprovider` (16 passed);
  `.venv\Scripts\python.exe -m ruff check --no-cache
  tests/test_phase5b_budget_amendment.py`; Ruff scoped format check with
  `--no-cache` (the initial cached check hit a cache-directory access denial);
  `git diff --check`; `git status --short`; `git diff --stat`.
  Metadata tests read no observational containers and import no model/trainer.
  Training/pipeline/dashboard runs are inapplicable to this amendment-only
  task. Final validation: 16/16 tests passed in 0.15s; scoped lint and format
  checks passed; git diff --check passed with line-ending notices only;
  status contains exactly the four new outputs and three additive governance
  updates; protected tracked paths have no diff. All eight original P0/P1
  metadata hashes match, all 24 budget rows reconcile, and new-file whitespace
  checks passed. Git diff --stat excludes untracked outputs, as expected.
- Verdict: `PHASE 5B TRAINING BUDGET CONDITIONALLY READY`. Proposed next task
  is separately authorised P1.6: integrate/test the amended scientific runner
  and limits, then TCN only, 91 fits / at most 2730 fit-epochs / 28.842224h.
  Sustained resource re-estimation and the persisted global 48h watchdog must
  preserve the GRU reservation. Do not use the old smoke CLI as this runner.
- No scientific training/refit, outer-score-based decision, final-holdout
  read/hash/score, observational-data/model/frozen-manifest change, commit or
  push occurred. Holdout remains sealed for scientific evaluation with its
  recorded byte-level access incident.

## 2026-09-06 - Phase 5B-P1 neural implementation validation

- Continued from the existing uncommitted working tree without reverting or
  reinstalling. Inspected status/diff, all Phase 5B-P1 source/tests, the
  preflight run and the completed `20260906T030416` CUDA smoke run. Both
  authorised fits had completed before interruption: `tcn_01`, then `gru_01`.
- Preserved the isolated `.venv-neural` environment: Python 3.12.10, PyTorch
  2.14.0+cu126, CUDA 12.6, cuDNN 91002, RTX 4060 Laptop GPU and NVIDIA driver
  616.56. `pip check` passed; no reinstall or redesign occurred.
- Real-data preflight passed all 18 FG0 fold/horizon population/target/checkpoint
  identity checks and all 54 epoch/inner/outer chronology/embargo checks after
  normalising the equivalent `UTC+08:00` and `Asia/Singapore` timezone dtypes.
  Exact instants and targets already matched.
- Ran exactly two smoke fits: horizon 1, seed 20260713, 10,240 chronological
  training rows, batch 256, at most two epochs. Both produced finite loss and
  gradients, exact deterministic repeated inference, exact save/load results,
  CPU fallback inference, parameter/checkpoint sizes and latency/RSS/VRAM
  measurements. No smoke MAE was published or used for selection.
- Created `reports/phase5b_p1_neural_implementation_validation.md` and the
  machine-readable benchmark, model-parameter and verdict tables under
  `reports/tables/`. Run-level checkpoints/logs remain in the ignored
  timestamped experiment directory.
- All six frozen candidates build below 200,000 parameters. The smallest TCN
  projects to 78.36 hours for 163 largest-fold 60-epoch fits, while the smallest
  GRU projects to 31.24 hours. These are limited linear estimates. Because the
  TCN estimate exceeds the frozen 48-hour ceiling and wider configurations are
  unmeasured, verdict is `PHASE 5B-P1 IMPLEMENTATION CONDITIONALLY READY`.
- Validation: 35/35 focused neural tests passed. The full repository collection
  under the opt-in holdout guard produced 251 passes and 37 explicit blocks
  before legacy whole-container reads/hashes. The exact holdout-safe remainder
  then passed 251 tests: 228 in the main selection and 23 additional Phase 4B
  tests. Complete Ruff lint and the eight-file P1 formatter check passed; a
  full formatter check identified 52 older nonconforming files that were left
  unchanged. Both Python environments passed `pip check`, and the P1 JSON/CSV
  evidence validation passed.
- No full search, 326-fit programme, XGBoost refit, scientific forecast result,
  final-holdout read/hash/score, Vision, deployment, Raspberry Pi, ThingsBoard,
  commit or push occurred.

## 2026-09-05 - Phase 5B-P0 deep temporal protocol freeze

- Completed the research-design-only protocol for **Short-Horizon Regional
  PM2.5 Concentration Forecasting in Singapore**. Read current governance in
  order, corrected Phase 2/3 evidence, nested FG0 source code/manifests/tables,
  current replay/Streamlit/D1 status, D3A and the holdout-incident adjudication.
  Starting `git status --short` was clean.
- Created `reports/phase5b_deep_temporal_protocol.md`, declarative
  `configs/phase5b_deep_temporal.json`,
  `reports/tables/phase5b_model_comparison_contract.csv` (72 model/fold/horizon
  rows) and `reports/tables/phase5b_hyperparameter_budget.csv` (six explicit
  candidate rows). Updated only these three governance logs alongside them.
- Froze joint five-region 168h PM2.5/mask sequences ending at `t-1`, fixed
  region/calendar fields, three pooled direct horizon models per family,
  training-only scaling, six corrected nested outer folds, a 30-day epoch tail
  inside inner training, full-inner refits before 90-day inner selection, and
  three fixed outer seeds. TCN precedes GRU; total ceiling is 326 fits including
  two repeats, with no Cartesian sweep or XGBoost refit. Defined MAE-led
  promotion/stop rules and separate size/latency/RAM/startup reporting.
- Used current primary-source browsing for TCN/GRU, forecast evaluation,
  scaling and nested validation. Source dates, supported claims, access dates,
  peer-review status and access constraints are in the report. Stable PyTorch
  documentation returned redirect-only bodies; versioned 2.8 API documentation
  was reviewed without claiming it is the current installed/latest release.
- Read only the first-inner-training prefix of the existing development-only
  FG0 reference for an input-correlation diagnostic: 271,445 rows, three
  columns, 54,289 hourly positions per region, no outer-validation observations.
  Pairwise lag correlations at 168h are approximately 0.24-0.30. No model or
  training result was generated. No raw/processed holdout-bearing container
  was opened or hashed; the existing source checksum was cited as frozen
  lineage rather than recomputed.
- Read-only `importlib.util.find_spec('torch')` returned absent. No dependency
  was installed or changed. Verdict: `PHASE 5B PROTOCOL CONDITIONALLY READY`.
  The remaining conditions are neural environment/resource preflight and
  implementation-level leakage, scaler, row and retained-reference validation.
- A sandboxed Python file-write attempt returned `PermissionError` before
  creating the config. Used workspace `apply_patch` successfully for all
  outputs instead; no escalation or user approval was needed. An initial
  metadata validator included the historical ALL-horizon summary in a check
  intended for the report's three horizon rows; the selector was corrected,
  with no scientific value or protocol changed.
- Validation commands: inline Python standard-library JSON/CSV/metadata audit;
  bounded pandas lag-correlation diagnostic; `git diff --check`;
  `git status --short`; scoped `git diff --stat` and protected-path review.
  Final outcomes are recorded below. Full training/pipeline/dashboard tests
  are deferred to implementation, since this task changes no executable code
  and explicitly prohibits model training.
- No training/refitting, weather acquisition, Vision, deployment extension,
  holdout access, commit or push occurred. Existing frozen scientific results,
  models, manifests, hashes and code remain unchanged. Holdout status remains
  sealed for scientific evaluation with a recorded byte-level access incident.
- Proposed next task, requiring separate authorisation: **Phase 5B-P1 —
  Implement and validate the frozen sequence pipeline, then run the bounded
  TCN development experiment** (163 fits only after pre-training gates).
  GRU execution is a separate Phase 5B-P2 task under the unchanged protocol.
- Final metadata validation passed: valid JSON; 72 unique comparison records;
  six exact candidate records; all 18 frozen fold/horizon dates, row counts and
  row/target lineage anchors; 54 distinct epoch-prefix/inner/outer embargo
  checks; 730-day prefix minima; holdout timestamp exclusion; 253-position TCN
  receptive field; 326-fit/19,560-fit-epoch arithmetic; and exact six-decimal
  transcription of all three-horizon reference metrics. These are protocol
  checks, not completed runtime leakage tests or training results.
- `git diff --check` passed with line-ending notices only. Git status contains
  exactly the four intended new protocol artefacts and three additive-only
  governance changes. Protected tracked paths (`data/`, `models/`,
  `experiments/`, `src/`, `scripts/`, `tests/`, dependency files), old configs,
  frozen reports and old tables have no changes. No commit or push was made.

## 2026-09-04 - Phase 5A-P0.1 update-provenance resolution

### Official-source findings and verdict

- Rechecked the five official historical collections: each still has nine
  annual children ending in 2024; no 2025 or 2026 annual station archive is
  currently published.
- Inspected the current embedded OpenAPI specification and live point-response
  schemas for air temperature, relative humidity, rainfall, wind speed and wind
  direction. Every response exposes observation timestamps but no per-record
  update/publication/revision timestamp.
- Distinguished dataset metadata `createdAt`/`lastUpdatedAt` and HTTP retrieval
  `Date` from record availability. Neither can satisfy the frozen
  `reading_update_timestamp <= issue_time` test.
- Reviewed supported data.gov.sg dataset APIs and the Dataset History feature.
  The public interfaces expose current data/current metadata and ingestion
  update dates, but no old-version download or historical-as-of query.
- Route A verdict: `NOT CURRENTLY AVAILABLE`. Route B verdict: `NOT AVAILABLE`.
  Route C is needed only as a proposed, separately authorised development bridge
  and was not run.
- Final verdict: `PHASE 5A UPDATE PROVENANCE UNRESOLVED`. Acquisition and
  weather-enhanced final evaluation remain blocked; the final holdout remains
  sealed.

### Outputs

- Created `reports/phase5a_update_provenance_resolution.md`.
- Created `reports/phase5a_official_data_enquiry_draft.md`; it was not sent.
- Created `reports/tables/phase5a_update_provenance_routes.csv`.
- Updated `DECISIONS.md`, `KNOWN_LIMITATIONS.md`, and `PROGRESS.md` with the
  current gate result.

### Scope and current blockers

- No weather archive was downloaded; no raw data, frozen manifest, model,
  configuration, or frozen scientific result was modified; no bridge experiment
  or model run occurred.
- Python environment remains resolved: Python 3.12.10 and `pip check` passed.
- Archive portability remains resolved from the prior verified patch: 40/40
  files resolve and 40/40 sizes match; frozen hashes were not recomputed.
- D: had 63.99 GiB free, below the unchanged 70 GiB minimum / 75 GiB recommended
  acquisition start floor. The two remaining Phase 5A blockers are update
  provenance and storage.

### Validation

- `git diff --check`: passed; Git emitted line-ending notices only.
- `git status --short`: exactly the three intended governance logs are modified
  and the two new reports plus one new source-audit table are untracked.
- `git diff --stat`: three tracked documentation files changed with 80
  insertions before this validation note; untracked outputs are listed by
  status rather than by `git diff --stat`.
- The new route CSV parsed successfully as three records with the required ten
  columns.
- Read-only raw-weather inventory remains 40 CSVs, 43,792,958,257 bytes, and
  zero `.part` files. No bulk acquisition occurred.
- Protected-path audit found no changes under `data/`, `models/`, `configs/`,
  `experiments/`, `src/`, `scripts/`, or `tests/`. The only new
  `reports/tables/` file is the intended P0.1 source-audit route table.

## 2026-09-04 - Weather archive portability patch

### Root cause and implementation

- Confirmed that the only failing test dereferenced the frozen Phase 3.3A
  manifest's historical school-PC absolute `raw_path` values directly after the
  validated 2017-2024 archive had moved with the repository to the personal PC.
- Added a reusable fail-closed resolver in the weather-ingestion module. It uses
  an existing absolute manifest path directly; otherwise it rebases only the
  `data/raw/weather/...` suffix under the current repository root.
- Rebased paths are rejected when the required suffix is absent, traversal
  escapes the repository weather root, or the resolved file is missing. No
  alternate-directory or filename search is performed.
- Updated archive validation and the manifest/QC reconciliation test to use the
  resolver while retaining and asserting the original manifest path string.
- Added temporary-fixture tests for direct absolute resolution, portable
  rebasing, malformed paths, traversal and missing rebased files.

### Provenance and scope

- The frozen `weather_bulk_download_manifest.json` remains unchanged, including
  its historical absolute paths, checksums, record counts, timestamps and
  status fields.
- All 40 manifest entries resolve to current repository files, and all 40 file
  sizes match `actual_size_bytes`. This portability check did not recompute the
  40 archive SHA-256 hashes; it only confirmed the existing manifest fields are
  non-empty, as required by the reconciliation test.
- No raw weather data, configuration, feature engineering, scientific result,
  frozen phase report, model or final-holdout content was changed or accessed.
- The personal-PC Python 3.12 environment and frozen-manifest portability
  blockers are resolved. Phase 5A acquisition remains blocked by unresolved
  2025-2026 record-level update provenance and the predeclared storage floor,
  and it still requires separate authorisation.

### Validation

- Focused weather bulk-ingestion suite: 18/18 passed.
- `.venv\Scripts\python.exe -m pytest -q`: 203/203 passed.
- `.venv\Scripts\python.exe -m pip check`: `No broken requirements found.`
- `.venv\Scripts\python.exe -m ruff check src scripts tests`: passed.
- The frozen manifest retained SHA-256
  `d17537abad7497c81fb38caa422e51db77b9586f0cb87ce4da9fb3fcf37d0ada`
  before and after the patch. Final Git and protected-path checks passed as
  recorded in the task handoff.

## 2026-09-04 - Project Master Consolidation v1.0 repository integration

### Current governance and phase status

- **Project Master Consolidation v1.0:** `COMPLETE`.
- **Research Architecture v2.1:** `COMPLETE / FROZEN PLANNING ARCHITECTURE`.
- **Phase 5A-P0:** `COMPLETE`.
- **Phase 5A acquisition:** `BLOCKED`.
- **Phase V0:** `NOT STARTED`.
- **Phase 5B:** `NOT STARTED`.
- **Phase 5C:** `CONDITIONAL / NOT STARTED`.
- **Phase 5D:** `PLANNED`.
- **Phase 5E:** `OPTIONAL`.
- **Phase 6 final holdout:** `SEALED`.

The four current Phase 5A acquisition blockers are:

1. Authoritative 2025-2026 record-level update/provenance semantics remain
   unresolved for the real-time API route.
2. The personal-PC project environment has not been rebuilt under the required
   Python 3.11-<3.13 range.
3. Frozen acquisition-manifest absolute paths refer to the former school-PC
   location and must not be edited in place.
4. Current disk free space is below the predeclared safe start floor for Phase
   5A acquisition and QC.

### Documentation integration

- Accepted `PROJECT_MASTER_STATE.md`, `DOCUMENT_AUTHORITY_MATRIX.md`,
  `DOCUMENT_REGISTER.md` and the existing consolidation report as the current
  documentation-only master-governance layer.
- Updated `AGENTS.md` with the mandatory governance read order, separated the
  completed/core-foundation RQs from the four authoritative forward-looking
  RQs, and reconciled Phase 5B TCN/GRU planning with the separate-authorisation
  boundary.
- Added concise governance links to `README.md` and recorded the authority
  hierarchy in `DECISIONS.md`.
- Preserved historical Proposal, Report, PPT and legacy project-material files.
  Future human-facing versions must be versioned successors.

### Scientific boundary

- No model was trained or changed; no data, experiment result, manifest, hash
  or scientific CSV table was modified; no weather or imagery was acquired.
- Phase 5A acquisition, Phase V0, Phase 5B and Edge AI were not started.
- The final holdout was not accessed or scored and remains `SEALED`.

### Validation

- `git diff --check`: passed; Git emitted line-ending notices only.
- `git status --short`: only the four intended tracked governance documents
  are modified. The supplied master files, consolidation/preflight reports and
  pre-existing `PROJECT_DOCUMENT_INVENTORY.txt` remain untracked and untouched.
- `git diff --stat`: four tracked files changed; documentation only.
- Protected-path audit: no tracked change under `configs/`, `experiments/`,
  `data/`, `src/`, `tests/`, `models/` or `reports/tables/`; no frozen phase
  report was modified.

## 2026-09-04 - Research Architecture v2.1 migration

### Scope and status

- Completed the documentation-only **Research Architecture v2.1 — Advanced AI,
  Vision, Deep Learning and Edge-AI Integration** migration for **Short-Horizon
  Regional PM2.5 Concentration Forecasting in Singapore**.
- Preserved the canonical supervised time-series regression task, continuous
  PM2.5 target, five regions, 1h/3h/6h horizons and derived-trend boundary.
- Preserved persistence, XGBoost `FG0_PM25` and XGBoost `FG_WIND` as **Model A —
  Classical Leakage-Safe Reference**, with Scenario B, `LATENCY_T_MINUS_2`,
  manifests, hashes and completed development evidence unchanged.
- Defined four architecture layers, the Phase V0 visual feasibility gate, Phase
  5B TCN/GRU baselines, conditional Phase 5C multimodal vision, deterministic
  Phase 5D routing and optional Phase 5E graph study.
- Integrated the supervisor's on-device inference suggestion as a feasibility-first
  Edge AI deployment track with host/edge inference modes and `ONLINE`, `OFFLINE
  EDGE` and `STALE` states.
- Kept Phase 5A and Phase V0 not started, Phase 5C conditional/not started and
  Phase 6 sealed until the complete strategy is frozen.

### Files changed

- Created `RESEARCH_ARCHITECTURE.md`.
- Created `reports/research_architecture_v2_1_migration_report.md`.
- Updated `AGENTS.md`, `README.md`, `DEPLOYMENT_SCOPE.md`, `PROGRESS.md`,
  `DECISIONS.md`, `KNOWN_LIMITATIONS.md`,
  `docs/iot_deployment_architecture.md`, `docs/historical_replay_spec.md` and
  `docs/iot_evaluation_plan.md`.

### Validation

- `git diff --check`: passed; Git emitted line-ending notices only.
- `git status --short`: nine tracked planning/documentation files modified and
  two new documentation files untracked.
- Protected scientific-path audit: no change under `data/`, `models/`,
  `experiments/`, `configs/`, `src/`, `scripts/` or `tests/`; no existing
  scientific report/result was modified. The only new file under `reports/` is
  the required migration report.
- Required-term audit: confirmed Model A, V0 PASS/FAIL, Phase 5B/5C/5D/5E,
  TCN/GRU, host/edge modes, operational states, stop rules and sealed Phase 6.
- Git history check: commit `ca199b7` remains present as the D0 IoT architecture
  freeze.

### Scientific boundary and next action

- No model was trained or changed; no data were acquired or changed; no
  experiment result, manifest or hash was changed; and the final holdout was not
  accessed.
- Stop after this architecture migration. Phase 5A, Phase V0, TCN/GRU training,
  imagery acquisition, orchestrator implementation and edge inference all
  require separate authorisation.

## 2026-08-13 - Deployment Track D0 IoT architecture freeze

### Scope and status

- Completed documentation-only **Deployment Track D0 — IoT Architecture Freeze** for **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**.
- Preserved the project as supervised time-series regression. The IoT component is a separate engineering deployment proof-of-concept, not a modelling task, new experiment, monitoring network or accuracy claim.
- Froze the flow from official observations through existing leakage-safe preprocessing and the frozen forecasting pipeline to a forecast service, MQTT/API transport, five virtual regional deployment nodes, one physical PM2.5 Forecast IoT Terminal, Streamlit, and an optional simplified ThingsBoard view.
- Defined the five virtual nodes as logical delivery endpoints, not virtual sensors or monitoring stations. Environmental observations are not simulated; only communication, endpoints and message transport are simulated.
- Defined a QoS 1 regional MQTT topic/payload proposal, idempotent deduplication key, LIVE-mode design boundary and issue-time-safe historical replay that excludes the sealed final holdout.
- Separated scientific ML evaluation from IoT delivery/display evaluation and froze the D0-D4 deployment sequence without renumbering scientific phases.

### Files changed

- Created `DEPLOYMENT_SCOPE.md`.
- Created `docs/iot_deployment_architecture.md`.
- Created `docs/historical_replay_spec.md`.
- Created `docs/iot_evaluation_plan.md`.
- Updated `README.md`, `PROGRESS.md`, `DECISIONS.md` and `KNOWN_LIMITATIONS.md` only as current human-facing planning documents.

### Validation

- `git diff --check`: passed.
- `git status --short`: exactly four scoped planning files modified and four D0 documentation files untracked/created.
- `git diff --stat`: four tracked planning files, 74 insertions and zero deletions before this validation record; new untracked documents are reported separately by status.
- Protected-path diff audit: no changes under `data/`, `models/`, `experiments/`, `reports/`, `configs/`, `src/`, `scripts/` or `tests/`.
- Additive-only planning diff audit: zero deleted lines in `README.md`, `PROGRESS.md`, `DECISIONS.md` and `KNOWN_LIMITATIONS.md`; therefore no existing frozen identifier or scientific-phase record was rewritten.
- Required-term/schema audit: all five regional topics, required payload fields, QoS 1, deduplication key, replay warning, simulation boundary, evaluation boundary and Phase 5A statement are present.

### Scientific boundary and next action

- No model was retrained; no model parameter, frozen identifier, manifest, hash or prediction result was changed; no weather data were acquired; and the sealed final holdout was not accessed or evaluated.
- D0 stops at documentation. MQTT, ESP32, production live ingestion and Phase 5A were not implemented.
- The next scientific phase remains **Phase 5A — 2025–2026 Weather Acquisition and QC Gate**, under separate authorisation.
- The next deployment phase is **D1 — Virtual Regional Nodes + MQTT**, also under separate authorisation.

## 2026-08-12 - Project identity and terminology migration

### Scope

- Froze the canonical identity as **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore** with the subtitle **Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**.
- Confirmed that the primary task is time-series regression of future regional PM2.5 concentration in µg/m³ for 1h, 3h and 6h horizons across five regions.
- Treated trend labels as interpretations derived from continuous forecasts and high-PM2.5 event metrics as secondary regression-output evaluation, not a separate classification model.
- Audited all 591 files tracked at the start of the migration, including text inside tracked DOCX, PDF and PPTX artefacts.
- Preserved historical proposal, PDF and opening-presentation artefacts and all frozen scientific identifiers; current terminology changes use active text files or new-version document copies.

### Outputs and verification

- Created `PROJECT_IDENTITY.md`, `docs/TERMINOLOGY.md`, `reports/tables/project_identity_legacy_term_audit.csv` and `reports/project_identity_migration_report.md`.
- Updated active repository descriptions and project-task wording without changing executable behaviour.
- Recommended GitHub description: "Leakage-safe 1h/3h/6h regional PM2.5 concentration forecasting for Singapore using pooled XGBoost, rolling validation and availability-aware weather features."
- `.venv\Scripts\python.exe -m pytest -q`: 198/198 passed.
- `.venv\Scripts\python.exe -m ruff check src scripts tests`: passed.
- `.venv\Scripts\python.exe -m compileall -q src`: passed.
- `git diff --check`: passed after one Markdown trailing-space marker was removed.
- Confirmed zero tracked diffs under `data/`, `models/`, `configs/` and `experiments/manifests/`; existing scientific tables were unchanged.
- SHA-256 checks for the tracked v0.3 report, historical proposal DOCX/PDF and historical opening PPTX matched their pre-migration values.
- Exact DOCX text comparison confirmed that the two versioned successors contain only the declared terminology/version replacements. Visual PNG QA was unavailable because LibreOffice was not installed and a hidden Microsoft Word PDF export timed out; this limitation is recorded in the migration report.
- No model was retrained, no experiment was rerun, no new data was acquired and the final holdout remained sealed.
- Validation results are recorded in `reports/project_identity_migration_report.md`.

## 2026-07-29 - Phase 4B-C credibility and proposal-alignment patch

### Frozen-state and correction audit

- Re-read the authoritative root `AGENTS.md`, attached Phase 4B-C request, project logs, every required Phase 4B report/config/manifest/source/test file, all 21 `phase4b_*.csv` tables, and every ignored Phase 4B artefact through its manifest path.
- Revalidated exactly 194,400 frozen prediction rows, ordered population hash `a1ab5d2f0e3ed63aac58501ab078c52de6a607d882884b9a57176f5763f79f18`, horizons 1/3/6, folds 01-06, five regions, FG0_PM25/FG_WIND prediction lineage, FG_WIND candidate, Scenario B, `LATENCY_T_MINUS_2`, and PM2.5 SHA-256 `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.
- Hash-verified all 41 ignored Phase 4B artefacts and confirmed every original Phase 4B report, table, manifest, figure/checkpoint/artifact, implementation and test file remained unchanged before versus after the patch.
- Found that Phase 4B candidate blocks were individually fold-bounded, but were pooled across folds before global sampling. Thus no individual block crossed a fold boundary, yet replicates did not independently preserve each fold's issue-time count.
- Added a separate Phase 4B-C bootstrap that samples overlapping contiguous blocks independently inside each fold, truncates only the final block, uses each issue-time draw jointly across five regions, preserves target/FG0/FG_WIND row pairing, concatenates all six folds, and uses 1,000 fixed-seed repetitions.
- Corrected 24h bootstrap mean/95% interval values were: 1h `-0.026328 [-0.034490, -0.018011]`, 3h `-0.036897 [-0.045547, -0.028770]`, and 6h `-0.023429 [-0.034192, -0.012558]`. Corrected 168h values were: 1h `-0.026062 [-0.034026, -0.017409]`, 3h `-0.037229 [-0.046523, -0.029436]`, and 6h `-0.023499 [-0.035444, -0.011771]`. All proportions below zero were `1.0`.

### Proposal alignment and diagnostics

- Added the fixed proposal-aligned event `observed PM2.5 > 55 µg/m³` without threshold optimization. Support was 90/64,800 rows (`0.1389%`) at each horizon.
- Fixed-55 precision/recall/F1 were: persistence `0.6333/0.6333/0.6333`, FG0 `0.8222/0.4111/0.5481`, FG_WIND `0.8182/0.3000/0.4390` at 1h; persistence `0.5556/0.5556/0.5556`, FG0 `0.6875/0.1222/0.2075`, FG_WIND `0.7407/0.2222/0.3419` at 3h; persistence `0.5000/0.5000/0.5000`, FG0 `0.8462/0.1222/0.2136`, and FG_WIND `undefined/0.0000/0.0000` at 6h because FG_WIND issued no fixed-55 positives.
- Continuous-score Average Precision was persistence/FG0/FG_WIND `0.5890/0.6291/0.6041` at 1h, `0.4137/0.5398/0.5200` at 3h, and `0.2988/0.3673/0.3331` at 6h.
- Retained Phase 4B training-derived events as `TRAINING_RELATIVE_P90_EVENT` and `TRAINING_RELATIVE_P95_EVENT`, explicitly distinct from the fixed-55 event.
- Relabelled the outer-validation FG_WIND-error-conditioned top tail as `POST_HOC_FG_WIND_CONDITIONED_ERROR_TAIL`; it is retained only to characterize FG_WIND worst cases and is not evidence of comparative model superiority.
- Corrected calibration wording: 194,400 unique fold-horizon calibration row instances per execution; the same population was processed twice; 388,800 is computational row executions, not independent observations.
- Clarified that calibration scores use pre-tail models while frozen outer-validation point forecasts use complete outer-training models. The models are not identical; the outputs are transfer-calibrated empirical residual bands without formal split-conformal finite-sample guarantees under serial dependence, non-exchangeability or shift.
- Executed low-wind diagnostics from the frozen issue-time-safe wind column using unchanged Phase 4 bins. In `[0,2)` knots, FG_WIND-minus-FG0 MAE was `-0.0998`, `-0.0836`, and `-0.0496` at 1h/3h/6h. Missing-wind rows remained separate. North still has zero usable local wind.
- Rainfall diagnostic status: `RAINFALL FAILURE-SLICE PATCH NOT EXECUTABLE FROM FROZEN ARTEFACTS`; no frozen predeclared evaluation-only rainfall stratifier exists, and this does not block the patch.
- Added horizon-specific month/fold drift tables. Fold 02 90% coverage was `83.83%/83.19%/82.60%` at 1h/3h/6h and coincided with higher targets, nonzero fixed-55 prevalence, more rapid rises and smaller calibration quantiles. Fold 03 coverage was `96.54%/97.00%/97.58%` and coincided with lower targets, zero fixed-55 events, fewer rapid rises and larger quantiles. No causal drift mechanism is claimed.
- Preserved the exact North missing-path limitation and Central frozen-mapping dependency. FG_WIND remains frozen; the Phase 4B scientific verdict remains `RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT`.

### Outputs and verification

- Created the required Phase 4B-C config, isolated runner/evaluation module, focused test file, input/output manifests, package freeze, four reports and twelve tables. Original Phase 4B evidence was not overwritten.
- Patch verdict: `PHASE 4B BOOTSTRAP CORRECTION REQUIRED AND COMPLETED`.
- `pytest -q`: 198/198 passed.
- `unittest discover -s tests -v`: 140/140 passed.
- Ruff: passed.
- Python compilation: passed.
- `pip check`: passed (`No broken requirements found`).
- Final `git diff --check`: passed; Git emitted line-ending notices only.
- No forecasting model was refitted, no parameter/feature/model selection occurred, SHAP was not rerun, no 2025-2026 weather was acquired, and the final holdout remained sealed.

### Exact recommended next phase

- Stop after this patch. When separately authorised, the exact next phase remains the checksummed 2025-2026 weather acquisition and QC gate required before any weather-enhanced final-holdout evaluation. Do not open the final holdout until that gate passes.

## 2026-07-29 - Phase 4B failure analysis and empirical residual uncertainty

### Frozen scope and execution

- Revalidated the complete Phase 3.3B-1/2/2A and Phase 4 lineage before analysis: 96-feature FG0 hash `9fba69ac...f74b4`, 114-feature FG_WIND hash `051c56b6...e81d2`, fixed `xgb_p03_deeper_regularized`, Scenario B, `LATENCY_T_MINUS_2`, folds 01-06, horizons 1h/3h/6h and PM2.5 SHA-256 `463bc213...e2a69` all passed.
- Hash-validated and reused the exact Phase 3.3B-2 outer predictions for persistence, FG0 and FG_WIND over 194,400 rows. No primary outer model was refit and no weather-missing row was dropped.
- Derived concentration and ramp thresholds independently for every fold/horizon from outer-training rows only. Applied the fixed A-D wind-availability strata, deterministic worst-case selection and 90th/95th percentile training-derived event definitions.
- Trained the prescribed p03 FG_WIND calibration model before each 90-day outer-training tail with six purged issue hours. Produced 36 atomic checkpoints (18 fold/horizon models × two independent runs); run-to-run calibration predictions, quantiles, interval bounds and verdict were identical within `1e-12` (maximum differences `0.0`).
- Initial calibration generation/resume invocation: 328.4 seconds (nine checkpoints reused after a safe timeout/resume). The quality gate then exposed and corrected NaN ramp thresholds caused by a small number of missing outer-training lag references; only finite training-ramp rows now define thresholds and the missing-reference counts are explicit. Two complete corrected checkpoint-resume runs took 99.3 and 97.7 seconds, reused all 36 calibration checkpoints, and retained the same verdict.

### Scientific findings

- FG_WIND MAE was `3.475564`, `3.957098` and `4.294213` µg/m³ at 1h/3h/6h, improving on FG0 by `0.026540`, `0.036451` and `0.023265` µg/m³. Both 24h- and 168h-block bootstrap intervals stayed below zero at every horizon, but this remains dependence-aware empirical uncertainty rather than a formal significance proof.
- Primary symmetric 80%/90%/95% aggregate coverage was 78.58%/88.86%/94.17% at 1h, 77.87%/88.13%/93.65% at 3h and 77.32%/87.68%/93.44% at 6h. Aggregate calibration was near nominal, while supported regional, target-level and ramp cells showed material undercoverage.
- Extreme-event recall was low and decreased with horizon: 1054/3312, 731/3312 and 584/3312 true positives at 1h/3h/6h. High targets and rapid changes remain important failure conditions.
- Residual and absolute-residual autocorrelation was material; maximum regional residual autocorrelation reached `0.576`, `0.725` and `0.784` at 1h/3h/6h, weakening exchangeability assumptions.
- North retained zero usable wind observations; its results are missing-path/pooled-structure evidence only. Central remains primary-mapping dependent; mapping-sensitivity uncertainty was not rebuilt because no frozen alternative-mapping calibration predictions exist.
- Final verdict: `RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT`.

### Outputs and verification

- Created the required Phase 4B config, runner, evaluation module, focused tests, four JSON manifests plus package freeze, three reports, 21 CSV tables and exactly six SVG figures.
- Saved and fully manifested 41 Git-ignored row-level/checkpoint artefacts under `experiments/uncertainty/phase4b/` (about 1.15 GB total in the final manifest).
- The scientific interval remains un-clipped; nonnegative display bounds are separately labelled and evaluated. Region-conditioned and asymmetric intervals remain secondary diagnostics selected without outer-validation tuning.
- Final holdout remained sealed; no 2025-2026 weather, rainfall predictor, model retuning, SHAP rerun, dashboard or later phase was started.
- Final quality gate: `pytest` 183/183 passed; `unittest` 140/140 passed; Ruff passed; Python compilation passed; `pip check` reported no broken requirements; `git diff --check` passed with line-ending notices only; all six Phase 4B SVG files passed XML parsing.

### Next action

- Phase 4B is complete after the quality gate. The exact recommended next phase is a separately authorised 2025-2026 weather acquisition and QC gate required before any weather-enhanced final-holdout evaluation. Do not open the final holdout until that gate passes.

## 2026-07-10 - Phase 0 and Phase 1 audit start

### Completed Work

- Read root `AGENTS.md` and treated it as authoritative.
- Listed repository contents.
- Inspected all files in `project_materials/`:
  - `MSc project plan.docx`
  - `新加坡区域PM2.5预测项目方案_最终核查修订版.docx`
  - `新加坡区域PM2.5预测项目方案_最终核查修订版.pdf`
  - `新加坡区域空气质量预测与污染源关联分析系统 - 开题汇报.pptx`
- Confirmed the latest proposal aligns with the narrowed PM2.5 forecasting scope.
- Identified older plan/PPT scope drift: rainfall-tool framing, FastAPI/React/PostgreSQL, LSTM/stacking, traffic core features, fixed metric targets and stronger health/source language.
- Verified official source pages for historical PM2.5, current PM2.5 API, station-level weather APIs, Singapore Open Data Licence, LTA Traffic Speed Bands and relevant forecasting/XAI methodology sources.
- Created Phase 1 research documents under `docs/`.
- Created project discipline logs required by `AGENTS.md`.

### Files Changed

- Created `docs/research_landscape.md`
- Created `docs/data_source_audit.md`
- Created `docs/methodology_decisions.md`
- Created `docs/research_gap_and_contribution.md`
- Created `docs/reference_library.bib`
- Created `DECISIONS.md`
- Created `PROGRESS.md`
- Created `KNOWN_LIMITATIONS.md`

### Commands Run

- `Get-Content -Raw -LiteralPath AGENTS.md`
- `Get-ChildItem -Force`
- `rg --files`
- `Get-ChildItem -LiteralPath project_materials -File`
- `Get-Content -Raw -LiteralPath README.md`
- `Get-Content -Raw -LiteralPath .gitignore`
- Local Python read-only extraction of DOCX, PDF and PPTX text from `project_materials/`
- `New-Item -ItemType Directory -Force -Path docs`
- Bundled Git status check with `git status --short`.

### Research Sources Checked

- NEA air pollution FAQ and 1-hour PM2.5/24-hour PSI explanation.
- data.gov.sg historical 1-hour PM2.5 dataset.
- data.gov.sg current PM2.5 API and real-time API guide.
- data.gov.sg realtime weather collection and individual weather dataset pages.
- Singapore Open Data Licence.
- LTA DataMall API guide for Traffic Speed Bands.
- Forecasting: Principles and Practice, scikit-learn TimeSeriesSplit docs, XGBoost paper, SHAP paper and SHAP-dependence limitation paper.

### Tests/Results

- No code tests were run because this session created research/audit documentation only.
- PDF extraction initially failed with a Unicode path issue, then succeeded using a file-handle based read.
- `git` was not available on PATH; bundled Git was used for status reporting.

### Blockers

- No official module handbook or Canvas assessment brief is present in the repository.
- Historical weather API query details, station metadata and exact units need connector-level verification.
- PM2.5 current API cadence has a documented discrepancy: dataset page says every 15 minutes; API guide says hourly from NEA.
- Station-to-region mapping is unresolved.

### Next Action

- Phase 1 continuation: create source manifest/config drafts and connector verification checklist before any ingestion code.

## 2026-07-10 - Restored Phase 1 gate and started narrow Phase 2

### Completed Work

- Created `docs/PHASE_1_GATE_REVIEW.md` from the user-provided authoritative gate decision.
- Read `docs/PHASE_1_GATE_REVIEW.md` back and confirmed that it exists.
- Confirmed the active gate is `CONDITIONAL GO` for a narrow PM2.5-only Phase 2.
- Confirmed the gate is `NO-GO` for weather fusion, SHAP, Streamlit, XGBoost, cloud deployment and final forecasting-performance claims.

### Files Changed

- Created `docs/PHASE_1_GATE_REVIEW.md`

### Commands Run

- `Get-Content -Raw -LiteralPath docs\PHASE_1_GATE_REVIEW.md`
- `Test-Path -LiteralPath docs\PHASE_1_GATE_REVIEW.md`

### Tests/Results

- Gate file existence check returned `True`.

### Next Action

- Begin only the approved narrow Phase 2 work: PM2.5 source manifest/config, ingestion, validation, chronological splits and baseline evaluation.

## 2026-07-13 - SUPERSEDED: original Phase 2 v1 completion and verification

> Historical record only. Every leakage-safe, holdout-isolation, readiness and completion claim in this section was invalidated by the later adversarial audit. Do not cite the v1 metrics, tables or plot as current results.

### Repository/Status Audit

- Read root `AGENTS.md`, all files under `docs/`, the required project logs, all configuration/source/test/pipeline files, generated reports/manifests, data table schemas and supplied DOCX/PDF/PPTX materials.
- Confirmed the initial Git worktree was clean at commit `0b1646d` (`main`, aligned with `origin/main`), with no tracked modifications or untracked files; only ignored Python bytecode caches existed.
- Confirmed `docs/PHASE_1_GATE_REVIEW.md` exists, read it back, and retained its `CONDITIONAL GO` / narrow PM2.5-only gate.
- Identified the interruption point: Phase 2 code, source snapshot, processed data, splits, baselines and reports had been generated and committed, but final verification and the required updates to `PROGRESS.md`, `DECISIONS.md` and `KNOWN_LIMITATIONS.md` were incomplete.

### Completed Work

- Rechecked the official Historical 1-hr PM2.5 page and Singapore Open Data Licence on 2026-07-13. Current metadata matched the 2026-07-10 pre-ingestion metadata; no source difference was found.
- Preserved the immutable 2026-07-10 snapshot and independently rechecked its SHA-256 checksum, 106,656-row schema, 22 preserved API pages and first/last records.
- Reproduced the pipeline from the preserved raw CSV without downloading or editing the source snapshot.
- Confirmed the auditable wide table has 106,656 hourly rows and the long table has 533,280 region-hour rows.
- Corrected a validation control so negative PM2.5 values remain blocking when missing values coexist.
- Added an explicit issue-time availability assertion and a regression test that injects a future feature timestamp and confirms rejection.
- Regenerated the split manifest, leakage audit, data-quality report, baseline tables, diagnostic SVGs and Phase 2 completion report.
- Superseded claim: the 365-day final holdout was described as sealed, but 50 validation target rows entered it.

### Data Quality Results

- Coverage: 2014-04-01 01:00 SGT to 2026-06-01 00:00 SGT.
- Regions: north, south, east, west, central; unit: µg/m3.
- Canonical hourly ordering: monotonic, no duplicate timestamps, no non-hourly intervals and no gaps after explicit gap-row insertion.
- Source anomalies: three conflicting duplicate timestamps, three missing source timestamps and one defensibly inferred malformed timestamp.
- Missing values: six per region; negative values: zero; observed regional minimum: 1 µg/m3; maximum: 267-471 µg/m3 depending on region.
- Data-quality status: warning (documented source anomalies), not fail.

### Baseline/Evaluation Results

- Evaluated direct 1h, 3h and 6h forecasts for all five regions across eight 90-day rolling validation folds.
- Baselines: persistence, previous-day same-hour and 24-hour issue-time rolling median.
- Metrics: MAE, RMSE and MAE skill relative to persistence by split, horizon and region.
- Leakage audit: pass; 259,200 forecast rows checked; zero target-alignment violations and zero future-feature timestamp violations.
- Aggregate validation metrics are stored in `reports/tables/baseline_metrics_summary.csv`; these are not final holdout results.

### Tests/Results

- Initial unit suite before corrections: 5/5 passed.
- Final unit suite: 8/8 passed.
- `python -m compileall -q src scripts tests`: passed.
- `python -m ruff check src scripts tests`: not run because Ruff is not installed in the bundled runtime (`No module named ruff`).
- End-to-end pipeline: passed on the first reproduction. Two later back-to-back regenerations exposed Windows `OSError [Errno 22]` while pandas reopened the existing 75 MB derived long CSV; the source and prior derived file remained intact. Processed-table writes were changed to use a sibling temporary file plus checksum comparison, after which two consecutive full reruns passed.
- `git diff --check`: passed before final log updates.

### Commands Run

- `git status --short --branch --untracked-files=all`
- `git status --porcelain=v2 --branch --untracked-files=all`
- `git ls-files`
- `rg --files -uu -g '!.git/**'`
- `git ls-files --others --ignored --exclude-standard`
- `git log --oneline --decorate --graph --all -10`
- `git show --stat --oneline --summary HEAD`
- `Get-Content -Raw` / `Get-ChildItem` inspections for all required repository text files and inventory.
- Bundled Python read-only extraction/audit for supplied DOCX, PDF and PPTX materials and for raw/processed/interim CSV/JSON artifacts.
- Official web verification of the data.gov.sg historical PM2.5 dataset page and Open Data Licence.
- `python -m unittest discover -s tests -v` (before and after fixes).
- `python -m compileall -q src scripts tests`.
- `python -m ruff check src scripts tests` (failed because Ruff is unavailable).
- `python scripts/run_phase2_pm25_pipeline.py --raw-csv <immutable-snapshot.csv>` (successful reproduction plus repeated regeneration checks; the two pre-fix large-file write failures are recorded above).
- `git diff --check`, `git diff --stat` and repeated `git status --short` checks.

### Files Changed This Session

- Updated source metadata configuration/audit, validation and leakage controls, tests, split/leakage/completion outputs, and the three project logs.
- Added machine-readable and Markdown official metadata re-verification reports.
- Did not modify the immutable raw snapshot.

### Blockers

- Superseded claim: the later adversarial audit found target-time split and holdout-isolation blockers.
- Ruff/lint verification and a repository dependency specification remain unresolved engineering gaps.
- The final holdout remains intentionally unavailable for model selection or preliminary claims.

### Next Action

- Superseded claim: the v1 backbone was not leakage-safe and was not ready for later modelling. The post-correction certification report controls the current Phase 3 gate.

## 2026-07-13 - Historical Phase 2 adversarial audit (pre-certification gate)

### Completed Work

- Read and independently checked all Phase 2 code, tests, manifests, raw metadata/pages and reports without assuming the prior completion claim was correct.
- Reconciled the official dataset page, unversioned `datastore_search`, v1 complete-download API, v2 metadata API and v2 list-rows API. Current exposed totals agree on 106,656; no current relevant endpoint or repository evidence reports 94,272.
- Enumerated all 22 saved datastore pages and all seven source timestamp anomaly events.
- Marked timestamp hour-end semantics as an assumption rather than a verified fact.
- Proved the previous-day baseline identity with real rows and a hand-calculated synthetic test.
- Found that the original v1 split failed training-target availability for h=3/h=6 in every fold and that 50 validation targets entered the declared final holdout.
- Replaced v1 with a strict max-horizon-purged v2 split, regenerated all baseline outputs from the unchanged raw snapshot and mechanically verified zero replacement issue/target rows in the holdout.
- Added explicit baseline feature-source provenance and expanded the leakage audit.
- Ran the corrected pipeline twice; all compared processed tables, manifests, predictions, metric tables, audits, plots and summary reports had identical SHA-256 checksums.
- Created `reports/phase2_adversarial_audit.md` with verdict `REQUIRES RE-EVALUATION`.

### Files Changed

- Updated `src/pm25_forecasting/evaluation/splits.py`, `baselines.py` and `reports.py`.
- Added four minimum missing tests across `test_feature_shifting.py`, `test_splits.py` and `test_target_alignment.py`.
- Regenerated the v2 split, validation predictions, metric tables, leakage reports, persistence plot and generated Phase 2 summary.
- Added `reports/phase2_adversarial_audit.md` and updated project decision/progress/limitation logs.
- Did not modify the immutable raw snapshot.

### Commands and Results

- Direct official endpoint requests for datastore count, v2 metadata/list rows and v1 initiate/poll download: succeeded.
- Full saved-page/raw anomaly audits with bundled Python/pandas: succeeded.
- `python scripts/run_phase2_pm25_pipeline.py --raw-csv data/raw/pm25/20260710T175440+0800/Historical1hrPM2.5.csv`, twice: succeeded; all 12 compared outputs were checksum-identical.
- `python -m unittest discover -s tests -v`: 12/12 passed.
- `python -m compileall -q src scripts tests`: passed.
- `python -m ruff check src scripts tests`: not run successfully because Ruff is not installed (`No module named ruff`).
- `git diff --check`: passed; Git emitted only line-ending conversion warnings.

## 2026-07-29 - Phase 4 fold-wise SHAP explanation and stability analysis

### Frozen scope and execution

- Explained exactly 18 primary `FG_WIND` pooled regional direct XGBoost models: horizons 1h/3h/6h × outer folds 01-06, Scenario B, `LATENCY_T_MINUS_2`, primary mapping, 114 predictors (ordered SHA-256 `051c56b6d0f1d8795fbf24051fbdc5fcbe2c9bf49eab5950572af20fe87e81d2`) and fixed `xgb_p03_deeper_regularized`; no parameter selection occurred.
- Refitted every primary model twice because Phase 3.3B-2 stored validated predictions but not boosters. Refit predictions reproduced the recorded evidence with maximum absolute difference `7.105427357601e-15`; the two runs produced identical boosters, row/target/feature ordering, predictions and SHAP arrays.
- Used SHAP 0.52.0 `TreeExplainer`, `tree_path_dependent`, raw model output, all untouched outer-validation rows and float32 arrays. All 194,400 primary row explanations passed additivity at absolute tolerance `1e-4`; maximum error was `5.84808294661343e-05`.
- Reconstructed and explained 18 fixed-parameter mapping-sensitivity models solely from the frozen audited station-hour lineage. No raw weather rebuild/download, 2025-2026 acquisition, rainfall, final-holdout access or later-phase work occurred.
- Saved 54 atomic resumable NPZ checkpoints (36 independent primary-run checkpoints and 18 mapping-sensitivity checkpoints), 224,131,085 bytes total, under Git-ignored `experiments/shap/phase4/`. A reporting-only rerun reused all 54.
- Final-tolerance execution required 739.7 seconds across one shell-timeout boundary and its successful resume. Checkpoint metadata records 467.786 seconds summed model refit time and 177.620 seconds summed SHAP time; the final cache/report invocation took 39.5 seconds. A preliminary 5e-5 diagnostic stopped on one 5.85e-5 float32 residual; its 14 provisional checkpoints were removed before the final 1e-4 run.

### Scientific findings

- Final verdict: `SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT`.
- Family ranks are broadly stable (median pairwise Spearman 0.9762/1.0000/1.0000 at 1h/3h/6h). Feature medians are 0.9424/0.9352/0.9542. Cross-horizon feature correlations are lower at 0.7852 (1h-3h), 0.7010 (1h-6h) and 0.8528 (3h-6h), while family correlations remain 0.9524-0.9762.
- Shifted rolling PM2.5 is the leading family at every horizon, followed by cross-region PM2.5. Wind-speed family share declines from 3.354% at 1h to 2.560% at 3h and 1.559% at 6h; direction-family share is 3.320%, 3.329% and 2.367%; controls remain 0.281-0.383%.
- Observed-both rows improve more than partial/missing rows at every horizon: paired MAE deltas are -0.02908/-0.04055/-0.02830 versus -0.01858/-0.02363/-0.00750. Observed wind-measurement attribution is non-trivial (6.586% of total attribution mass by the frozen rule), but missing-path attribution is reported separately.
- North has 0 usable wind-speed and direction rows in every fold; its apparent gains are missing-path and pooled-model structural effects, not observed local-wind evidence. Central primary coverage is 95.27%, but becomes 0% after uncertain-station exclusion; sensitivity MAE worsens by 0.05597/0.04906/0.05261 at 1h/3h/6h, making its interpretation materially mapping-dependent.
- Observed wind-speed bins show positive signed model contributions below 4 knots and negative contributions from 4 knots upward across horizons; observed direction-family contributions differ by sector and weaken at 6h. These are model associations only, not causal meteorological effects or source apportionment.
- Added one deterministic waterfall-equivalent local decomposition for the maximum-target row in 1h fold 06. It reconstructs the output additively and is explicitly non-representative/non-causal.

### Outputs and quality checks

- Created the Phase 4 config, runner, explainability module, focused tests, four manifests plus package freeze, three reports, fifteen CSV tables and exactly six validated SVG figures. Pinned `shap==0.52.0` and ignored large SHAP matrices.
- `python -m pytest -q`: 152/152 passed.
- `python -m unittest discover -s tests -v`: 140/140 passed.
- `ruff check src scripts tests`: passed.
- `python -m compileall -q src scripts tests`: passed.
- `python -m pip check`: passed (`No broken requirements found`).
- `git diff --check`: passed with line-ending notices only.
- XML parsing: all six Phase 4 SVG files passed.
- Raw PM2.5 SHA-256 recheck: `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.

### Gate and next action

- Phase 4 is complete for development-fold interpretation. Evidence is suitable for the report/poster only with coverage, mapping, missing-path, correlated-feature and non-causality qualifications.
- Recommended next phase: a separately authorised Phase 4B failure-analysis and leakage-safe empirical uncertainty/error-band evaluation on the same sealed development folds. Do not start final-holdout evaluation until the independent 2025-2026 weather acquisition/QC gate passes.

## 2026-07-29 - Phase 3.3B-2A incremental wind availability-control diagnostic

### Frozen-state verification and implementation

- Re-read `AGENTS.md`, the attached Phase 3.3B-2A task, project records, all required Phase 3.3B-1/2 reports, configurations, manifests, tables, modelling code, checkpoints, tests, Git state and the project-local Python environment.
- Confirmed the clean starting worktree; frozen 96-predictor `FG0_PM25` hash `9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4`; selected `FG_WIND`; Scenario B; `LATENCY_T_MINUS_2`; 2017-2024 period; folds 01-06; the three frozen XGBoost configurations; and immutable PM2.5 SHA-256 `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.
- Hash-validated and reused the completed Phase 3.3B-2 `FG0_PM25`, `FG_WIND` and common-period persistence evidence. No completed FG0 or FG_WIND model was refit.
- Added executable `FG0_PLUS_WIND_CONTROLS`: all 96 ordered FG0 predictors followed by 14 exact frozen wind count/availability fields. It excludes the four actual wind measurement fields, temperature/humidity values and rainfall. Feature count is 110; ordered hash is `53dd035caf92d9442cf5710fd84ef08f8629515dbed49c1f5cc5fe69e9d38c5c`.
- Programmatically proved identical issue/target rows, target values, ordering, folds, regions and target hashes for FG0, the new control, and FG_WIND. Weather/control NaN never changes evaluation membership.

### Experiment and scientific result

- Ran two complete nested experiments for only `FG0_PLUS_WIND_CONTROLS`: 54 inner fits and 18 selected outer fits per run, 144 atomic resumable checkpoints total. Initial two-run invocation was 1,288.5 seconds; checkpoint-write span was about 1,271.0 seconds; summed model-fit time was about 1,235.8 seconds.
- Both runs selected identical configurations and produced byte-identical prediction hashes, row ordering, metrics and verdict; maximum prediction and metric differences were both `0.0`.
- Selected p03 on every fold except 1h fold 03 (p02) and 3h fold 03 (p01). This selection applies only to the diagnostic control group; the validated Phase 3.3B-2 FG_WIND models remain p03 at every horizon/fold.
- New control macro MAE/RMSE/skill: 1h `3.506657 / 4.665290 / 0.118262`; 3h `3.996432 / 5.268977 / 0.167663`; 6h `4.319327 / 5.677044 / 0.201460`.
- Controls versus FG0 increased macro MAE by `0.004554`, `0.002884` and `0.001850` at 1h/3h/6h. Controls therefore explain none of the observed FG_WIND gain at macro-horizon level; their gain shares are negative (`-17.16%`, `-7.91%`, `-7.95%`).
- FG_WIND versus the new control lowers macro MAE by `0.031094`, `0.039335` and `0.025115` at 1h/3h/6h. It wins 16/18 macro fold-horizon pairs and 76/90 region-fold pairs, with no systematically degraded region. North wins 17/18 and Central wins 17/18 measurement comparisons.
- Final verdict: `WIND MEASUREMENTS PROVIDE INCREMENTAL VALUE BEYOND AVAILABILITY CONTROLS`. The effect remains small and development-fold only.
- FG_WIND remains the selected development candidate. A separately authorised Phase 4 SHAP task is approved to explain the pooled direct FG_WIND XGBoost models at 1h/3h/6h under Scenario B, `LATENCY_T_MINUS_2`, and the validated Phase 3.3B-2 p03 configuration. SHAP was not run here.

### Scope, outputs and verification

- Leakage/scope audit passed: no post-issue correction, no target feature, correct inner/outer embargoes, identical target rows, rainfall absent, temperature/humidity values absent from the new group, final holdout never loaded, no 2025-2026 weather acquired and no SHAP run.
- Created the requested configuration, runner, evaluation module, focused tests, two manifests, three reports, nine CSV tables and one SVG decomposition figure. Existing Phase 3.3B-2 evidence was not overwritten.
- `python -m pytest -q`: 140 passed.
- `python -m unittest discover -s tests -v`: 140 passed.
- `python -m ruff check src scripts tests`: passed.
- `python -m compileall -q src scripts tests`: passed.
- `python -m pip check`: passed (`No broken requirements found`).
- `git diff --check`: passed.
- Final holdout remains sealed; the 2025-2026 weather route remains unresolved; no later phase was begun.

## 2026-07-28 - Phase 3.3B-2 nested rolling weather model comparison

### Frozen-state and input gate

- Re-read the authoritative root `AGENTS.md`, the complete attached Phase 3.3B-2 request, project logs, active Phase 2/3/3.1 evidence, all Phase 3.3B-1 reports/configs/manifests/tables, relevant source/tests, Git status/history, local generated paths, ignore controls and the active environment.
- Preserved four unrelated untracked IEEE-report artefacts without modification.
- Confirmed corrected `phase2_chronological_v2_horizon_purged`, primary Scenario B, `LATENCY_T_MINUS_2`, exact 2017-2024 development scope, folds 01-06, 96-column FG0 hash `9fba69ac...f74b4`, Phase 3 manifest hash `840deb14...697d`, and PM2.5 SHA-256 `463bc213...e2a69`.
- Confirmed the final PM2.5 holdout remained sealed, no 2025-2026 weather acquisition occurred, rainfall remained non-executable, and raw/interim/processed weather paths remained Git-ignored and untracked.
- Pre-modelling regression gate: 108/108 pytest tests passed.
- Created the environment and package manifests before the first fit. No package version changed; PyArrow and optional `tabulate` were not installed.
- Locked 15 executable group/horizon matrices with ordered feature names, row/target/matrix checksums, identical row membership and explicit target-row preservation.

### Nested modelling and checkpoint execution

- Reran Scenario-B persistence (`y(t-1)`), previous-day same-hour and shifted 24-hour rolling-median baselines on exactly the common six-fold rows.
- Executed all five frozen groups, three horizons, six outer folds and three inner configurations. The final 90 days of each outer-training window were used for inner validation with the frozen six-hour embargo and at least 730 days of inner training.
- Created 468 validated SQLite checkpoints: 270 inner fits, 90 selected outer fits, 90 independent selected-fit repetitions and 18 no-retuning mapping-sensitivity fits. Each stores its input hash, fitted-model metadata, ordered compressed predictions, regional/macro metrics, output hash and completion status.
- Initial training/report invocation completed every model checkpoint but stopped at SVG generation because Matplotlib selected an unavailable Tk backend. A non-interactive `Agg` backend was configured; the resumed run validated and reused every checkpoint.
- A second reporting attempt stopped because pandas Markdown rendering required uninstalled optional `tabulate`. No dependency was added; a deterministic local Markdown renderer replaced it, and the next resume again reused all checkpoints.
- The completed checkpoint run spans about 4,265 seconds through its first final-report pass, with 3,771.2 seconds of summed checkpoint model-fit time. Subsequent fully cached report/manifest refreshes take about 50 seconds and repeat no valid model fit.

### Results

- Common-period macro baseline MAE/RMSE: persistence `3.9726/5.4248` (1h), `4.7934/6.4636` (3h), `5.3992/7.2137` (6h); previous-day `5.7901/7.7921`, `6.0284/8.0614`, `6.2446/8.3030`; shifted rolling median `4.3294/5.8270`, `4.4956/6.0268`, `4.6618/6.2372`.
- FG0 macro MAE/RMSE: `3.5021/4.6599` (1h), `3.9935/5.2690` (3h), `4.3175/5.6728` (6h).
- FG_FLAGS_ONLY macro MAE/RMSE: `5.5880/7.1695`, `5.5859/7.1654`, `5.5869/7.1653`; it lost all 18 macro fold-horizon comparisons and all 90 region-fold-horizon comparisons against FG0.
- FG_TEMP_HUMIDITY macro MAE: `3.4981`, `3.9862`, `4.3043`; macro fold wins/losses versus FG0 were `3/3`, `6/0`, `5/1`.
- FG_WIND macro MAE: `3.4756`, `3.9571`, `4.2942`; mean deltas versus FG0 were `-0.02654`, `-0.03645`, `-0.02327`, equal to about `0.76%`, `0.91%` and `0.54%` improvement. It won 16/18 macro fold-horizon comparisons and improved mean MAE for all five regions.
- FG_ALL_APPROVED_WEATHER macro MAE: `3.4745`, `3.9656`, `4.2922`; macro fold wins/losses were `5/1`, `6/0`, `5/1`. Its three-horizon mean was slightly worse than FG_WIND under the frozen candidate ordering.
- `xgb_p03_deeper_regularized` was selected for every FG0, temperature/humidity, wind and all-approved group/fold/horizon combination. The standalone flags group selected p01 three times, p02 eight times and p03 seven times.
- North's FG_WIND mean delta MAE was `-0.02132` with 16/18 wins; Central's was `-0.04995` with 14/18 wins. Primary macro gains were not driven only by South, East or West.
- The flags-only model did not reproduce any apparent gain. Because the frozen Phase 3.3B-1 `FG_FLAGS_ONLY` matrix is standalone and excludes FG0, this supports only the narrower conclusion that availability patterns alone are insufficient; it is not a conventional incremental FG0-plus-flags ablation.
- Mapping sensitivity excluded, but never reassigned, frozen high-uncertainty stations and reused primary parameters. Central retained zero usable wind values. The aggregate macro delta versus FG0 remained negative (`-0.00770` averaged across horizons/folds), but the gain weakened materially and Central degraded versus FG0 on mean 1h and 6h results.
- All 90 independent selected-fit repetitions had identical row ordering, predictions and metrics; maximum absolute difference was `0.0`.
- Model-stage leakage audit: `PASS`; zero weather cutoff/update violations, no target-row changes, no outer-validation selection, correct inner/outer embargoes, folds 01-06 only, no rainfall, no 2025-2026 acquisition and no final-holdout access.
- Final scientific verdict: `WEATHER FEATURES PROVIDE ROBUST DEVELOPMENT-FOLD VALUE` under the predeclared rule. Selected development candidate: `FG_WIND`. The effect is consistent but small and remains development-fold evidence only.

### Quality checks

- `python -m pytest -q`: 126/126 passed.
- `python -m unittest discover -s tests -v`: 126/126 passed.
- `python -m ruff check src scripts tests`: passed.
- `python -m compileall -q src scripts tests`: passed.
- `python -m pip check`: passed (`No broken requirements found`).
- `git diff --check`: passed; Git emitted only the existing LF-to-CRLF warning for `.gitignore`.

### Gate and next action

- Phase 4 SHAP is scientifically approved for the frozen `FG_WIND` pooled direct XGBoost models at 1h/3h/6h using `xgb_p03_deeper_regularized`, Scenario B and `LATENCY_T_MINUS_2`; it was not started.
- Weather-enhanced final-holdout evaluation remains blocked until a separately checksummed and gated 2025-2026 weather route exists. The final PM2.5 holdout remains sealed.
- Do not begin SHAP, failure analysis, holdout evaluation or a later phase automatically.

## 2026-07-20 - Repeated Phase 3.3A weather-data gate review

### Preconditions and archive revalidation

- Re-read the authoritative root `AGENTS.md`, the attached task, all requested prior reports/configurations/manifests/QC tables, Phase 3.3A source/tests, Git history/status and ignore controls.
- Confirmed 40/40 approved 2017-2024 archives are present with no partial file. Independently recomputed path, delivered bytes, SHA-256, newline record count, official datastore count, schema, readability, variable and year for every file.
- Reconciled 274,052,576 records across 40 files. All exact official record counts passed. All delivered/catalogue-size ratios are 0.863011-0.876365; the unexplained catalogue `datasetSize` values remain unsuitable as byte-level acceptance criteria.
- Confirmed no raw/interim/processed weather data is tracked by Git, corrected Phase 2 v2 remains active, Scenario B remains primary, and raw PM2.5 SHA-256 remains `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.
- The final PM2.5 holdout remained sealed and unevaluated; no final weather features, models, SHAP or Streamlit artifacts were produced.

### Archive-scale findings and decisions

- Recomputed native-cadence completeness by station/year/month/hour and region-hour availability under all mapped stations and the high-uncertainty exclusion sensitivity.
- Minimum all-station coverage across regions (at least one / at least two valid stations): temperature `97.3819% / 74.7619%`; humidity `95.2658% / 69.5072%`; rainfall `94.8965% / 94.8722%`; wind speed `96.1670% / 72.8639%`; wind direction `96.6547% / 73.3487%`.
- Audited all 70,380 invalid humidity values: all are finite values above 100 (`100.1-101.0`), confined to 2017-2018 but distributed across 16 stations and several regions. They become analytical missing values with flags and are never clipped.
- Audited 171 conflicting station-time groups containing 186 extra rows. All resolve to a unique latest usable nonnegative update timestamp; row order is never used. Unresolved cases would become missing with conflict flags.
- Audited all 4,082 negative update delays: `-1` to `-43` seconds, confined to 2022-2023, shared by four minute-resolution variables and absent from rainfall. They are excluded from latency estimates/features and fail closed; their exact source semantics remain unresolved.
- Preserved 91 station identities, 26 name-alias sets and S113 historical coordinate versions. Added complete machine-readable reasons for every manual mapping review and evaluated exclusion sensitivity without changing assignments from model performance.
- Conditionally approved air temperature, relative humidity, wind speed and wind direction for development feature engineering. Rejected rainfall because exact-complete-hour coverage falls below the predefined 95% one-station floor in every region.
- Overall verdict: `CONDITIONAL GO FOR SELECTED WEATHER FEATURES`.

### Frozen Phase 3.3B boundary

- Froze SGT, left-labelled `[H,H+1)` flooring, past-only W2 record/update cutoffs, native-completeness rules, regional minimum two stations, missingness/anomaly flags, station-only rainfall sums, and paired circular wind aggregation. The boundary remains an engineering convention with a later non-performance-selected ceiling/right-label sensitivity.
- Froze the common 2017-2024 six-fold comparison, identical Scenario B target rows, horizons/regions, three existing XGBoost configurations and a newly rerun PM2.5-only common-period reference. Rainfall-only remains documented but not authorised; the all-approved group excludes rainfall.
- Verified official annual collections still stop at 2024. The future native-cadence realtime route for 2025-01-01 through 2026-05-31 is estimated at about 125,904 requests and requires a separate resumable/checksummed gate. Final weather holdout evaluation remains blocked.

### Commands and quality checks

- Full repeated-gate runner: passed after independently hashing/counting and scanning all 40 archives (about 617 seconds).
- `python -m pytest -q`: 80/80 passed.
- `python -m unittest discover -s tests -v`: 80/80 passed.
- `python -m ruff check src scripts tests`: passed.
- `python -m compileall -q src scripts tests`: passed.
- `python -m pip check`: passed (`No broken requirements found`).
- `git diff --check`: passed.

### Files created

- `src/pm25_forecasting/data/weather_gate_review.py`
- `scripts/run_weather_repeated_gate_review.py`
- `tests/test_weather_repeated_gate.py`
- `reports/weather_repeated_gate_review.md`
- `reports/weather_repeated_gate_decision.md`
- `experiments/manifests/weather_repeated_gate_manifest.json`
- `reports/tables/weather_variable_final_gate_decisions.csv`
- `reports/tables/weather_region_hour_coverage.csv`
- `reports/tables/weather_invalid_humidity_audit.csv`
- `reports/tables/weather_duplicate_resolution.csv`
- `reports/tables/weather_negative_update_delay_audit.csv`
- `reports/tables/weather_mapping_reason_codes.csv`
- `reports/tables/weather_mapping_coverage_sensitivity.csv`
- `reports/tables/weather_hourly_aggregation_spec.csv`
- `reports/tables/weather_phase3b_experiment_design.csv`
- `reports/tables/weather_2025_2026_route_plan.csv`

### Files modified

- `PROGRESS.md`
- `DECISIONS.md`
- `KNOWN_LIMITATIONS.md`

### Gate and next action

- Phase 3.3B is approved only for the four conditionally approved weather variables and only in a separate task. Do not begin it automatically.
- Rainfall feature engineering, final-holdout weather acquisition/evaluation, SHAP and Streamlit remain outside this authorization.

## 2026-07-21 - Phase 3.3B-1 issue-time weather feature engineering gate

### Authoritative-state verification

- Re-read root `AGENTS.md`, the complete attached Phase 3.3B-1 request, all required Phase 2/3/3.1 and weather reports/tables/configs/manifests, related source/tests, Git status/history and ignore controls.
- Confirmed corrected Phase 2 v2, primary Scenario B, approved 2017-2024 period, folds 01-06, four authorised variables, rainfall rejection, 40 ignored/untracked raw archives, immutable PM2.5 SHA-256 and sealed final holdout.
- Pre-change `pytest`: 80/80 passed.

### Implementation and frozen designs

- Replaced ambiguous new executable W2 usage with `LATENCY_T_MINUS_2` and `FG_*` feature-group identifiers; preserved historical reports and created the naming migration table.
- Froze `FG0_PM25` to exact Phase 3 Group D cyclical Scenario B: 96 predictors, source manifest SHA-256 `840deb14...697d`, ordered feature-list SHA-256 `9fba69ac...f74b4`.
- Implemented explicit `[H,H+1)` hour start/end lineage, native observation cutoff, nonnegative update cutoff, issue-time as-of duplicate resolution, variable cleaning, 30-reading station minimum, two-station regional minimum, circular paired wind aggregation, station-ID identity and frozen mapping provenance.
- Froze `FG_FLAGS_ONLY`, `FG_TEMP_HUMIDITY`, `FG_WIND`, `FG_ALL_APPROVED_WEATHER` and non-executable `FG_RAIN_DOC_ONLY`.
- Froze six-fold nested selection: 90-day inner validation tail, shared six-hour embargo, 730-day minimum inner training, existing three configurations, deterministic tie-break, outer validation excluded from selection.
- Froze mapping sensitivity and the PM2.5-only versus weather-enhanced final-holdout policy.

### Actual issue-time findings

- Minimum regional availability: temperature 72.1039%, humidity 67.2513%, wind speed 70.4555%, wind direction 70.0077%. All four are conditionally eligible with NaN/flags under the predeclared 80%/60% thresholds.
- Region percentages are recorded in `phase3b1_actual_coverage_decisions.csv`; year/month/hour/fold detail and flag counts are in `phase3b1_issue_time_coverage.csv`.
- All generated hour-end cutoff checks have zero violations. At issue 12:00, [09:00,10:00) is eligible and [10:00,11:00) is not.
- As-of duplicate results: 171 groups; 166 selected; 5 unavailable; 10 post-issue correction candidates rejected; 0 unresolved same-update conflicts; physical row order unused.
- 69,400 issue-time-eligible invalid humidity readings became flagged NaN, compared with 70,380 raw archive-audit records. No clipping occurred.
- Rainfall decision: `CONDITIONALLY APPROVED AS EVALUATION-ONLY STRATIFIER`; prohibited from prediction, target construction and selection.

### Reproducibility and quality

- Run 1 completed the full raw calculation and wrote all four canonical outputs; a reporting-only mixed timestamp/NaN summary then failed. The summary was corrected without changing feature computation.
- Run 2 completed end to end. All four large outputs were byte-identical to run 1:
  - regional weather: `c7434b002d0fb566682c1eeac0b253c3c050da9517d9a8eb9519a65fa572b6bf`;
  - modelling rows: `9d12e529f3d3bf2e433dd57f51475bdc72ea1142e535dd391da319040c1d718f`;
  - station lineage: `c6bebdc03e2401ad22a96f6ae2faaf9d8591cfdc50862bb81cdb676ba13be6df`;
  - FG0 reference values: `f5d2c79753d94b3e324040b5ea90cff327d9c50fde94cbbf93892233d8a33381`.
- `pytest`: 108/108 passed; `unittest`: 108/108 passed; Ruff, compilation, `pip check` and `git diff --check` passed.
- Raw weather remains ignored/untracked; raw PM2.5 checksum is unchanged; final holdout remains sealed.

### Files created

- Required Phase 3.3B-1 config, builder, as-of/data-feature modules, tests, two manifests, three reports and twelve small audit/design tables.
- Large local ignored outputs: regional weather table, modelling rows, station-hour lineage and FG0 reference feature table.

### Gate

- Final verdict: `CONDITIONAL READY FOR PHASE 3.3B-2 MODELLING`.
- Development-only Phase 3.3B-2 comparison is approved under the frozen specifications. Weather-enhanced final-holdout evaluation remains blocked. No model training, baseline comparison, SHAP, Streamlit or 2025-2026 acquisition was performed.

## 2026-07-17 - Phase 3.3A weather bulk ingestion and archive-scale QC

### Scope and safety controls

- Re-read root `AGENTS.md`, the attached Phase 3.3A task and all required Phase 2/3/3.1/3.2 evidence before changes.
- Confirmed a clean starting worktree, corrected v2 split control, sealed final holdout and immutable PM2.5 SHA-256 `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.
- Added Git exclusions for all raw/interim/processed/cache/download weather paths, `.part`, `.partial` and extraction temporaries; created a probe under `data/raw/weather/`, proved it ignored with `git check-ignore`, then removed it.
- Selected `data/raw/weather/`. Preflight found 1,560.03 GiB free, 46.80 GiB catalogue source size and a conservative 67.50 GiB peak requirement including staged temporary/output/safety allowances.
- Preserved the approved 2017-2024 boundary: 40 annual files, processed sequentially by variable and year. No 2016 partial file was acquired.

### Acquisition

- Implemented resumable `.part` acquisition through the official initiate/poll flow, HTTP Range when supported, official datastore record-count validation, schema/readability checks, SHA-256, atomic final rename and completed-file skip behavior.
- Downloaded and validated all 40 files containing 274,052,576 records and 40.79 GiB of delivered CSV data; all 40 catalogue byte sizes differed from delivered CSV sizes, so completeness is controlled by official record count plus schema/readability/checksum rather than catalogue bytes alone.
- Produced 40 SHA-256 checksums. No file remained failed or incomplete. Air temperature 2017 recorded eight retries across two deliberately failed pre-fix 416 attempts; its preserved complete `.part` was later validated and finalized without redownload.
- The PM2.5 checksum and final-holdout flags were revalidated after every finalized annual file.

### Corrected streaming QC and findings

- The first complete QC pass exposed 1,999,296 apparent out-of-order effects under a sequential per-station assumption. Its counts were rejected as preliminary.
- Replaced order-dependent logic with bounded per-station cadence arrays and an adversarial unsorted-row regression test, then reran all 40 files. Working memory remained bounded (roughly 120-139 MiB observed) and no multi-gigabyte file was loaded wholly into memory.
- Corrected totals reconcile exactly to the manifest: 274,052,576 records; 274,052,390 unique station timestamps; 186 duplicate rows, all conflicting; 33,307,495 inferred cadence-missing records; zero source nulls; zero missing observation/update timestamps; 70,380 invalid values, all relative humidity; 21,376 out-of-order source rows; 3,399,633 gap runs.
- The exact latency histogram covers every record; 4,082 negative recorded update delays remain flagged. `WEATHER PUBLICATION LATENCY NOT DOCUMENTED`; W2 through `t-2` plus `reading_update_timestamp <= issue_time` remains the primary conservative assumption.
- Built 91-station lifecycle evidence. `S113` has two rainfall coordinate versions; 26 station IDs have multiple name versions. All original 29 boundary flags remain and the full archives add `S103`, giving 30. Twenty-seven stations have additional metadata review flags; every exact reason is in the mapping-review table.
- Kept source null, missing record, missing timestamp, aggregation gap and insufficient station coverage separate. Aggregation categories remain zero/not-applicable because no weather features were generated. Observed zero rainfall remains valid.

### Files and verification

- Added the requested download/QC modules, runners, configuration/template, manifest, status/QC reports, six archive QC tables plus the bulk file inventory, and focused safety tests.
- Weather modelling, feature generation, SHAP, Streamlit and final-holdout evaluation were not performed.
- Repeated weather gate is ready for review, not automatically passed; modelling remains blocked until that gate issues an explicit decision.
- Final verification: Ruff passed; compilation passed; pytest 62/62 passed; unittest 62/62 passed; `pip check` passed; `git diff --check` passed; actual raw-weather `git check-ignore` passed; the final evidence reconciliation and no-`.part` assertion passed.

### Blockers and Next Action

- At this audit stage, Phase 3 was blocked pending corrected-v2 certification. The v1 metrics/completion/leakage claims remain superseded and must not be cited.
- Review and accept the v2 purge design and replacement outputs before any later modelling task. Do not open the final holdout.

## 2026-07-13 - Phase 2 post-correction certification

### Completed Work

- Re-ran the corrected pipeline from the immutable raw snapshot and independently recomputed split boundaries, holdout isolation and summary metrics.
- Confirmed all 24 fold/horizon strict target-time checks pass and zero validation issue, validation target or training target times enter the holdout.
- Compared all 45 original v1 summary rows with v2 in `reports/tables/phase2_v1_vs_v2_metrics.csv`; no best-baseline conclusion changed.
- Added explicit v2 identifiers to predictions, metric tables, leakage audit, persistence plot and completion report, and clearly marked prior v1 claims as superseded without deleting historical evidence.
- Ran the final corrected pipeline twice and confirmed byte-identical checksums for 12 deterministic outputs.
- Produced `reports/phase2_post_correction_certification.md` with verdict `PASS WITH MINOR CORRECTIONS`.

### Commands and Results

- Corrected Phase 2 pipeline from immutable raw CSV, final two runs: passed; 12/12 output checksums identical; raw SHA-256 unchanged.
- Independent pandas audit of 259,200 validation predictions: 24/24 boundaries passed; all three holdout-entry counts zero; summary metrics matched within `8.88e-16`.
- `python -m unittest discover -s tests -v`: 12/12 passed.
- `python -m compileall -q src scripts tests`: passed.
- `python -m ruff check src scripts tests`: unavailable (`No module named ruff`), recorded as a tooling limitation only.
- `git diff --check`: passed with line-ending warnings only.

### Gate and Next Action

- Phase 3 is approved using only corrected v2 artifacts and the strict target-time purge.
- Keep the final holdout sealed; do not use it for feature selection, model selection, diagnostics or interim claims.

## 2026-07-13 - Phase 3 leakage-safe PM2.5-only XGBoost development

### Pre-change gate

- Read the root `AGENTS.md`, all user-required Phase 1/2 reports, both baseline tables, corrected split manifest, source configuration, every Phase 2 source/test file, Git status and recent history.
- Confirmed a clean starting worktree at `d178a51` and the immutable raw checksum `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.
- Confirmed corrected `phase2_chronological_v2_horizon_purged` is the only active baseline version; v1 remains visibly superseded historical evidence.
- Rechecked 24/24 fold/horizon embargo inequalities, both six-row embargo fields and the exact sealed holdout boundary.
- Ran the original suite before modifications: 12/12 tests passed; compilation passed.

### Environment and implementation

- Created pinned `pyproject.toml`, `requirements.txt` and `.venv` using Python 3.12.13.
- Installed pandas 2.3.3, NumPy 2.2.6, scikit-learn 1.7.2, XGBoost 3.1.2, matplotlib 3.10.7, joblib 1.5.2, pytest 8.4.2 and Ruff 0.14.3.
- Selected the pooled regional architecture before training: one direct model per horizon with five fixed one-hot region columns.
- Implemented an exact pre-holdout `nrows` loader; maximum loaded timestamp is `2025-05-31T18:00:00+08:00`, one hour before the sealed holdout starts.
- Implemented nine own-region lags, 30 shifted rolling statistics, raw/cyclical calendar alternatives and 45 source-region-named cross-region lag columns with own-source masking.
- Added machine-readable feature provenance for 99 generated features and group definitions.
- Added 10 targeted Phase 3 tests covering direct targets, lag timing, shift-before-roll, cross-region timing, embargo, holdout loading, feature determinism, model reproducibility, missing targets and superseded-input rejection.

### Validation run and outputs

- Ran `scripts/run_phase3_xgboost.py` in 1,489 seconds with seed `20260713`, CPU `hist`, `n_jobs=1`, three frozen parameter sets, both calendar encodings, all four feature groups, all eight corrected folds and all three horizons.
- Feature generation hashes matched exactly: `242c22c9bfca6fef70a7e162a7902a6fb33647c3637824f3fcb9d6c8fe815293` on both runs.
- Selected cyclical calendar encoding and `xgb_p03_deeper_regularized` at all horizons by lowest mean macro validation MAE.
- Selected group-D macro MAE/RMSE/skill: 1h `3.4929 / 4.6477 / -0.1533`; 3h `4.0193 / 5.3059 / 0.0910`; 6h `4.3384 / 5.6916 / 0.1652`.
- XGBoost was worse than persistence for every region and macro fold at 1h. It improved on persistence for every region and macro fold at 3h and 6h, and beat previous-day and shifted rolling median at all three horizons on macro means.
- Exact-string audit confirmed all 360 corrected-v2 baseline metric rows are preserved with zero mismatches in Phase 3 comparison output.
- The first generated comparison serialization changed some last-place float strings; a traceability-only correction restored the exact Phase 2 strings and added `split_version` to every Phase 3 CSV. No model metric or selection changed.
- Repeated full-development selected-model fits produced maximum prediction difference `0.0` at every horizon. Saved artifacts are labelled `validation_selected_not_production`.
- Created feature, model-selection and run manifests; ten tables; five validation-only SVGs; three small selected artifacts; the validation report; and the Phase 3 gate review.

### Final checks

- `python -m pytest -q`: 22/22 passed.
- `python -m unittest discover -s tests -v`: 22/22 passed.
- `python -m ruff check src scripts tests`: passed.
- `python -m compileall -q src scripts tests`: passed.
- `python -m pip check`: passed (`No broken requirements found`).
- Model artifact load/status smoke test: passed for 1h/3h/6h.
- `git diff --check`: passed.
- Final raw checksum: unchanged and matched the certified SHA-256.

### Gate and next action

- Phase 3 verdict: `PASS`.
- Final holdout remained sealed and was not evaluated.
- Phase 4 SHAP is approved but was not started. Prioritize 3h/6h; any 1h explanation must be framed as failure analysis because persistence remains superior.

## 2026-07-15 - Phase 3.1 forecast-origin and information-set fairness audit

### Recovery audit

- Read root `AGENTS.md`, the attached task, all required Phase 2/3 reports, requested tables/manifests, all Phase 2/3 source code, all tests, project records, Git status and recent history.
- Confirmed the interrupted work was preserved in checkpoint commit `ba14cf2`; the starting worktree was clean with no untracked files. The checkpoint added `scripts/run_phase3_information_set_audit.py`, `src/pm25_forecasting/evaluation/information_set.py`, `tests/test_information_set_fairness.py` and current-own support in `pm25_features.py` but generated none of the required Phase 3.1 evidence outputs.
- Preserved valid partial foundations: explicit Scenario A/B identifiers, scenario-matched baseline construction, an explicitly named `own_pm25_current` feature with no lag-0 cross-region feature, and eight focused tests.
- Repaired the partial runner rather than accepting its prewritten verdict. Added exact target equality, observation-feature manifest cutoff auditing, scenario-matched persistence-skill integrity, complete 24-check embargo evidence, row-role holdout counts, historical Phase 3 hash guards, original-baseline fidelity checks and deterministic output signatures.

### Official verification and forecast-origin decision

- Rechecked NEA's air-pollution FAQ, the official data.gov.sg real-time API guide, the live official PM2.5 response schema, the real-time dataset catalogue and an annual official historical PM2.5 dataset.
- Verified: one-hour PM2.5 is an average over one hour; NEA publishes hourly across five regions; the API guide describes hourly NEA updates; the schema exposes separate `timestamp` and `updatedTimestamp`; annual tables expose `Timestamp` and `Update Timestamp` in SGT ISO 8601.
- No reviewed official source defines a guaranteed release delay, formally equates update time with public availability, or guarantees simultaneous regional availability. Recorded the exact statement `PUBLICATION LATENCY NOT DOCUMENTED`.
- Selected Scenario B as the primary exact-boundary operational assumption (`issue_time=t`, observation cutoff `t-1`, target `t+h`) for reproducibility and conservatism, not metric performance. Retained Scenario A (`y(t)` available) as sensitivity analysis.

### Validation results

- Used only `phase2_chronological_v2_horizon_purged`, all eight folds and direct 1h/3h/6h horizons. The three original XGBoost configurations, selection rule, seed, `hist` tree method and `n_jobs=1` were unchanged.
- Scenario A was fully refitted with `own_pm25_current` in groups A-D and no current cross-region values. Cyclical encoding and `xgb_p03_deeper_regularized` were selected at all horizons, matching original Phase 3 selections.
- Scenario B reused original XGBoost fold results only after its twice-generated feature hash exactly matched original Phase 3: `242c22c9bfca6fef70a7e162a7902a6fb33647c3637824f3fcb9d6c8fe815293`. Scenario-matched baselines and skills were regenerated.
- Original Phase 3 was confirmed asymmetric. Original positive-skill conclusions were 1h false, 3h true, 6h true. Both fair scenarios were positive at 1h, 3h and 6h; only the 1h conclusion changed.
- Scenario A macro MAE/RMSE/skill: 1h `2.9032 / 3.8764 / 0.0401`; 3h `3.8674 / 5.1176 / 0.1249`; 6h `4.2806 / 5.6215 / 0.1761`.
- Scenario B macro MAE/RMSE/skill: 1h `3.4929 / 4.6477 / 0.1113`; 3h `4.0193 / 5.3059 / 0.1554`; 6h `4.3384 / 5.6916 / 0.1896`.
- All 24 strict fold/horizon embargo checks passed. Scenario A and B each had zero target-alignment, feature-cutoff, training, validation, target, metric-input or holdout-entry violations. The six-hour shared embargo remained active.
- All 360 original current-cutoff baseline rows were reproduced within maximum absolute metric difference `1.7763568394002505e-15`. Original Phase 3 output hashes remained unchanged. The immutable raw checksum remained `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.

### Reproducibility and quality checks

- Ran the complete Phase 3.1 generator twice from scratch: 1,322.3 seconds and 1,351.8 seconds. All six CSVs, the Markdown report and JSON manifest were byte-identical across runs; output signature `a943af05c77e25bcd3edeca70c2c44f6c718f57ef5b25bcf59563a25cd7d17dd`.
- Independently recomputed every fold-row persistence-relative skill from the generated table; maximum difference was `6.661338147750939e-16`.
- `python -m pytest -q`: 38/38 passed.
- `python -m unittest discover -s tests -v`: 38/38 passed.
- `python -m ruff check src scripts tests`: passed.
- `python -m compileall -q src scripts tests`: passed.
- `python -m pip check`: passed (`No broken requirements found`).
- `git diff --check`: passed; Git emitted only line-ending conversion warnings.

### Files created

- `reports/phase3_information_set_fairness_audit.md`
- `reports/tables/phase3_information_set_scenarios.csv`
- `reports/tables/phase3_information_set_summary.csv`
- `reports/tables/phase3_information_set_fold_metrics.csv`
- `reports/tables/phase3_information_set_regional_metrics.csv`
- `reports/tables/phase3_information_set_feature_ablation.csv`
- `reports/tables/phase3_original_vs_fair_comparison.csv`
- `experiments/manifests/phase3_information_set_manifest.json`

### Files modified

- `scripts/run_phase3_information_set_audit.py`
- `src/pm25_forecasting/evaluation/information_set.py`
- `src/pm25_forecasting/features/pm25_features.py`
- `tests/test_information_set_fairness.py`
- `PROGRESS.md`
- `DECISIONS.md`
- `KNOWN_LIMITATIONS.md`

### Gate and next action

- Final verdict: `PASS WITH OPERATIONAL ASSUMPTION`.
- Final holdout remains fully sealed and unevaluated.
- Phase 4 SHAP is approved under the primary Scenario B operational assumption, with Scenario A retained as sensitivity evidence. Phase 4 was not started; stop after this audit as requested.

## 2026-07-15 - Phase 3.2 historical weather feasibility, availability and mapping gate

### State and boundary verification

- Re-read root `AGENTS.md`, the attached Phase 3.2 task, all requested Phase 1/2/3/3.1 evidence, current configs/source/tests, Git history/status and project materials.
- Confirmed corrected Phase 2 v2 remains active, Phase 2 v1 remains superseded, and Phase 3.1 remains `PASS WITH OPERATIONAL ASSUMPTION`.
- Preserved primary PM2.5 Scenario B (`issue_time=t`, newest observation `y(t-1)`, target `y(t+h)`); Scenario A remains sensitivity-only.
- Confirmed the final holdout stayed sealed. No holdout PM2.5 values were requested or evaluated. The raw PM2.5 SHA-256 remained `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69` before and after the audit.
- Pre-change regression status was 38/38 pytest and 38/38 unittest passing.

### Official-source audit and preserved evidence

- Verified five NEA/data.gov.sg annual weather collections: air temperature `2246`, relative humidity `2278`, rainfall `2279`, wind speed `2280` and wind direction `2281`; verified matching real-time dataset IDs/API paths, official download flow, pagination, anonymous rate limits and the Singapore Open Data Licence.
- Preserved 106 official responses plus response headers/checksums in immutable audit snapshot `data/audit/weather_samples/20260715T181500+0800/`. The snapshot includes collection metadata, one count/schema row for each of 45 annual datasets, 2024 terminal-row checks, nine pre-holdout point dates per variable, one daily paginated sample per variable and pre-holdout PM2.5 region-label metadata.
- A first acquisition attempt ended at the local process time limit after preserving a partial set of response/header files. It has no manifest, is explicitly marked incomplete and is excluded from analysis; no evidence was overwritten or deleted.
- No annual archive was downloaded. Official metadata/count queries enumerate 285,808,679 station-reading records across 45 files totalling approximately 48.69 GiB.

### Findings and gate

- Verified units/definitions: temperature `deg C`; humidity `percentage`; rainfall 5-minute total in `mm`; wind speed 10-minute mean at 1-minute resolution in `knots`; wind direction corresponding mean in `degrees`.
- Exact all-variable annual-archive intersection is `2016-12-08T12:00:00+08:00` to `2024-12-31T23:00:00+08:00`. Recommended clean candidate period is `2017-01-01T00:00:00+08:00` to `2024-12-31T23:00:00+08:00`, retaining 70,128 PM2.5 development hours (about 71.64%) and fully supporting six existing folds without redesign.
- Sampled 88 distinct official weather station IDs with valid coordinates; variable station counts ranged from 11-16 for humidity, 12-18 for temperature, 12-19 for each wind variable and 49-75 for rainfall across sampled dates.
- No official station-to-five-region membership table or machine-readable air-quality-region polygon was found. Frozen deterministic nearest-official-label-centroid mapping covers all five regions; 29/88 stations are uncertainty-flagged and require review.
- Exact interval interpretation remains `TIMESTAMP SEMANTICS NOT DOCUMENTED`. Exact observation-to-publication latency/hour-boundary availability remains `WEATHER PUBLICATION LATENCY NOT DOCUMENTED`.
- Recommended W2 (weather observations through `t-2`) as the conservative primary weather candidate; W1 (`t-1`) remains sensitivity-only pending full record-level latency evidence.
- Sparse observed-row samples contained zero null/invalid/duplicate readings, but this is not archive completeness. Full missingness, long-gap and station-lifecycle findings remain blocking evidence for model training.
- Overall verdict: `CONDITIONAL GO`. All five variables are conditionally approved for checksummed 2017-2024 acquisition and full QC only. Weather feature generation/model training, SHAP and Streamlit were not started and remain unapproved by this gate.
- RQ1 and RQ3 remain partially testable over the restricted period; neither is answered. Estimated next QC preparation is 4-7 working days with roughly 80-100 GiB transient storage if all five variables share one streaming ingestion framework.

### Files and quality checks

- Added the source config, audit helper/runner, eleven focused tests, two reports, fifteen CSV evidence tables, three SVG diagnostics, the gate manifest and immutable audit-only response snapshots.
- Updated `docs/data_source_audit.md`, `DECISIONS.md`, `KNOWN_LIMITATIONS.md` and this progress record without rewriting prior evidence.
- Visually rendered and checked all three SVGs. Revised the coordinate diagnostic to show uncertainty rings and the sparse-sample missingness chart to label verified 0.00% values explicitly.
- `python -m pytest -q`: 49/49 passed.
- `python -m unittest discover -s tests -v`: 49/49 passed.
- `python -m ruff check src scripts tests`: passed.
- `python -m compileall -q src scripts tests`: passed.
- `python -m pip check`: passed (`No broken requirements found`).
- `git diff --check`: passed; Git emitted only line-ending conversion warnings.

# 2026-09-05 - Runnable Forecast Vertical Slice v0 strict replay provenance block

- Resumed the interrupted uncommitted working tree without reverting or overwriting the existing feature adapter and readiness artefacts.
- Revalidated `validation_fold_06` against the frozen Phase 3.3B-1 split manifest and Phase 3.3B-2 checkpoint ledger: outer validation is 2024-09-03 13:00 through 2024-12-02 12:00 SGT, with a shared six-hour embargo and Scenario B FG0 semantics.
- Verified the required 96-feature `FG0_PM25` booster hashes for 1h/3h/6h are `38fc044c...14f0`, `e5a489a7...4609`, and `9311aae6...72c8`.
- Scanned all 54 Phase 4 SHAP archives containing serialized booster bytes. None matches a required FG0 hash. The fold-06 Phase 4 boosters are 114-feature `FG_WIND` models and exactly match the frozen FG_WIND hashes instead.
- Stopped at the mandatory provenance gate. No model was refitted, no CLI prediction was emitted, no final-holdout data was loaded, and no frozen result was changed.
- Added `reports/runnable_vertical_slice_v0_implementation.md` with the full discrepancy and verdict `STRICT REPLAY VERTICAL SLICE BLOCKED`.
- Verification: the first sandboxed pytest run produced 184 passes and 19 filesystem-permission errors; the normal-permission rerun passed all 203 tests in 20.99 seconds. `pip check`, Ruff and `git diff --check` passed. A real strict-replay CLI run was not possible because the required persisted FG0 boosters and CLI entry point are absent.

# 2026-09-05 - FG0 fold-06 strict-replay model pack reconstruction

- Used the separately authorised deterministic reconstruction route for only the three frozen `validation_fold_06` `FG0_PM25` horizons. Provenance for the Scenario B training/validation populations, 96-feature contract, split, parameter set, seed, XGBoost version, and checkpoint identities passed before fitting.
- Reconstructed the 1h, 3h, and 6h pooled direct XGBoost models with no tuning or model selection. All 32,400 retained historical predictions passed absolute tolerance `1e-12`; maximum horizon differences were `7.105427357601002e-15`, `7.105427357601002e-15`, and `3.552713678800501e-15`. Every retained regional/macro MAE and RMSE reproduced exactly.
- Persisted the dedicated pack at `models/strict_replay/fg0_validation_fold_06/` only after all equivalence gates passed. The reconstructed booster SHA-256 values exactly match the historical hashes for all three horizons; persisted-load smoke checks were also exact.
- Added the fail-closed reconstruction helpers, runner, focused tests, machine-readable pack manifest, and `reports/strict_replay_fg0_fold06_reconstruction.md`. The original bytes were not recovered; `recreated_model=true` and `original_booster_bytes_recovered=false` remain explicit.
- The final holdout remained sealed. No 2025-2026 weather acquisition, new model selection, tuning, Streamlit, MQTT, ThingsBoard, TCN/GRU, or Vision work occurred.
- Final validation: `python -m pytest -q` passed all 207 tests in 14.03 seconds; `python -m pip check` reported no broken requirements; and `python -m ruff check src scripts tests` passed.

# 2026-09-05 - Runnable strict FG0 historical replay CLI + JSON

- Finished the previously interrupted vertical slice without reverting the bounded Scenario B feature adapter or the reconstructed model-pack work.
- Added immutable `ForecastRequest`, `ForecastPoint`, historical-observation, presentation-trend, provenance, and `ForecastResult` contracts under `src/pm25_forecasting/forecasting/` with stable `forecast_result_v1` JSON.
- Added `configs/forecast_vertical_slice_v0.json` and a fail-closed inference runtime. It accepts only exact SGT hours inside `validation_fold_06`, loads no row after `t-1`, reuses the authoritative FG0 builder for five x 96 `float32` rows, validates the feature/spec/config and all three model hashes, and performs no training or target-truth lookup.
- Added `scripts/run_historical_forecast.py` with human output, JSON stdout and JSON-file output. Trend is explicitly `DERIVED_PRESENTATION_ONLY`: zero-threshold direction of the +6h continuous forecast versus the latest available `t-1` observation, not a classifier or warning threshold.
- Real execution at `2024-10-15T14:00:00+08:00` loaded the three verified fold-06 boosters and returned all five regions and 15 forecast points. The machine result was written to `reports/examples/strict_replay_20241015T1400+0800.json`; a separate `--json` stdout smoke check parsed successfully.
- The 22 new integration/safety tests cover interval bounds, holdout rejection, timezone handling, five-region/three-horizon completeness, target timestamps, feature/hash/model provenance, deterministic predictions, checkpoint equivalence, JSON, missing/tampered artefacts, insufficient history, future-data rejection, training cutoffs, trend status, and absence of a fit/target-construction path.
- Final validation: 229/229 pytest tests passed in 23.67 seconds; `pip check` reported no broken requirements; and Ruff passed.
- Procedural incident: a pre-implementation `Get-FileHash` command mistakenly read the complete processed wide CSV, whose suffix contains the sealed holdout. No holdout row was parsed, displayed, scored, or used in any scientific or implementation choice. The runtime itself remained prefix-bounded and did not access the holdout, but this session cannot claim zero byte-level holdout-file access; the overall completion verdict is therefore conditional.
- No model was trained/refitted or selected. No weather, Streamlit, MQTT, ThingsBoard, edge, TCN/GRU, Vision, or Phase 6 evaluation work was performed. No commit or push was made.

# 2026-09-05 - Final holdout byte-level access incident adjudication

- Completed a documentation-only governance adjudication of the checksum
  incident recorded during Runnable Forecast Vertical Slice provenance work.
- Classified the access in three layers: byte-level procedural access occurred;
  semantic/value inspection is not established; scientific evaluation access is
  not established.
- Retired future absolute claims of zero byte access. The permitted qualified
  status is `sealed for scientific evaluation with a recorded byte-level access
  incident`.
- Recorded the verdict `SCIENTIFIC FINAL-HOLDOUT BLINDNESS PRESERVED` because,
  on the established evidence, no holdout value was parsed or displayed, no
  holdout prediction or metric was produced, and no model selection,
  hyperparameter tuning, or changed scientific conclusion used holdout
  evidence.
- Kept Phase 6 `NOT STARTED / NOT AUTHORISED`. No replacement holdout was
  created or inspected, and no data, model, manifest, checkpoint, frozen
  scientific report, or frozen result was modified.
- Added a prevention rule requiring future audit/checksum work to use only
  development-only files or bounded development-only ranges that physically
  exclude the holdout; whole-file hashing of any container with a sealed
  holdout suffix is prohibited.
- Created
  `reports/final_holdout_byte_access_incident_2026-09-05.md` and updated only
  `DECISIONS.md`, `KNOWN_LIMITATIONS.md`, and `PROGRESS.md`.
- Governance-task validation: `git diff --check` passed with line-ending
  notices only; `git status --short` preserved all pre-existing vertical-slice
  changes and added only the three governance modifications plus the incident
  report; `git diff --stat` completed, with untracked files reported by status
  rather than the default stat output.
- No tests, model runs, data commands, checksum commands, commit, or push were
  performed because this task was limited to documentation and governance.

# 2026-09-05 - Streamlit strict historical replay demonstrator v0

- Implemented `streamlit_app.py` as the first user-facing consumer of the
  verified `ForecastRequest -> forecast_strict_replay -> ForecastResult` path.
  The app contains no feature engineering, model loading/checksum logic,
  training, refitting, model selection, or tuning path.
- Added pure presentation helpers under
  `src/pm25_forecasting/dashboard/historical_replay.py` for config-derived
  replay controls, five-region display rows, chart records, compact provenance,
  unchanged JSON export, and runtime-error propagation.
- Added a date/hour-only SGT selector constrained to
  `validation_fold_06` (`2024-09-03T13:00:00+08:00` through
  `2024-12-02T12:00:00+08:00`) with default
  `2024-10-15T14:00:00+08:00`. Final-holdout dates are not selectable and the
  runtime remains the authoritative fail-closed validator.
- Added five region containers, a current-versus-forecast line chart, compact
  provenance and limitation panels, and canonical `forecast_result_v1` JSON
  download. The application uses the incident-qualified final-holdout wording
  and makes no zero-byte-access claim.
- Added only the direct dependency `streamlit==1.63.0` to `pyproject.toml` and
  `requirements.txt`. Installation retained NumPy 2.2.6, pandas 2.3.3,
  scikit-learn 1.7.2, and XGBoost 3.1.2 unchanged; `pip check` passed.
- Added nine focused Streamlit-adapter tests. The final complete-suite rerun
  passed 238/238 tests in 22.78 seconds with normal Windows
  temporary-directory permissions.
  The first sandboxed run produced 213 passes and 25 permission-only failures;
  no code defect was implicated.
- Ruff passed for `src`, `scripts`, `tests`, and `streamlit_app.py`.
- Started Streamlit 1.63.0 locally on `localhost:8501` and used the in-app
  browser to execute the real default replay. All five displayed region values,
  trends, and statuses matched the verified CLI example; the chart, provenance,
  limitations, and JSON download control rendered. A fresh-server rerun had no
  application exception. Streamlit's built-in Vega chart layer emitted
  non-fatal `Infinite extent` console warnings while the chart remained visible
  and interactive.
- Created `reports/streamlit_historical_replay_v0_implementation.md` and added a
  concise launch section to `README.md`.
- No live API, 2025-2026 weather, FG_WIND, TCN, GRU, Vision, MQTT, ThingsBoard,
  Raspberry Pi, edge inference, or Phase 6 work was performed. No model was
  trained/refitted/selected, the final holdout was not requested by the app,
  and no commit or push was made.

# 2026-09-05 - D1 Forecast Service + MQTT v0

- Continued the interrupted D1 task from the current working tree. Initial
  `git status --short` and `git diff` were clean, proving that the previously
  rejected proposed edits to `configs/mqtt_v0.json`, `pyproject.toml`, and
  `requirements.txt` had not reached the filesystem. Preserved all committed
  strict-replay and Streamlit work without reverting or rewriting it.
- Revalidated the D0 decisions and implemented Eclipse Paho 2.1.0 with MQTT
  3.1.1, five deterministic `pm25/v0/forecast/<region>` topics, QoS 1,
  `retain=false`, and SHA-256 message identity derived from
  `region + issue_time + model_version`. `published_at` is separate transport
  metadata and does not alter scientific `issue_time` or dedupe identity.
- Added `configs/mqtt_v0.json`, pinned the direct dependency in
  `pyproject.toml` and `requirements.txt`, and added the transport package under
  `src/pm25_forecasting/transport/`. The package validates the configuration,
  projects one canonical `ForecastResult` into five regional payloads, validates
  subscriber messages, waits for QoS 1 acknowledgements, and fails with
  actionable broker errors.
- Added `scripts/publish_historical_forecast.py` and
  `scripts/subscribe_forecasts.py`. Only the publisher entry point calls the
  existing strict historical replay runtime; MQTT itself contains no feature
  builder, model loader, training, or separate inference path.
- Added 15 focused D1 tests covering the configuration, regional topics,
  five-region/three-horizon payloads, exact strict-replay values, provenance,
  deterministic identity, publish-time separation, serialization, malformed
  and tampered message rejection, incomplete results, QoS acknowledgement,
  broker failure, subscriber behavior, and absence of a second forecasting
  pipeline.
- No Mosquitto command, MQTT-related service, or TCP listener on port 1883 was
  present. A real publisher run for `2024-10-15T14:00:00+08:00` produced the
  valid development-fold forecast, reached `localhost:1883`, and returned the
  intended external-broker-required error. No broker was installed or managed;
  the exact user-run round-trip procedure is recorded in
  `reports/d1_mqtt_forecast_transport_v0_implementation.md`.
- Updated `README.md`, `DECISIONS.md`, and `KNOWN_LIMITATIONS.md` narrowly so
  current deployment status, MQTT limits, and the user-managed broker boundary
  are no longer described by stale D0-only wording.
- Full validation: `python -m pytest -q` passed 253/253 tests in 28.21 seconds;
  `python -m pip check` reported no broken requirements; and
  `python -m ruff check src scripts tests streamlit_app.py` passed.
- D1 did not read, hash, inspect, parse, score, copy, or otherwise access the
  final holdout. Its qualified status remains sealed for scientific evaluation
  with a recorded prior byte-level procedural access incident. No live NEA
  ingestion, 2025-2026 weather, FG_WIND deployment, ThingsBoard, Raspberry Pi,
  edge inference, TCN, GRU, Vision, Phase 6, commit, or push occurred.
- Verdict: `D1 MQTT FORECAST TRANSPORT CONDITIONALLY COMPLETE`; only a real
  publish/subscribe round trip through a user-managed external broker remains.

# 2026-09-05 - D1 MQTT real-broker smoke-test closure

- Closed the only remaining D1 condition with an established real localhost
  publish/subscribe round trip through Mosquitto 2.1.2 running as a Windows
  service on `localhost` / `127.0.0.1` / `::1`, port `1883`.
- The publisher successfully sent five MQTT messages with QoS 1 and
  `retain=false`, one on each regional topic:
  `pm25/v0/forecast/north`, `pm25/v0/forecast/south`,
  `pm25/v0/forecast/east`, `pm25/v0/forecast/west`, and
  `pm25/v0/forecast/central`.
- The validating subscriber received and accepted all five messages and ended
  with `SUBSCRIBER COMPLETE: 5 valid message(s)`.
- All five payloads used strict-replay issue time
  `2024-10-15T14:00:00+08:00`; their forecast values matched the previously
  verified CLI and Streamlit strict-replay outputs.
- Updated only the D1 implementation report and this progress ledger. No code,
  dependency, configuration, test, model artefact, scientific result, or
  holdout-governance change was made.
- No final-holdout data were accessed or scored during this documentation-only
  closure. The established prior byte-level procedural access incident and its
  qualified scientific-blindness status remain unchanged.
- Final verdict: `D1 MQTT FORECAST TRANSPORT COMPLETE`.
- Documentation validation: `git diff --check` passed with line-ending notices
  only; `git status --short` listed the pre-existing D1 working-tree changes and
  the two closure documents; `git diff --stat` completed for six tracked files
  and, as expected, did not include the untracked D1 implementation report.
- No commit or push was performed.

# 2026-09-05 - D3A edge-inference feasibility v0

- Completed a measurement-only feasibility baseline for the unchanged verified fold-06 `FG0_PM25` strict-replay runtime at development issue time `2024-10-15T14:00:00+08:00`.
- Added the isolated reusable harness `scripts/benchmark_d3a_edge_inference.py`. It times the existing runtime through transparent wrappers and records fresh-process startup/import, model verification/loading, bounded history loading, feature construction, DMatrix/prediction, complete-request, CPU-time and RSS evidence. It contains no training, refitting or conversion route.
- Recorded 15 fresh-process requests, three warmups and 50 measured warm-process requests. All 65 measured requests returned `SUCCESS`, one deterministic result identity and prediction hash, and `final_holdout_accessed_by_runtime=false`.
- Measured model pack: 400,749-byte 1h booster, 401,701-byte 3h booster and 403,401-byte 6h booster; 1,205,851 bytes (`1.150 MiB`) total or 1,230,614 bytes (`1.174 MiB`) including the manifest; 150 trees/rounds and 96 features per horizon.
- Host results: cold-process completion mean/median/p95/std `2670.08/2656.85/2743.55/46.81 ms`; warm complete request `553.15/547.58/583.37/17.41 ms`; model load mean `23.39 ms`; feature construction including history load mean `506.81 ms`; native DMatrix plus prediction mean `12.26 ms`.
- Memory results: mean bare-worker RSS `31.88 MiB`; warm steady-state RSS `302.58 MiB`; mean/p95 request peak `334.76/339.84 MiB`; mean observed RSS delta across three booster loads `0.44 MiB`. The full host research `.venv` is `855.90 MiB`, distinct from the `1.174 MiB` model pack.
- Audited the headless inference boundary. Candidate direct edge dependencies are CPython, project inference/config files, NumPy, pandas and XGBoost with resolver-required transitives; Paho is conditional on MQTT. scikit-learn, Streamlit, SHAP and matplotlib are not required by the headless FG0 path. No dependency was removed or changed.
- Documented exact offline input semantics: 168 contiguous hourly timestamps ending at `t-1`, all five regional PM2.5 series, quality/timestamp context, locally derived calendar features, no future or invented observations, and fail-closed `ONLINE` / `OFFLINE EDGE` / `STALE` behavior.
- Assessed official Raspberry Pi category specifications and current Linux AArch64 package availability. A 64-bit Raspberry-Pi-class device with at least 2 GB RAM is a plausible D3B measurement target, but D3A does not select or justify purchasing hardware from specifications alone.
- Froze the future edge fidelity gate at `abs(edge_prediction - verified_host_prediction) <= 1e-12` for every region/horizon plus the full canonical `ForecastResult` contract. No conversion or reduced-fidelity model is authorised.
- Created `reports/d3a_edge_inference_feasibility_v0.md` and machine-readable model, dependency, environment, aggregate benchmark and raw-sample tables under `reports/tables/`.
- D3A made no new final-holdout access and no final-holdout prediction, score, model selection or scientific conclusion. Status remains sealed for scientific evaluation with a recorded byte-level access incident.
- Verdict: `EDGE INFERENCE FEASIBILITY CONDITIONAL`. Recommended D3B is a native pinned-stack measurement and strict cross-host fidelity trial on an available real 64-bit Linux Raspberry-Pi-class SBC before purchase selection or any conversion experiment.
- Validation: the updated benchmark harness passed Ruff and a 2-cold/2-warm smoke run; the complete repository Ruff check passed; `pip check` reported no broken requirements; and the full suite passed 253/253 tests in 22.22 seconds. An initial sandboxed suite run had 25 temporary-file permission failures and 228 passes; rerunning unchanged with normal temporary-file access resolved all 25, confirming an execution-policy limitation rather than a test defect.
- No commit or push was performed.

## 2026-12-07 — MSc GitHub release preparation

- Prepared the Viva-confirmed Futuristic Demo Edition on a separate release worktree based on the remediated main revision. Preserved research code, the R6.4.1/R3.1 evidence boundary and the original P001 disclosure.
- Ran the Windows launcher preflight and first-run installation, local Edge checks for all modes, exact replay comparisons, a local MQTT smoke and focused pytest and Ruff checks. The checkpoint-only integration check needs the authorised local database.
- Scanned current and reachable historical paths and content with protected row objects excluded from content inspection. The release scope documents the current-tree exclusions and historical residuals. Independent review is required before a main merge or external handoff.

## 2026-12-07 — Lock the reviewer environment

- Generated the uv lock with Python 3.12 as the default reviewer interpreter. Kept core runtime versions and split the CPU dashboard, developer tools, research plotting/SHAP, and archived CUDA setup.
- Verified lock freshness, a clean Windows sync and package compatibility, the original batch launcher and the pip fallback. Checked the shell wrapper using Git Bash and resolved binary wheels for macOS and Linux target architectures. Native macOS and Linux runs remain untested.
- Verified all 12 model packs, both offline replay modes and the wind replay's 90 exact baseline values. The reviewer environment document links to the install record and resource checksums. The frozen research, dissertation and Viva materials retain their previous authority.

## 2026-12-07 — Prepare the repository for peer review

- Added English navigation for the release, examples, research and historical evidence, plus a screenshot-led walkthrough and expected replay values. Preserved the runtime paths and all frozen scientific materials.
- Used the README commands in a new shallow GitHub clone with a fresh locked environment and uv cache. Edge completed all three modes online. With the live source blocked, both replay modes rendered and the 90 paired exports remained exact.
- Recorded the tested revision, 23 resource digests, 12 model preflight, and 48 passing focused tests in docs/PEER_REVIEW_VERIFICATION.md. Existing private access and P001 remain in force.
