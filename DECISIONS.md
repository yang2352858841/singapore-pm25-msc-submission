# Decisions

## 2026-09-30 — Register the controlled v0.9.3 scholarly working successor

- **Decision:** Register `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.9.3_A5_Academic.docx`
  as the local `CURRENT_HUMAN_DRAFT`; retain v0.9.2 byte-for-byte as the previous
  committed `HISTORICAL_REFERENCE` baseline. Preserve all dated earlier records.
- **Evidence:** The user-authorised full package was integrated once. The saved
  successor passes hash, citation, duplicate/stale-text, frozen-result consistency
  and 19-page visual checks; see `reports/V093_SCHOLARLY_REVISION_INTEGRATION_REPORT.md`.
- **Alternatives rejected:** Substitute the Literature Review-only package,
  repeat replacements, apply optional G4 cuts, or infer identity/format details.
- **Reason:** The new working draft needs current registration without changing
  scientific authority or losing its immutable source baseline.
- **Consequences:** Word counts are 14,372 overall and 12,918 in I-XIII; 34 unique
  Harvard references are retained, 31 cited and three preserved uncited. Four
  cover fields and institutional Harvard/count/template requirements remain
  pending. No training, refitting, scoring, holdout access, commit or push occurs.
  v1.0 remains reserved for confirmed final submission.
- **Revisit condition:** Official requirements or identity details are supplied,
  or a further explicitly authorised versioned successor is registered.

## 2026-09-30 — Register v0.9.2 as the current human dissertation baseline

- **Decision:** Register
  `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.9.2_A5_Academic.docx`
  as `CURRENT_HUMAN_DRAFT`. Reclassify v0.9 as the preserved
  `HISTORICAL_REFERENCE` editorial predecessor. The dated v0.9 registration
  below remains the record of the earlier decision.
- **Evidence:** Commit `c8dca89f8aadbd954be804df9ca34018a9407a96`
  contains the v0.9.2 dissertation baseline. The read-only pre-viva audit
  identifies the stale current-draft registration as discrepancy D1 and finds
  no contradiction in the audited scientific or engineering claims.
- **Alternatives rejected:** Keep v0.9 marked current or rewrite its dated
  registration instead of preserving that historical decision.
- **Reason:** Current-document status must point to the committed baseline
  while retaining the version history.
- **Consequence:** v0.9.2 is the baseline for viva slides and script; v0.9
  remains historical. Version v1.0 remains reserved. This registration changes
  no research question, scientific result or fitted model.
- **Revisit condition:** A later versioned dissertation successor is explicitly
  registered as the current human draft.

## 2026-09-23 — Register v0.9 as the submission-oriented editorial dissertation draft

- **Decision:** Register
  `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.9_A5.docx` as the current
  `CURRENT_HUMAN_DRAFT`. Reclassify v0.8 as the unchanged
  `HISTORICAL_REFERENCE` full-system pre-editorial draft. Reserve v1.0 for the
  final submitted dissertation after Canvas-dependent requirements are
  confirmed.
- **Evidence:** The successor implements the completed Phase 8B audit without
  changing the two dissertation RQs, scientific model route or released
  results. It adds critical literature synthesis, explicit design rationale,
  layered testing evidence, LSEP analysis, contribution framing, captions and
  cross-references. Word reports 10,114 words across 16 fully inspected pages;
  package, identity, citation, figure, table, placeholder and exact-number
  checks pass.
- **Alternatives rejected:** overwrite v0.8; promote v0.9 to v1.0 before
  confirming the official template and word-limit interpretation; rerun any
  model or final-holdout evaluation; or invent missing student, supervisor,
  deadline, video or viva evidence.
- **Reason:** A versioned editorial successor improves submission readiness
  while preserving frozen scientific provenance and the separation between
  science, operational live inference and historical replay.
- **Consequence:** v0.9 is the dissertation baseline for the remaining Canvas,
  video and viva work. v0.8 remains recoverable historical evidence. No
  training, refit, rescore, post-score tuning or second holdout access is
  authorised.
- **Revisit condition:** Create v1.0 only after the official submission format,
  word-limit interpretation, identity fields and remaining submission
  deliverables are confirmed and final checks pass.

## 2026-09-19 — Register v0.8 as the full-system dissertation working draft

- **Decision:** Register
  `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.8_A5.docx` as the current
  `CURRENT_HUMAN_DRAFT`. Retain v0.7 unchanged as the historical final-science
  reference before Phase 7 engineering integration. Reserve v1.0 for
  submission-ready finalisation.
- **Evidence:** The successor integrates the frozen Phase 6 release with the
  completed Phase 7A live runtime, Phase 7B dual-mode Streamlit boundary, Phase
  7C operational refit and Phase 7D localhost MQTT/demo evidence. It passed
  exact-value, model-identity, citation/reference, structural and 14-page visual
  checks.
- **Alternatives rejected:** overwrite v0.7; merge scientific, live and replay
  model identities; treat the deployment refit as a new scientific evaluation;
  or label v0.8 as the final submitted dissertation.
- **Reason:** A versioned full-system successor is required to present the
  completed science and engineering architecture without altering frozen
  evidence or historical drafts.
- **Consequence:** v0.8 is the working dissertation baseline for final document,
  video and viva preparation. It does not authorise retraining, refitting,
  rescoring, post-score tuning or a second holdout access.
- **Revisit condition:** Replace it only with a versioned successor after
  identity placeholders, official submission format/word limit, citation and
  accessibility checks are complete.

## 2026-09-19 — Close Phase 7D as a localhost-first dual-mode demo

- **Decision:** Freeze `LIVE / CURRENT` and `HISTORICAL REPLAY` as visibly
  separate Streamlit and MQTT modes. Preserve D1 MQTT v0 and add the versioned
  `pm25_forecast_message_v2` / `pm25_mqtt_transport_v1` successor for the final
  demo. Bind Streamlit to `127.0.0.1`, retain QoS 1 and `retain=false`, and use
  deterministic message identity plus in-session duplicate suppression.
- **Evidence:** `reports/phase7d_demo_and_deployment_closure.md`,
  `reports/tables/phase7d_mqtt_live_smoke.json`,
  `reports/tables/phase7d_visual_qa.json` and 99 focused passing tests.
- **Alternatives rejected:** mutate the frozen v0 schema; merge live and replay
  identities; add a second inference path; transfer FG_WIND uncertainty; invent
  a rapid-rise/confidence threshold; require hardware; or deploy publicly
  without an existing host workflow.
- **Reason:** The canonical runtime and operational model are complete. Closure
  requires transport, provenance and demonstration consistency, not new ML.
- **Consequence:** Local dissertation/video demonstration may proceed. Public
  hosting and hardware remain optional and separately gated. The immutable
  Phase 6 release and v0.7 report are unchanged.
- **Revisit condition:** Revisit only for a named on-demand host, a supported
  rapid-rise/confidence policy, durable cross-process MQTT state, or optional
  hardware evaluation. None authorises retraining, rescoring or another refit.

## 2026-09-19 — Publish the post-evaluation FG0 deployment refit as a separate operational identity

- **Decision:** train exactly three pooled direct XGBoost deployment models as
  `fg0_pm25_deployment_refit_v1`, using the frozen `FG0_PM25`, 96-feature
  Scenario B, `xgb_p03_deeper_regularized`, seed-20260713 configuration and all
  legitimate observed PM2.5 targets through 2026-06-01. Switch only
  `LIVE / CURRENT` to this pack; preserve historical replay on
  `strict_replay_fg0_fold06_model_pack_v1`.
- **Evidence:** `reports/phase7c_fg0_deployment_refit.md`,
  `reports/tables/phase7c_fg0_deployment_refit_manifest.json`, three persisted
  model hashes, a successful official-source live smoke and 78 focused tests.
- **Alternatives rejected:** reuse the development fold-06 pack indefinitely;
  use the immutable scientific release models operationally; tune new
  hyperparameters; add weather or neural families; rescore the final holdout.
- **Reason:** scientific evaluation is complete, so a separately identified
  operational refit can use the maximum legitimate labelled history without
  changing the frozen score or claiming new scientific evidence.
- **Consequence:** live/current defaults to the deployment pack and exposes both
  operational and scientific identities. The Phase 6 release is unchanged;
  the refit's former-holdout training rows cannot support a new holdout claim.
- **Revisit condition:** a separately authorised new deployment version,
  source-contract change or public-deployment task. No scientific rerun follows
  from operational monitoring.

## 2026-09-19 — Integrate Phase 7A into Streamlit as a separate fail-closed mode

- **Decision:** extend the existing Streamlit entry point with explicit
  `HISTORICAL REPLAY` and `LIVE / CURRENT` modes. The live mode calls
  `run_live_forecast(root=ROOT)` exactly once through a presentation adapter,
  stores the returned `LiveForecastRun`, and renders no cards after failure.
- **Evidence:** `reports/phase7b_streamlit_live_mode_integration.md`, 83 focused
  runtime/replay/UI tests, and a real-source rendered smoke with five official
  observations, 15 forecasts, FRESH status and no browser exception.
- **Alternatives:** create a second dashboard; rebuild features or inference in
  Streamlit; transfer FG_WIND residual bands; add unsupported warning/elevated
  cues; silently fall back to replay or placeholder data.
- **Reason:** one application with explicit modes preserves the verified replay
  workflow while making source, time, freshness, current observations and
  experimental forecasts legible to demonstrators.
- **Consequences:** scientific and operational model identities are both
  visible and explicitly different. The only lightweight cue is the frozen
  rising/stable/falling presentation rule. API, history, feature-contract and
  model failures surface a code and technical diagnostics without fake output.
- **Revisit condition:** add cache/fallback, further risk cues, uncertainty or a
  deployment refit only under a separate governed task with supporting
  evidence.

## 2026-09-19 — Implement official-source Phase 7A without a deployment refit

- **Decision:** implement the live/current PM2.5 core with the official
  data.gov.sg / NEA v2 PM2.5 endpoint, exact five-region validation, a complete
  168-hour history requirement, the existing 96-feature FG0 builder and the
  verified fold-06 strict-replay model pack. Use a source-aware wrapper around
  the canonical `ForecastResult` and keep current observations separate from
  project forecasts.
- **Evidence:** official documentation defines hourly five-region PM2.5,
  observation/update timestamps and µg/m3 units; a real smoke test returned a
  complete history and 15 finite forecasts; focused and existing replay tests
  pass.
- **Alternatives rejected:** deployment refit; use the immutable final-science
  artefacts without a distinct operational identity; add weather; fabricate or
  forward-fill gaps; add an unnecessary third-party fallback; or duplicate the
  feature/inference implementation.
- **Reason:** this is the minimum live demonstration path consistent with the
  frozen Scenario B contract and completed scientific boundary.
- **Consequence:** Phase 7A is ready for Streamlit integration. The operational
  model remains `strict_replay_fg0_fold06_model_pack_v1`, not the Phase 6 model
  artefact set. The 90-minute stale threshold is an explicit provisional
  configuration value, not supervisor-approved. Official-source failure or
  insufficient history produces no forecast.
- **Revisit condition:** a documented official API schema/cadence change, a
  separately authorised deployment refit, an approved fallback/cache policy or
  Streamlit integration requirement warrants a versioned successor.
- **Evidence:** `reports/phase7a_live_pm25_ingestion_and_runtime.md`.

## 2026-09-18 — Validate and freeze the one-time Phase 6 final release

- **Decision:** accept the existing immutable release at
  `reports/final/phase6a_fg0_pm25_final_evaluation_v1` as the single
  authoritative Phase 6 scientific result. Mark scientific evaluation
  complete, retire the execution token through the persistent lock/release
  state and prohibit rerun, retuning, refitting or result-changing mutation.
- **Evidence:** all configured release paths exist; every execution-manifest
  hash, the release-marker manifest hash, CSV/JSON schema and row-count check
  passes. The current config, runner, engine, Strategy Freeze, Phase 6B1
  amendment, feature specification and Phase 3 configuration match the
  pre-score identities. There is one release marker, one execution lock, no
  staging directory and no second result.
- **Result:** final FG0 macro MAE is 3.6284726664301465, 4.202227215527399 and
  4.496690088058716 at 1 h, 3 h and 6 h. MAE skill versus matched persistence
  is 0.12561632277003942, 0.1728382458863813 and 0.20353667658642882.
  Final MAE is 3.6083734027840975%, 5.225387788384699% and
  4.1508594056734935% worse than the frozen six-fold development reference.
- **Alternatives rejected:** rerun `--execute`; invoke publication recovery on
  an already complete release; retune FG0; reintroduce weather; run TCN/GRU;
  alter thresholds, event definitions, routing or scores; or select a regional
  fallback from final results.
- **Reason:** the release is complete and the one-time protocol requires honest
  immutable reporting after score release. FG0 generalises positively versus
  persistence, while rare fixed-55 events and rapid rises remain serious
  weaknesses.
- **Consequence:** the final holdout is no longer sealed. It was accessed once
  under the frozen Phase 6A protocol. The earlier byte-level procedural access
  incident remains historical provenance. No post-score tuning or deployment
  refit is authorised. Report v0.6 remains unchanged; a versioned successor
  must integrate the final evidence.
- **Revisit condition:** only a demonstrated publication-integrity defect may
  trigger a governance review. It cannot authorise a second scientific
  evaluation or score-changing repair.
- **Evidence:** `reports/phase6c_final_holdout_evaluation_summary.md` and
  `reports/tables/phase6c_final_holdout_release_manifest.json`.

## 2026-09-18 — Replace the obsolete supervisor-confirmation token without changing Phase 6 science

- **Decision:** adopt the amendment-aware Phase 6B2 execution gate in
  `configs/phase6b_final_evaluation_v2.json`. Bind both the Phase 6A Strategy
  Freeze and Phase 6B1 contingency hashes; require an explicit one-time
  scientific authorisation that does not claim supervisor approval; retire the
  historical token containing `SUPERVISOR_FG0_FALLBACK_CONFIRMED`.
- **Evidence:** Phase 6B1 is frozen before score release and reclassifies
  supervisor acknowledgement as preferred/non-blocking absent an explicit
  controlling university rule. The fresh no-access preflight passes the
  amendment, protocol, config, output, lock, environment, disk and RAM checks
  with zero final evaluations. Tests prove the retired token fails before input
  access and every scientific config section equals v1.
- **Alternatives rejected:** edit historical Phase 6B evidence in place; retain
  a false supervisor-confirmation claim; weaken the deliberate one-time gate;
  or use this governance refresh to alter model, features, population, metrics,
  routes or post-score rules.
- **Reason:** the execution guard must truthfully implement current governance
  while preserving the exact frozen scientific protocol and audit trail.
- **Consequence:** Phase 6B2 is ready for separate one-time authorisation. The
  dry-run is not authorisation. Recovery remains publication-only, and an
  explicit controlling university rule supplied before execution still blocks.
- **Revisit condition:** only an integrity defect in the frozen identities or a
  controlling university rule supplied before execution. Final scores cannot
  be used to revise this gate.
- **Evidence:**
  `reports/phase6b2_amendment_aware_final_holdout_preflight.md` and
  `reports/tables/phase6b2_final_holdout_preflight.json`.

## 2026-09-18 — Reclassify unavailable supervisor acknowledgement without changing Phase 6 science

- **Decision:** freeze Phase 6B1 contingency amendment
  `phase6b1_supervisor_unavailable_contingency_amendment_v1`. Reclassify
  supervisor acknowledgement of the PM2.5-only `FG0_PM25` final route as
  `PREFERRED / DOCUMENTED IF AVAILABLE`, not a methodological blocker while
  the supervisor is unavailable, unless an explicit controlling university
  rule requires approval. Continue contact attempts and retain the separate
  explicit one-time execution-authorisation gate.
- **Evidence:** the current proposal defines `FG0_PM25` as the PM2.5-only
  backbone, tests weather for incremental value, requires final-period
  acquisition/provenance/QC only for a weather-enhanced final route and forbids
  post-hoc processing merely to preserve that route. Neither the reviewed
  proposal set nor supplied current university governance states that
  supervisor approval is required before holdout execution or PM2.5-only use.
  Phase 6A already freezes FG0 and states that unresolved weather does not block
  it.
- **Alternatives rejected:** claim retrospective supervisor approval; wait
  indefinitely on an unavailable acknowledgement; force a post-hoc weather
  route; reopen model selection; or make stale/risk/hardware/Vision choices
  scientific blockers.
- **Reason:** acknowledgement is desirable governance communication but is not
  part of leakage control, model selection, population definition, metrics or
  score-release integrity. An unavailable non-academic gate must not replace
  the proposal's scientific requirements.
- **Consequence:** the frozen Phase 6 protocol is unchanged. A fresh no-access
  preflight, an amendment-aware acknowledgement guard and separate explicit
  one-time execution authorisation remain required. The historical token that
  asserts supervisor confirmation must not be used. Later supervisor feedback
  is documented prospectively and cannot retroactively change a released score.
- **Revisit condition:** an explicit controlling university rule requiring
  supervisor approval is supplied before execution, or an integrity defect is
  found in the frozen scientific protocol. Supervisor disagreement received
  after score release is not authority to alter the released result.
- **Evidence:**
  `reports/phase6b1_supervisor_unavailable_contingency_amendment.md`.

## 2026-09-17 — Phase 6B runner readiness is conditional, not execution authority

- **Decision:** retain Phase 6A as the scientific authority and add one
  protocol-bound Phase 6 runner for `phase6a_fg0_pm25_final_evaluation_v1`.
  Classify the no-access preflight as conditionally ready: implementation
  checks pass, but supervisor confirmation of the PM2.5-only FG0 fallback and
  separate explicit one-time execution authorisation are still required.
- **Evidence:** `reports/phase6a_pre_final_strategy_freeze.md`,
  `reports/tables/phase6a_strategy_freeze.json`,
  `reports/phase6b_final_holdout_execution_preflight.md` and
  `reports/tables/phase6b_final_holdout_preflight.json`.
- **Alternatives rejected:** treating the preflight as authorisation; making
  stale/live, risk-cue, Vision or hardware decisions scientific blockers;
  permitting a rerun, route fallback, weather/neural branch or deployment
  refit inside final evaluation.
- **Reason:** the runner can now enforce the frozen scientific contract and
  one-time release semantics without holdout access, while preserving the
  recorded human governance gate and the separation between science and
  operations.
- **Consequence:** no final scientific fit or score may be produced until both
  remaining gates are explicit. After release, no retuning or result-changing
  substitution is permitted. Recovery is publication-only.
- **Revisit condition:** none for the frozen scientific protocol; only an
  identity-preserving technical repair before score release, or a separately
  governed response to a failed publication step.

## 2026-09-17 - Freeze the PM2.5-only final scientific strategy before Phase 6

- Decision: Complete Phase 6A Strategy Freeze under
  `phase6a_pre_final_strategy_freeze_v1`. Use pooled direct XGBoost
  `FG0_PM25` as the primary and only current final scientific route, with the
  exact 96-feature Scenario B contract and frozen
  `xgb_p03_deeper_regularized` configuration. Freeze protocol
  `phase6a_fg0_pm25_final_evaluation_v1` for a separately authorised one-time
  final evaluation; do not execute it in Phase 6A.
- Evidence: TCN `tcn_01` and GRU `gru_01` are complete and underperform FG0 at
  every horizon. The existing Phase 3.3B-2 nested procedure selected p03 in all
  18 FG0 fold/horizon cells. Final-period weather update provenance remains
  unresolved, while the PM2.5-only route does not require weather.
- Alternatives rejected: post-hoc neural expansion; a new XGBoost search;
  weather-dependent final evaluation; mixed unlabeled FG0/FG_WIND results;
  applying FG_WIND residual bands to FG0; changing routing or thresholds after
  final scores; or making Vision/hardware a final-evaluation prerequisite.
- Reason: This is the simplest auditable route supported by the closed matched
  development comparison and it preserves final-holdout independence.
- Consequences: Phase 5B remains closed. Weather stays development-stage
  explanatory/predictive evidence unless provenance is separately resolved
  before holdout access. Live input, stale handling and lightweight risk cues
  are operational policies separate from scientific scoring. No formal
  uncertainty guarantee is claimed. A later deployment refit must receive a
  new identity and cannot alter final scientific claims.
- Supervisor confirmation: PM2.5-only fallback if weather remains unresolved;
  stale anchored-output policy; risk-cue depth; and whether optional
  edge/hardware work continues after final evaluation. Vision and optional
  hardware are not blockers.
- Revisit condition: Only a demonstrated integrity defect in the frozen FG0
  feature/configuration/selection evidence before holdout access. Final-holdout
  scores, model preference or desire for a more complex route are not revisit
  conditions.
- Evidence: `reports/phase6a_pre_final_strategy_freeze.md` and
  `reports/tables/phase6a_strategy_freeze.json`.

## 2026-09-17 - Close Phase 5B and retain FG0 as the PM2.5-only development candidate

- Decision: Close the learned-temporal comparison. TCN `tcn_01` and GRU
  `gru_01` are both scientifically complete and neither replaces
  `FG0_PM25`. Select `FG0_PM25` as the Phase 5B PM2.5-only development
  candidate/default for Strategy Freeze. Authorise no further neural tuning,
  epochs, seeds, configurations or families.
- Evidence: GRU completed the frozen 91-fit schedule with 91 complete and zero
  pending/running/interrupted/failed fits. All 91 checkpoint manifests and 273
  member files pass identity/size/SHA-256 validation; 54 outer cells reconcile
  to 583,200 predictions, 972 metrics and 54 summaries; repeat difference is
  0.0. GRU MAE is 3.777887/4.454445/4.832043 at 1h/3h/6h versus FG0
  3.502104/3.993549/4.317478. GRU fails every predictive branch of the frozen
  promotion rule. TCN had already failed that rule.
- Alternatives rejected: Promote GRU because it beats persistence; prefer TCN
  because it is better than GRU; add architectures, epochs, seeds or a new
  family after outer results; mix older eight-fold metrics into the six-fold
  comparison; or use the final holdout to break the tie. None satisfies the
  preregistered matched-information rule.
- Reason: Both neural candidates increase error over the simpler matched FG0
  reference at every horizon. Integrity and reproducibility establish a valid
  negative result; they do not create predictive eligibility.
- Consequences: Phase 5B is `CLOSED`. Strategy Freeze is the next governance
  gate. `FG_WIND` remains a separate weather-enhanced development candidate,
  while `FG0_PM25` remains the available PM2.5-only fallback if current-weather
  provenance is unresolved. The final holdout remains sealed for scientific
  evaluation with a recorded byte-level access incident.
- Revisit condition: Only a demonstrated integrity or matched-population error
  in the frozen TCN/GRU evidence. Model underperformance or preference for a
  neural result is not a revisit condition.
- Evidence: `reports/phase5b_gru_development_milestone_summary.md`,
  `reports/phase5b_learned_temporal_comparison_closure.md` and
  `reports/tables/phase5b_gru_development_milestone_manifest.json`.

## 2026-09-16 - Freeze the predeclared GRU baseline and fail closed on live GPU headroom

> Historical pre-run decision. Execution later satisfied its gates and the
> 2026-09-17 closure decision now controls current Phase 5B status.

- Decision: Freeze `GRU/gru_01` as the only remaining Phase 5B deep baseline:
  one stateless unidirectional width-64 layer, 168-hour matched sequence, 91
  fits, 2,730 maximum fit-epochs and the preserved 11.399307110549 h runtime
  reservation. Use the hardened shared TCN-era scientific infrastructure
  through a family-specific adapter; do not expand the plan after TCN results.
- Evidence: The amended protocol explicitly defines `gru_01`; the deterministic
  GRU plan is cell-for-cell matched to the certified TCN population. The live
  no-training preflight passed population, information, time-boundary, holdout,
  environment-identity, disk and budget checks with zero fits and no run root.
  Free VRAM was 1,022,012,618 bytes, below the conservative 6 GiB start floor.
- Alternatives rejected: Converting unused TCN allowance into GRU tuning;
  adding configurations, layers, widths, seeds, epochs or model families;
  starting despite inadequate GPU headroom; altering archived TCN artefacts; or
  weakening the population, holdout, ledger, checkpoint or resource guards.
- Reason: This preserves the pre-result scientific comparison while carrying
  forward every resolved TCN operational control. A transient live resource
  shortage is an execution condition, not authority to change the experiment.
- Consequences: Verdict is `PHASE 5B GRU BASELINE CONDITIONALLY READY`.
  Scientific GRU training remains unauthorised and currently unsafe. Close
  GPU-intensive applications and rerun the exact dry-run; launch still requires
  separate explicit authorisation and the exact plan-bound acknowledgement.
- Revisit condition: A fresh dry-run reports every gate safe, including at least
  6 GiB free VRAM, or integrity evidence requires a new fail-closed audit. Do
  not revisit the architecture from accuracy results.
- Evidence: `reports/phase5b_gru_gate_readiness.md` and
  `reports/tables/phase5b_gru_preflight.json`.

## 2026-09-16 - Close TCN development evaluation without post-hoc tuning

- Decision: Declare the frozen TCN development evaluation scientifically
  complete and close it. Authorise no further TCN architecture tuning,
  additional epochs, configurations or seeds after outer evaluation.
- Evidence: All 91 authorised fits are complete; 364 checkpoint files remain
  byte-identical; the repeat maximum difference is 0.0; 54 outer cells, 972
  metric rows and 54 summary rows validate exactly. TCN MAE is
  3.743637/4.344195/4.689419 at 1h/3h/6h versus frozen FG0
  3.502104/3.993549/4.317478. TCN underperforms FG0 at every horizon and records
  0/18 macro fold-seed wins per horizon.
- Alternatives rejected: Increase epochs, widen or deepen TCN, add candidates
  or seeds, select a favourable fold/seed, or relax the predeclared complexity
  threshold to force a neural win. These would be post-hoc responses to outer
  development results and would invalidate the frozen comparison.
- Reason: TCN improves on persistence but fails the predeclared replacement
  threshold for `FG0_PM25`. Integrity and reproducibility are complete; the
  negative predictive result is scientifically informative.
- Consequences: `FG0_PM25` remains the leading PM2.5-only candidate. Continue
  only with the already-predeclared GRU baseline under separate authorisation.
  After GRU, close Phase 5B learned-temporal comparison. No additional deep
  families are planned. This is not final overall model selection.
- Revisit condition: Only a demonstrated integrity error in frozen TCN evidence,
  not model underperformance or a desire for a neural win.
- Evidence: `reports/phase5b_tcn_development_milestone_summary.md` and
  `reports/tables/phase5b_p1_6b5_final_validation.json`.

## 2026-09-16 - P1.6B5 preserve training and recover aggregation only

- Decision: Keep all 91 completed scientific checkpoints and the frozen plan;
  recover publication and aggregation through a separate inference-only entry
  point. Restore the existing frozen deterministic numerical settings before
  checkpoint inference. Preserve the failed default-profile attempt separately.
- Evidence: All 364 checkpoint files are byte-identical; identical primary and
  repeat tensors reproduce saved predictions exactly under frozen settings.
  The repeat difference is zero; 54 outer cells, 972 metric rows and 54 summary
  rows validate exactly. Idempotent recovery reuses all cells without inference.
  All 137 focused and related tests pass, including real Windows sharing denial.
- Alternatives rejected: retraining, relaxing repeat tolerance, changing model
  weights/plan or training-bound source hashes, overwriting conflicting outputs,
  discarding failed evidence, or retuning after seeing development scores.
- Reason: The failures concern directory publication and inference environment,
  not incomplete training. Bounded retries address transient Windows denial;
  numerical setup restores the already-frozen calculation. The original handle
  owner cannot be retrospectively identified and is not asserted.
- Consequences: TCN development aggregation is complete. TCN improves persistence
  but underperforms frozen FG0 at all horizons. Preserve this negative result,
  unchanged 12 GiB/48-hour limits and GRU reservation; no allocation change.
  Final holdout remains sealed for scientific evaluation with a recorded
  byte-level access incident; B5 made no new access.
- Revisit condition: A future explicitly authorised task finds an integrity,
  environment, population or resource-gate failure. Existing different outputs
  must block publication, and no scientific retraining follows automatically.
- Evidence: reports/phase5b_p1_6b5_windows_metrics_publication_recovery.md and
  reports/tables/phase5b_p1_6b5_final_validation.json.

## 2026-09-16 - P1.6B4 monitor-only successor with attested inheritance

- Decision: Retain the 12 GiB RSS ceiling and unchanged scientific 91-fit plan;
  correct Windows monitor type retention and use explicit successor
  `run_ceffc178f5554b5bf5b4` instead of rewriting or resuming the predecessor
  under an incompatible code identity.
- Evidence: 20,000 repeated checks retain no additional types; the actual RSS
  guard rejects a simulated over-ceiling value. All 57 predecessor checkpoints
  pass metadata/checksum/tensor checks; 118 tests and the final no-training
  population/environment/disk/budget/state preflight pass.
- Alternatives: Raise the ceiling, suppress checks, rewrite historical hashes,
  relabel inherited checkpoints as new training, rerun completed fits, or change
  model/data/selection/allocation. Rejected because none addresses provenance
  and the measured monitor leak as narrowly as this compatibility correction.
- Consequences: Preserve predecessor bytes/failure/elapsed history; import 57
  explicit inherited COMPLETE rows atomically in a future successor; retain the
  interrupted attempt's elapsed cost and restart its original fit ID at attempt
  2. Exactly 34 fits remain. Preserve the 11.399307111 h GRU reservation and all
  holdout/outer-score barriers. This readiness decision authorises no training.
- Revisit condition: A future live gate, checkpoint/source integrity check,
  runtime projection or resource guard fails. Do not expand the scientific plan
  or relax its boundaries automatically.

## 2026-09-15 - P1.6B3 recommends fixing monitor retention before raising RSS

- Decision: Classify the resource stop primarily as a genuine memory leak in
  the Windows RSS monitor. Recommend a monitor-only correction retaining the
  12 GiB ceiling; recommendation only, no implementation or resume authorised.
- Evidence: Dynamic ctypes Structure/POINTER cache growth reproduces without
  data/training: 20,000 retained types, 148.855 MiB after GC, zero further
  growth for stable-type control. The run executed 1,364,548 checks; adjacent
  successful/interrupted fits have identical row counts. Exact original RSS
  samples were not persisted, so precise original peaks remain unknown.
- Alternative rejected: enlarge the RSS ceiling to accommodate unbounded
  retention. The original 12 GiB threshold is a conservative P0 stop budget,
  not a measured full-run need; 31.176 GiB usable RAM does not cure a leak.
- Consequence: Preserve all 57 verified completed checkpoints and the 91-fit
  plan. Corrected-code same-run resume needs explicit, versioned compatibility
  evidence because source code is identity-bound. No frozen hash or manifest
  is to be silently rewritten. See the B3 RSS diagnostic report.
- Revisit condition: An authorised monitor-only fix passes retention/identity
  checks; only then consider any measured, stable residual memory requirement
  or separately authorised resume. No scientific choices may change.

## 2026-09-15 - Version the corrected P1.6B2 bounded population contract

- Decision: Apply the separately authorised identity-only correction using
  a new bounded population contract and successor execution config. Keep
  historical whole-period comparison anchors and the failed B0 run unchanged.
- Evidence: Independent preserved P1 snapshot creation and the real current
  bounded dry-run agree on 347,085 rows per horizon, keyed targets and masks,
  54 stage records and all 18 retained FG0 key/target identities. 88 scoped
  tests pass. All 28 historical evidence files retain their original hashes.
- Alternatives rejected: extending the population through December 31,
  replacing frozen whole-period hashes, weakening target identity, retaining
  a metadata-only dry-run, reusing the failed run ID or dropping its elapsed
  cost. None is needed to correct the proven construction defect.
- Reason: The contract must describe the already-authorised 91 fits. One
  measurement path now serves independent contract creation, dry-run and
  executor preparation. New targets always hash four row keys plus value.
- Consequences: CLI now uses `phase5b_p1_6b2_tcn_execution_v2`; successor
  `run_cb3acf5a487bfdb9b829` binds population bytes, executor code and runtime
  in addition to the unchanged plan/protocol/amendment. Old failed run cannot
  be resumed. Its 9.514957899984438 seconds are included once per budget
  projection; reservations and the 48-hour ceiling are unchanged.
- Revisit condition: Changed inputs/code/runtime fail certification and need
  governed review. Contract readiness is not execution authority. A new
  initial scientific launch requires explicit authorisation and fresh gates.
  Evidence: `reports/phase5b_p1_6b2_population_contract_correction.md`.

## 2026-09-15 - Diagnose the P1.6B1 population-contract defect without correction

- Decision: Classify the pre-fit hash failure as
  `BENIGN CONTRACT-CONSTRUCTION BUG` and keep scientific execution blocked.
  Preserve the original whole-period hashes and the zero-fit failed run.
- Evidence: The B0 guard compares 347,085 bounded h1 rows with a 350,615-row
  whole-period anchor and hashes target-only instead of KEYS+target. Exact P1
  bounded CSV/value/mask identity, 54 stage records and 18 outer count/key
  checks pass. The failed ledger has 91 pending fits and zero attempts.
- Alternatives: Change expected hashes to current outputs, extend the loader
  beyond its authorised cutoff, bypass the guard, delete partial state or
  attribute the failure to unproven data drift. These are rejected.
- Reason: Frozen full-period evidence remains valid for its declared scope;
  the later launch check constructs incompatible operands. This is a proved
  integrity defect, not authority to alter the experiment.
- Consequences: Propose a versioned bounded identity contract, matching
  KEYS+target convention, explicit executor/run provenance succession and one
  shared read-only identity gate for dry-run and launch. None is applied here.
  See `reports/phase5b_p1_6b1_population_hash_reconciliation.md`.
- Revisit condition: A separately authorised correction independently validates
  bounded lineage and retained FG0 target identity, preserves failed-run time
  accounting and frozen scientific allocation, and passes real identity
  preflight before any newly authorised launch. Final holdout stays sealed for
  scientific evaluation with its recorded byte-level access incident.

## 2026-09-07 - Accept Phase 5B-P1.6B0 scientific executor integration

- Decision: Accept the dedicated P1.6B TCN `dry-run` / `launch` / `resume`
  boundary as implementation-ready, while keeping scientific execution off by
  default and requiring an exact plan-bound acknowledgement at each launch or
  resume process.
- Evidence: The executor accepts only TCN / `tcn_01`, the byte-anchored amended
  configuration and frozen 91-fit plan ID. It reuses the validated P1 training
  primitive and P1.6A durable runner, validates every interval before data
  loading, installs a bounded-development open-audit guard, and gates outer
  evaluation behind the complete 91-fit family lock. The safe dry-run passed
  environment, disk, budget, run-state and metadata-boundary gates; focused
  holdout-safe tests passed without a scientific fit.
- Alternatives: A manual Python snippet, mutable run directory, timestamp-only
  identity, Boolean-only enable switch, unguarded source-container access,
  outer-score-driven stopping or a second training implementation. These were
  rejected because they weaken reproducibility, authorisation or leakage
  control.
- Reason: P1.6A deliberately had no scientific executor. The new adapter makes
  the authorised plan runnable only through one auditable fail-closed path and
  preserves the prior resume/resource contract.
- Consequences: Initial launch requires the deterministic root to be absent;
  resume requires that exact root and matching manifest/ledger/runtime. Outer
  scores cannot change the plan or GRU reservation. Another fresh live dry-run
  remains mandatory immediately before manual launch. P1.6B0 did not train.
- Revisit condition: Any plan/config/runtime mismatch, holdout-guard defect,
  corrupted state, insufficient 10 GiB starting headroom, projected budget
  overrun, or material test failure blocks launch rather than changing the
  scientific allocation.

## 2026-09-07 - Accept Phase 5B-P1.6A long-runner preflight

- Decision: Accept the amended TCN orchestration boundary with verdict
  `PHASE 5B-P1.6A LONG-RUNNER READY`. Freeze the deterministic 91-fit plan ID
  `7ce43090c956332242e87503c1325cd75cb221f0155c8b5d15a294409686cbe0`
  for TCN / `tcn_01`: 18 epoch-selection, 18 full-inner-refit, 54
  outer-refit and one fixed-repeat fit, at most 30 epochs each.
- Evidence: A three-process development-only proof completed one fixture,
  restarted and skipped it while completing two, then skipped all three.
  Atomic bundle checksums, transactional completion, partial quarantine,
  crash-window recovery, config/runtime/plan binding and failure/resource
  guards passed. Sixty-five focused Phase 5B tests passed under the opt-in
  final-holdout open-audit guard; scoped lint, format and compile checks passed.
- Alternatives: Use checkpoint filenames as completion state; overwrite
  partial fits; retry failures automatically; permit environment drift; allow
  outer results to alter the schedule; or start scientific fitting during the
  preflight. These alternatives weaken provenance, resource control or the
  evaluation-only outer boundary.
- Reason: The projected 28.842224h TCN stage needs deterministic fit identity,
  persisted accounting and restart-safe checkpoint publication before a long
  execution can be authorised. The live preflight projects 40.241531h for the
  total reserved Phase 5B programme, leaving 7.758469h under the 48h ceiling.
- Consequences: Completed fits validate and skip; interrupted partial fits are
  quarantined and restart fresh under the same ID with prior time charged;
  terminal failures block dependent work. Outer scores remain sealed until all
  91 fit checkpoints are locked. The P1.6A CLI cannot start scientific work,
  and the orchestrator refuses the scientific plan unless a separately
  authorised P1.6B task explicitly enables execution. A fresh 10 GiB disk
  headroom and budget check is required immediately before that later start.
- Revisit condition: Reopen only for an integrity defect, runtime/package
  mismatch, unsafe live disk headroom, or a measured runtime projection that
  materially exceeds the frozen 48h ceiling including the GRU reservation.
  Do not adjust scientific allocation automatically. No scientific fit,
  outer-validation evaluation or final-holdout access occurred in P1.6A.

## 2026-09-06 - Freeze Phase 5B-P1.5 compute-budget amendment

- Decision: Adopt `phase5b_deep_temporal_v1_1_compute_amendment` in
  `reports/phase5b_p1_5_compute_budget_adjudication.md` and
  `configs/phase5b_deep_temporal_amended.json`. Retain only the unchanged
  measured `tcn_01` / `gru_01` configurations, cap epochs at 30, preserve
  both inner stages and all six folds, three horizons and three outer seeds.
  Each family has 91 fits including its fixed reproducibility repeat.
- Evidence: P1 smallest-config original proxies total 109.597706 training
  hours (TCN 78.361010; GRU 31.236696). The amended largest-fold projection is
  30.593225 training hours plus 25% and 2h overhead allowances = 40.241531h,
  leaving 7.758469h below 48h. No outer performance or smoke loss was used.
- Alternatives: Retain unmeasured wider searches; use one search seed as if
  P0 did not already do so; keep 40/60 epochs; remove folds, horizons or seeds;
  or silently overwrite the original protocol. These fail resource feasibility
  or weaken the retained comparison/stability contract.
- Reason: Preserve nested chronology and evaluation coverage while narrowing
  capacity and optimisation effort. TCN receives 28.842224h and runs first;
  GRU retains a meaningful 11.399307h programme without an architecture sweep.
- Consequences: Original P0/P1 artefacts remain unchanged. Singleton inner
  scores cannot change configs/epochs/seeds/continuation; lock the entire
  family before outer scores. Promotion criteria remain exactly unchanged.
  Verdict: `PHASE 5B TRAINING BUDGET CONDITIONALLY READY`. Scientific-runner
  integration, amended limit enforcement and sustained resource accounting
  must pass in a separately authorised P1.6 TCN-only task before execution.
- Revisit condition: An integrity or runtime-only resource failure requires a
  recorded gate and explicit successor before dependent work. Outer scores and
  unused time cannot justify extra configurations, epochs or seed selection.
  No training or final-holdout access occurred in P1.5.

## 2026-09-06 - Validate Phase 5B-P1 implementation conditionally

- Decision: Accept the frozen sequence, TCN, GRU, training and checkpoint
  implementation as functionally validated, with verdict
  `PHASE 5B-P1 IMPLEMENTATION CONDITIONALLY READY`. Do not begin the full TCN
  or GRU programme from this validation.
- Evidence: All 18 FG0 fold/horizon identity checks, all 54 nested-stage
  chronology checks and 35 focused tests passed. One two-epoch CUDA smoke fit
  per smallest family configuration completed with finite loss/gradients,
  exact repeated inference, exact checkpoint reload predictions, CPU fallback
  and recorded latency/RSS/VRAM. The only real-data preflight mismatch was
  timezone dtype; instants and targets were equal before normalisation.
- Alternatives: Declare unconditional readiness from two small smoke fits;
  silently reduce the frozen search; use smoke loss for architecture choice;
  or run the full experiment without resolving the resource ceiling.
- Reason: The implementation safety gates passed, but a linear largest-fold,
  60-epoch projection for 163 `tcn_01` fits is 78.36 hours, above the frozen
  48-hour total ceiling. Wider TCN configurations remain unmeasured, and the
  estimate is not a measured upper bound.
- Consequences: Preserve the frozen protocol and scientific boundaries. The
  smoke diagnostics are engineering evidence only. A separately scoped
  resource gate must resolve TCN feasibility before full execution; no final
  holdout, Vision or deployment work is authorised.
- Revisit condition: Revisit after an authorised, protocol-preserving resource
  measurement establishes whether the complete frozen TCN programme can meet
  the existing ceiling, or after an explicitly authorised versioned amendment.

## 2026-09-05 - Freeze Phase 5B-P0 deep temporal experimental protocol

- Decision: Freeze `phase5b_deep_temporal_v1` in
  `reports/phase5b_deep_temporal_protocol.md` and the accompanying declarative
  JSON and comparison/budget CSVs. Use joint five-region 168-hour PM2.5
  sequences ending at `t-1`, observed masks, fixed region identity and the seven
  FG0 calendar fields. Prioritise TCN, then GRU, with three pooled direct models
  per family and the existing six-fold nested Phase 3.3B-2 FG0 population.
- Evidence: Corrected Phase 2 certification, Scenario B fairness audit, frozen
  FG0 feature/split/row lineage and six-fold metrics, current D3A report,
  primary literature/official documentation and a bounded first-inner-training
  input-correlation diagnostic. The 168h correlation is approximately
  0.24-0.30 across regions; this is not proof of optimal lookback or seasonality.
- Alternatives: Mix eight-fold and six-fold evidence; use outer validation for
  early stopping; rebuild 96 engineered predictors in a network; use a larger
  input envelope; or add Transformer/GNN, weather or Vision experiments.
- Reason: This isolates a finite, issue-time-matched sequence-pipeline comparison
  while preserving the frozen classical reference. Dense sequences retain
  details that engineered FG0 omits, so any gain concerns representation plus
  model, not neural architecture alone.
- Consequences: Fit-only scaling, a 30-day epoch-selection tail inside inner
  training, complete-inner refits before 90-day inner selection, complete-outer
  refits and three fixed outer seeds are required. Budget is 163 fits per
  family, 326 total including two fixed repeats, with no automatic XGBoost
  refit. Promotion requires at least 1% MAE gain at each horizon plus the frozen
  fold/seed/regional/RMSE checks; deep learning need not win. Record host size,
  latency, RAM and startup separately from accuracy. Verdict is
  `PHASE 5B PROTOCOL CONDITIONALLY READY`: PyTorch is absent and implementation,
  resource, leakage and exact paired-row/prediction gates remain prerequisites.
- Revisit condition: A pre-training implementation defect, unavailable retained
  reference or resource failure requires a versioned amendment before further
  scoring. Outer scores cannot trigger additional architecture sweeps. The
  proposed next task is separately authorised Phase 5B-P1 implementation and
  bounded TCN execution; P0 grants no training, holdout or deployment authority.
  Preserve the recorded holdout-access incident and scientific-blindness status.

## 2026-09-05 - Freeze D1 ForecastResult-to-MQTT v0 transport

- Decision: Implement D1 as a transport-only projection from the canonical
  `ForecastResult` to five deterministic regional MQTT 3.1.1 topics using
  Eclipse Paho 2.1.0, QoS 1, and `retain=false`. Preserve the D0 dedupe identity
  `region + issue_time + model_version` and expose its SHA-256 digest as the
  message ID. Keep `published_at` separate from scientific `issue_time`.
- Evidence: D0 already freezes five virtual regional nodes, QoS 1, regional
  topics, and the dedupe tuple. The existing strict replay runtime and
  `forecast_result_v1` provide one validated forecast boundary shared by the
  CLI, Streamlit, and D1. Focused D1 tests verify five-region/three-horizon
  projection, provenance, time alignment, deterministic identity, publish
  acknowledgement, subscriber validation, malformed-message rejection, and
  unavailable-broker behavior.
- Alternatives: Rebuild features or run model inference inside MQTT; publish
  one aggregate topic; use retained messages; use QoS 0; generate random IDs;
  treat publish time as issue time; install or manage a broker in the project;
  or add ThingsBoard/edge behavior during D1.
- Reason: A thin, deterministic transport preserves one scientific forecast
  source of truth and gives later consumers an auditable idempotency boundary.
  QoS 1 matches D0 delivery intent, while `retain=false` prevents an old replay
  message from appearing as an automatically retained current forecast.
- Consequences: Publisher success requires five broker acknowledgements. An
  external user-managed broker is required for a real round trip. Durable
  dedupe state, conflict/out-of-order policy, reconnection evaluation,
  ThingsBoard mapping, and edge deployment remain later separately authorised
  work. D1 is conditionally complete on this host because no local broker was
  available for the final round-trip smoke test.
- Revisit condition: A broker interoperability defect, schema incompatibility,
  or later D4 evidence requires a versioned transport/schema successor. Do not
  change the existing v0 identity or semantics silently.

## 2026-09-05 - Adjudicate final-holdout byte-level access separately from scientific blindness

- Decision: Record the whole-file checksum as a procedural byte-level access
  incident. Retire every future absolute claim that the final holdout has had
  zero byte access. On the established evidence, retain the narrower scientific
  conclusion `SCIENTIFIC FINAL-HOLDOUT BLINDNESS PRESERVED`: no final-holdout
  value was parsed or displayed, no prediction or metric was produced, and no
  model was selected, no hyperparameter was tuned, and no scientific
  conclusion was changed using holdout evidence.
- Evidence: During the Runnable Forecast Vertical Slice provenance audit,
  `Get-FileHash` read the complete processed wide container bytewise even though
  that container includes the final-holdout suffix. The checksum operation did
  not parse or display PM2.5 records. Strict replay used only
  `validation_fold_06` in 2024, and the established incident record reports no
  holdout prediction, score, selection, tuning, or scientific evaluation.
- Alternatives: Continue to claim an untouched or zero-byte-access holdout;
  classify a content-agnostic checksum as semantic/scientific evaluation; or
  create and inspect a replacement holdout.
- Reason: The first alternative would be factually false, while the second
  would collapse materially different access levels and overstate the evidence.
  Replacing the holdout would add an unauthorised data intervention without
  repairing the historical record.
- Consequences: The procedural seal is recorded as compromised, while
  scientific blindness is preserved. Phase 6 remains `NOT STARTED / NOT
  AUTHORISED`; before any future Phase 6 execution, the strategy-freeze record
  must acknowledge this incident and use the qualified status `sealed for
  scientific evaluation with a recorded byte-level access incident`. Future
  audit or checksum commands may operate only on development-only files or
  bounded development-only ranges that physically exclude the holdout. They
  must never hash a container file that includes the sealed holdout suffix.
- Revisit condition: Change the scientific-blindness verdict to compromised if
  evidence later shows that any holdout value was semantically inspected,
  predicted, scored, used for model selection or hyperparameter tuning, or
  allowed to change a scientific conclusion.

## 2026-09-04 - Keep Phase 5A update provenance unresolved

- Decision: Assign Phase 5A-P0.1 verdict `PHASE 5A UPDATE PROVENANCE
  UNRESOLVED`. Route A is `NOT CURRENTLY AVAILABLE`; Route B is `NOT
  AVAILABLE`; Route C is a development-only bridge proposal requiring separate
  authorisation. Do not acquire 2025-2026 weather or make weather-enhanced final
  evaluation eligible.
- Evidence: All five official historical collections still have nine annual
  children ending in 2024. The documented and live schemas for all five
  real-time weather APIs expose observation timestamps but no per-record
  update/publication/revision timestamp. Current supported dataset APIs and the
  Dataset History interface expose current data/current metadata or update
  dates, but no old-version or historical-as-of content retrieval.
- Alternatives: Treat observation time, HTTP retrieval time, dataset-level
  `lastUpdatedAt`, or a Dataset History ingestion date as record-level
  availability; or run the development bridge without separate approval.
- Reason: None of those alternatives proves which reading value was available
  at a historical forecast issue time under frozen `LATENCY_T_MINUS_2`.
- Consequences: Weather-enhanced final evaluation remains blocked. Send the
  saved official enquiry only with explicit approval. If A and B remain
  unavailable, preregister Route C separately on the 2017-2024 development
  archive; do not assume it will pass or that it can recreate 2025-2026
  provenance. The final holdout remains sealed.
- Revisit condition: A 2025/2026 official archive with equivalent per-reading
  update provenance appears, data.gov.sg/NEA documents a reproducible historical
  as-of route, or a written official response supplies an auditable equivalent.

## 2026-09-04 - Establish the Project Master Consolidation v1.0 authority hierarchy

- Decision: Project Master Consolidation v1.0 establishes that current
  governance controls current scope and status, frozen phase evidence controls
  scientific facts and numbers, and historical Word/PPT/report drafts preserve
  provenance without overriding current governance or corrected evidence.
- Reason: The repository contains valid artefacts from different project stages;
  an explicit hierarchy resolves status and supersession conflicts without
  rewriting history.
- Consequences: Historical artefacts must not be edited merely to make their old
  status appear current. New human-facing Proposal, Report and PPT outputs must
  be created as versioned successors against the current governance and frozen
  evidence chain.
- Revisit condition: Only a later explicit governance decision or corrected
  frozen-evidence verdict supersedes this hierarchy.

## 2026-09-04 - Adopt Research Architecture v2.1 without reopening frozen evidence

- Decision: Adopt **Research Architecture v2.1 — Advanced AI, Vision, Deep Learning and Edge-AI Integration** as a planning-only extension. Recast the matched persistence, XGBoost `FG0_PM25` and XGBoost `FG_WIND` evidence as **Model A — Classical Leakage-Safe Reference**; plan Phase V0, TCN/GRU Phase 5B, conditional visual Phase 5C, deterministic availability-aware Phase 5D, optional graph Phase 5E and an edge-deployment feasibility sequence. Keep Phase 6 sealed until the complete strategy is frozen.
- Evidence: The completed leakage-safe development programme provides a reproducible classical reference and identifies rapid-rise, elevated-PM2.5, regional/mapping and missing-modality failure conditions. Supervisor feedback suggests investigating on-device inference because candidate models may be compact. No current evidence verifies issue-time-valid visual archives or demonstrates that a deep or edge model is superior.
- Alternatives: Rename the project around deep learning/vision/IoT; treat XGBoost as obsolete; require Transformer, GNN, reinforcement learning or vision; train before a visual-data gate; commit to ESP32-only inference; or evaluate individual candidates incrementally on the final holdout.
- Reason: The gated architecture tests advanced methods against the existing reference without sacrificing target continuity, leakage controls, reproducibility, scope discipline or final-holdout integrity.
- Consequences: V0 must return `V0 PASS` or `V0 FAIL` before any vision training. TCN and GRU use matched information and need not win. Phase 5D begins with frozen deterministic rules. D3A precedes hardware/model commitment, and host/edge deployment evidence stays separate from forecast accuracy. Under pressure, cut optional GNN, then vision, then optional IoT/hardware extras; never cut scientific validation.
- Revisit condition: A separately authorised feasibility/development phase supplies evidence that changes a gate or candidate status without using final-holdout results, or formal supervisor/module requirements change scope.

## 2026-08-13 - Freeze a separate forecast-delivery IoT deployment track

- Decision: Freeze Deployment Track D0 as a documentation-only engineering proof-of-concept. The required deployment MVP is five logical virtual regional nodes, QoS 1 MQTT transport, issue-time-safe development-period historical replay, Streamlit integration and one physical **PM2.5 Forecast IoT Terminal**. Environmental observations remain official and are not simulated; only communication, deployment endpoints and message transport are simulated. The nodes are not sensors or monitoring stations.
- Evidence: The authorised D0 brief requires a demonstrable path from frozen 1h/3h/6h regional forecasts to virtual endpoints and a single ESP32 display while explicitly preserving the continuous-regression research identity, frozen `FG0_PM25`/`FG_WIND`, Scenario B, `LATENCY_T_MINUS_2`, Phase 3/4 evidence and sealed-holdout boundary.
- Alternatives: Reframe the project as IoT or embedded systems; build five physical monitoring stations; add local sensors/actuators; treat replay as live sensing; implement MQTT/ESP32 during D0; or combine delivery metrics with forecast-accuracy evidence.
- Reason: A narrow, versioned transport contract demonstrates deployability without contaminating scientific provenance or displacing the final evaluation and dissertation priorities.
- Consequences: Follow D0-D4 as a deployment sequence separate from scientific phases. Deduplicate messages by `region + issue_time + model_version`; show provenance, mode, issue/target times and uncertainty status; exclude the sealed holdout from replay; and evaluate delivery/display integrity independently of ML accuracy. ThingsBoard, buzzer, enclosure and any locally sensed PM are optional and cut first if the scientific timeline is threatened.
- Revisit condition: Revisit only under explicit authorisation for D1 or a scope change. Sensing, actuation, production ingestion, retraining, new scientific evaluation or holdout access requires separate approval. The next scientific phase remains **Phase 5A — 2025–2026 Weather Acquisition and QC Gate**.

## 2026-08-12 - Freeze the canonical project identity and preserve scientific provenance

- Decision: Make `PROJECT_IDENTITY.md` authoritative for all new human-facing outputs. Use **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore** with the subtitle **Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**. Describe the primary task as time-series regression of future regional PM2.5 concentration; treat trend labels and high-PM2.5 event metrics as derived or secondary evaluations of continuous forecasts.
- Evidence: The user-authorised terminology migration and the existing frozen pipeline both define continuous regional PM2.5 concentration as the prediction target, pooled direct XGBoost regression as the primary model, and 1h/3h/6h as the horizons.
- Alternatives: Retain a broad air-quality title; present factor interpretation as source identification; describe event metrics as a primary classifier; or rename frozen experiment artefacts for presentation consistency.
- Reason: The canonical wording precisely matches the implemented regression task and reduces risks of implying PSI/AQI forecasting, causal source attribution, or an official warning function.
- Consequences: New reports, proposals, documentation, repository descriptions and future UI text must follow `PROJECT_IDENTITY.md` and `docs/TERMINOLOGY.md`. Historical documents and frozen identifiers remain unchanged; a current document needing new wording must be copied to a new version.
- Revisit condition: An authorised supervisor or assessment requirement changes the registered title or the implemented primary target/model task.

## 2026-07-29 - Correct the Phase 4B bootstrap without reopening the frozen model decision

- Decision: Assign Phase 4B-C verdict `PHASE 4B BOOTSTRAP CORRECTION REQUIRED AND COMPLETED`. Preserve all original Phase 4B evidence for provenance, make the separate Phase 4B-C interpretation layer authoritative, and retain the frozen scientific verdict `RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT` and frozen FG_WIND selection.
- Evidence: All frozen invariants and 41 ignored-artifact hashes passed. Phase 4B built candidate blocks strictly inside folds but pooled them before global sampling, so individual blocks did not cross folds while replicate fold counts were not preserved. The corrected fixed-seed 1,000-repetition implementation samples each fold independently and passes boundary, contiguity, regional-jointness, row-pairing and deterministic reproduction tests. Corrected 24h/168h intervals remain below zero for every horizon. Fixed-55 support is only 90/64,800 rows per horizon; FG_WIND recall is 0.30/0.2222/0.0 at 1h/3h/6h. Fold 02 materially under-covers while Fold 03 over-covers under descriptively different target/event/ramp/quantile conditions.
- Alternatives: Leave the pooled-fold bootstrap uncorrected; overwrite the original Phase 4B tables; rerun models/calibration/SHAP; tune a classification threshold on outer validation; omit the proposal fixed threshold; or alter the frozen scientific conclusion for cleaner presentation.
- Reason: Correct fold-aware dependence resampling is necessary for credible uncertainty around the paired MAE delta, while all prediction/model/calibration inputs remain valid and must stay frozen. Separate correction outputs preserve provenance and prevent an analytical patch from becoming unregistered model selection.
- Consequences: Cite only the Phase 4B-C corrected bootstrap for fold-bounded resampling. Use fixed `>55 µg/m³` event results beside the distinct training-relative P90/P95 diagnostics. Treat the FG_WIND-conditioned top-5% tail as post-hoc worst-case description only. Describe the bands as transfer-calibrated empirical residual bands, not guaranteed prediction intervals. Preserve North missing-path and Central mapping limitations. Do not begin the 2025-2026 acquisition phase automatically.
- Revisit condition: Reopen only if a frozen invariant/hash fails, a Phase 4B-C calculation/test is shown incorrect, or a separately authorised next-phase protocol supplies new preregistered inputs. Do not revisit FG_WIND selection from these diagnostic results.

## 2026-07-29 - Retain FG_WIND and qualify empirical uncertainty as region/event dependent

- Decision: Assign Phase 4B verdict `RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT`. Retain frozen FG_WIND without reopening model selection. Permit the primary horizon-specific symmetric empirical residual bands only as development-stage error communication with explicit conditional-failure and serial-dependence qualifications.
- Evidence: Exact 194,400-row frozen predictions reproduce. FG_WIND improves paired MAE over FG0 at all horizons, and both 24h/168h moving-block bootstrap intervals remain below zero. Aggregate 90% empirical coverage is 88.86%, 88.13% and 87.68%, but supported region/target/ramp cells materially under-cover; extreme-event recall is low; residual dependence is substantial; two calibration repetitions and a complete checkpoint-resume run reproduce.
- Alternatives: Declare one general-purpose interval usable without qualification; classify all bands as globally miscalibrated; choose a secondary region-conditioned or asymmetric method using outer-validation coverage; retune FG_WIND; or reopen candidate selection.
- Reason: Aggregate calibration alone would conceal scientifically important regional and event-condition failures. The predeclared verdict explicitly preserves those failures without using outer validation to select a preferred interval method or model.
- Consequences: Report primary un-clipped horizon/fold bands, display clipping separately, retain secondary interval diagnostics only as diagnostics, report support for every cell, state that serial dependence weakens exchangeability, preserve North missing-path and Central mapping limitations, and make no formal coverage, significance, alert-system or causal claim. The final holdout remains sealed.
- Revisit condition: A defect is found in frozen prediction alignment, training-only thresholds, calibration chronology, quantile formulas, checkpoint reproduction or interval evaluation; or a later separately authorised final-evaluation protocol becomes eligible after a checksummed 2025-2026 weather QC gate.

This log records material project choices. Dates use local Singapore time.

## 2026-07-10 - Treat root AGENTS.md as authoritative

- Decision: Use root `AGENTS.md` as the active specification over older supplied project materials.
- Evidence: User instruction and root AGENTS.md; latest proposal also matches the narrowed PM2.5/XGBoost/Streamlit scope.
- Alternatives: Follow the older presentation/plan with FastAPI, React, PostgreSQL, traffic and LSTM as core.
- Reason: Older materials contain scope drift and stronger claims than the final audited specification.
- Consequences: Phase 0/1 only for this session; no dashboard, connectors, deep learning or traffic core work.
- Revisit condition: Official supervisor/module document explicitly overrides the scope.

## 2026-07-10 - Freeze historical five-region 1-hour PM2.5 as primary target source

- Decision: Use official historical 1-hour PM2.5 observations as the primary modelling target.
- Evidence: data.gov.sg `Historical 1-hr PM2.5` dataset covers Apr 2014-May 2026 and contains North/South/East/West/Central values.
- Alternatives: Use current PM2.5 API as the prediction, or mix PM2.5 and PSI targets.
- Reason: Historical data supports reproducible model development; current APIs are for optional demo context only.
- Consequences: Future modelling table must include issue time, target time, region, horizon and target PM2.5.
- Revisit condition: Historical dataset becomes unavailable or official schema changes materially.

## 2026-07-10 - Exclude traffic and neural models from core MVP

- Decision: Keep LTA traffic, LSTM/Transformer/stacking and cloud/backend/frontend stacks out of the core plan.
- Evidence: LTA Traffic Speed Bands is a current-speed API with AccountKey and no verified long historical archive; AGENTS.md prohibits scope creep before core pipeline passes.
- Alternatives: Start with a broad multi-source deep learning system.
- Reason: Data-source alignment and leakage-safe validation are higher priority than model breadth.
- Consequences: Core implementation starts with PM2.5-only baselines and XGBoost, then weather ablation.
- Revisit condition: Complete core pipeline works and a legally usable aligned traffic archive is verified.

## 2026-07-13 - Reuse the immutable official PM2.5 snapshot after metadata re-verification

- Decision: Preserve and reuse the 2026-07-10 raw snapshot instead of downloading a duplicate snapshot.
- Evidence: The official data.gov.sg page was rechecked on 2026-07-13 and still reported the same dataset id, agency, CSV name/size, row estimate, coverage, update date, five fields, unit and licence. The local raw CSV checksum remained `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.
- Alternatives: Download a second identical raw copy or replace the existing snapshot.
- Reason: The source metadata had not changed, the existing snapshot was complete, and raw-source immutability must be preserved.
- Consequences: Phase 2 reproduction uses `--raw-csv` with the timestamped snapshot; current metadata verification is recorded separately under `reports/`.
- Revisit condition: The official metadata, schema, coverage, file checksum or revision history changes.

## 2026-07-13 - Keep the final holdout sealed during baseline development

- Decision: Report the eight rolling validation folds only; retain the final 365-day holdout without evaluation.
- Evidence: The gate prohibits final forecasting-performance claims, and `AGENTS.md` requires an untouched final held-out period.
- Alternatives: Evaluate and publish holdout baseline results before XGBoost development.
- Reason: Keeping the period untouched prevents model/feature choices from adapting to final-test performance.
- Consequences: Current baseline metrics are validation evidence, not final performance claims. The holdout runs from 2025-05-31 19:00 SGT to 2026-05-31 18:00 SGT.
- Revisit condition: Models, preprocessing, feature groups and tuning protocol are frozen for final evaluation.

## 2026-07-13 - Make invalid values and future timestamps fail closed

- Decision: Preserve `fail` status when negative and missing values coexist, and reject any feature timestamp later than its issue time.
- Evidence: Audit found that the earlier validation code could downgrade a negative-value failure to a warning, and the earlier no-future test did not deliberately inject an invalid future timestamp.
- Alternatives: Rely only on generated boolean flags and the current clean source values.
- Reason: Data-quality and leakage controls must remain correct under deliberately invalid inputs, not only the current dataset.
- Consequences: Invalid-value and future-timestamp regression tests were added; the final suite passes eight tests including the derived-output regeneration check.
- Revisit condition: Feature provenance becomes per-feature rather than using a maximum source timestamp.

## 2026-07-13 - Supersede Phase 2 v1 with a horizon-purged v2 split

- Decision: Invalidate the original leakage-safe/holdout-isolation claims and replace `phase2_chronological_v1` with `phase2_chronological_v2_horizon_purged`.
- Evidence: In all eight v1 folds, h=3 and h=6 training targets extended beyond the first validation issue time. Fifty validation prediction rows also used targets at or after the declared holdout start, and those targets entered metric tables and the persistence plot.
- Alternatives: Retain issue-time-only boundaries, redefine the holdout after observing the breach, or leave the original metrics unchanged.
- Reason: Target availability, not only issue-time chronology, must govern split boundaries. Redefining the sealed period after inspection would be methodologically indefensible.
- Consequences: V2 uses the strict rule `max(training target_time) < min(validation issue_time)` and a six-hour embargo before both validation and holdout. All baseline artifacts were recomputed from the immutable raw snapshot; at this pre-certification stage Phase 3 remained blocked under the adversarial verdict `REQUIRES RE-EVALUATION`.
- Revisit condition: Never weaken the purge. A future horizon-specific manifest may retain more shorter-horizon training data only if it preserves the same strict target-time rule.

## 2026-07-13 - Treat 106,656 as the reconciled official row count

- Decision: Record 106,656 as the exact count for the 2026-07-10 snapshot and current 2026-07-13 official payload; treat 94,272 as unreproduced.
- Evidence: The 22 saved `datastore_search` pages contain `21 x 5,000 + 1,656` rows; current `datastore_search` reports 106,656; the current v1 generated CSV also contains 106,656 data rows; the official page rounds this to 106.7K.
- Alternatives: Prefer an unexplained 94,272 figure or the rounded page count without reconciliation.
- Reason: All current relevant official payloads that expose a total agree, and no repository/current endpoint evidence supports 94,272.
- Consequences: The official page/v2 metadata define dataset identity and coverage; the v1 complete download is the canonical current payload; the preserved matching datastore snapshot remains the immutable experiment input.
- Revisit condition: An official revision history or endpoint later provides a documented alternate count/version.

## 2026-07-13 - Certify corrected Phase 2 v2 and approve the Phase 3 gate

- Decision: Accept `phase2_chronological_v2_horizon_purged` with verdict `PASS WITH MINOR CORRECTIONS` and allow Phase 3 to begin without opening the final holdout.
- Evidence: All 24 fold/horizon target-time inequalities passed; validation issue, validation target and training target holdout-entry counts were zero; independent metric recomputation matched; 12 tests and compilation passed; two final pipeline runs produced identical checksums for 12 outputs.
- Alternatives: Keep Phase 3 blocked despite successful re-evaluation, or accept v2 without making artifact version labels explicit.
- Reason: The corrected scientific controls pass, while the only certification corrections were non-scientific traceability labels that prevent v1 artifacts and claims from being mistaken for current results.
- Consequences: Phase 3 may use only v2 splits/results. V1 remains preserved historical evidence and must not be cited as current. The final holdout remains sealed.
- Revisit condition: Any later change to split logic, target alignment, horizons, preprocessing, feature availability or holdout boundaries requires a new leakage review.

## 2026-07-13 - Use one pooled regional XGBoost model per direct horizon

- Decision: Use Option B: one pooled model for each of 1h, 3h and 6h, with five fixed one-hot region columns and region-level evaluation.
- Evidence: Root `AGENTS.md` defines pooled regional modelling as the default. Pooling retains substantially more training rows per fit, limits the primary architecture to three models, supports cross-region predictors, and keeps one auditable feature/target path across regions.
- Alternatives: Fifteen independent region/horizon models, or testing both architectures to choose a favourable result.
- Reason: Pooling is more sample-efficient and computationally maintainable while explicit region identity and per-region metrics retain visibility of regional heterogeneity. The choice was frozen before any Phase 3 model result and was not based on the final holdout.
- Consequences: Regional failure is visible in metrics but does not create a separate model-selection path. A per-region fallback remains a later, pre-registered comparison only if pooled modelling is demonstrably unsuitable.
- Revisit condition: A later validation-only, pre-specified regional fallback study demonstrates material and consistent regional benefit without using the sealed final holdout.

## 2026-07-13 - Preserve feature NaNs and require complete shifted rolling windows

- Decision: Exclude missing targets, never zero-fill PM2.5, retain feature NaNs for XGBoost native missing-value routing, and calculate every rolling statistic as `shift(1).rolling(window, min_periods=window)`.
- Evidence: The immutable source audit contains six missing regional-hour values per region. Complete-window rolling prevents a gap from being silently bridged, while XGBoost supports a learned missing branch without fitting a separate imputer outside each fold.
- Alternatives: Zero fill, interpolation, full-data imputation, partial rolling windows or dropping every row containing any feature NaN.
- Reason: The selected rule preserves anomaly provenance, avoids invented pollution values and requires no fitted preprocessing that could leak across folds.
- Consequences: Depending on horizon, 7, 9 or 12 target rows per region are excluded from the full pre-holdout development range; 707 eligible rows per region have at least one incomplete active group-D feature. No validation-fold target or active feature is missing.
- Revisit condition: Any later imputation experiment must fit exclusively within each training window and be evaluated as a separate ablation.

## 2026-07-13 - Select cyclical calendar encoding and the prespecified deeper regularized XGBoost configuration

- Decision: Use cyclical calendar encoding and `xgb_p03_deeper_regularized` for groups C/D and the validation-selected model at all three horizons.
- Evidence: On all eight corrected v2 folds, cyclical group-C encoding had lower mean macro MAE than raw encoding at 1h, 3h and 6h. Of the three frozen group-D configurations, p03 had the lowest mean macro validation MAE at every horizon.
- Alternatives: Raw calendar values, p01 balanced, p02 shallow regularized, or expanding the search after seeing results.
- Reason: This follows the predeclared lowest mean macro validation MAE rule; RMSE and fold variability were retained as secondary evidence. Search scope was not expanded.
- Consequences: Saved artifacts are validation-selected, not production models. Selection on the same rolling folds can make validation estimates optimistic, so no final performance claim is made before the sealed holdout is evaluated under a later frozen protocol.
- Revisit condition: Do not retune from final-holdout results. Revisit only through a new pre-registered development experiment or after the final evaluation is formally complete.

## 2026-07-13 - Pass Phase 3 while retaining persistence as the preferred 1h method

- Decision: Assign Phase 3 verdict `PASS`; approve Phase 4 SHAP work without starting it, while treating the 1h XGBoost model as a failure-analysis model rather than a superior forecaster.
- Evidence: Feature hashes were identical across two generations; repeated actual selected-model fits had zero prediction difference; 22 tests, Ruff, compilation and dependency checks passed; all holdout isolation checks passed. Selected group D improved over persistence for all five regions and all eight macro folds at 3h and 6h, but was worse for all five regions and every macro fold at 1h.
- Alternatives: Fail the gate because 1h did not beat persistence, claim universal XGBoost superiority, or open the holdout to choose a more favourable model.
- Reason: The gate requires honest, reproducible leakage-safe evaluation, not universal baseline dominance. The 3h/6h evidence is scientifically meaningful; the consistent 1h negative result is itself a robust finding.
- Consequences: Phase 4 may interpret the validation-selected 3h/6h models. Any 1h SHAP output must be labelled as diagnostic explanation of a model that underperforms persistence. The final holdout remains sealed.
- Revisit condition: Any feature, parameter, split, seed, target or holdout-boundary change requires a new Phase 3 leakage/reproducibility gate.

## 2026-07-15 - Use a one-hour observation cutoff as the primary forecast-origin assumption

- Decision: Assign the Phase 3.1 verdict `PASS WITH OPERATIONAL ASSUMPTION`. Define the primary operational origin as an exact hourly SGT boundary `t` with observation-backed information available only through `t-1`; retain the `y(t)`-available case as a secondary sensitivity scenario. Approve validation-only Phase 4 SHAP under the primary Scenario B assumption, but do not start it in this task.
- Evidence: NEA documents one-hour averages and hourly publication across five regions; data.gov.sg documents an hourly API feed and exposes separate `timestamp` and `updatedTimestamp` fields. None of the official sources reviewed defines a guaranteed publication delay or formally establishes public-availability time, so `PUBLICATION LATENCY NOT DOCUMENTED`. Both fair scenarios used all eight corrected v2 folds and the same three frozen XGBoost configurations. Scenario A added only `own_pm25_current`; Scenario B reused the original XGBoost results after its feature hash exactly matched original Phase 3. All 24 embargo checks passed, every holdout-entry count was zero, and two complete runs produced byte-identical hashes for all eight Phase 3.1 outputs.
- Alternatives: Keep the asymmetric original comparison as controlling evidence; make Scenario A primary without verified boundary-time availability; choose the primary scenario from metric performance; or block all later interpretation despite a reproducible conservative cutoff.
- Reason: At an exact boundary, a `t-1` cutoff is the conservative definition that remains reproducible without undocumented latency assumptions. Scenario A remains scientifically useful when a future operational implementation verifies that `y(t)` has arrived. The selection is based on information availability, not better metrics.
- Consequences: Original Phase 3 is preserved as asymmetric historical evidence. Under both fair scenarios, XGBoost has positive mean macro persistence-relative MAE skill at 1h, 3h and 6h; only the 1h conclusion changes from the original comparison. Scenario B is the controlling definition for Phase 4 unless official or measured operational evidence justifies a new pre-registered origin.
- Revisit condition: Official documentation establishes timestamp interval semantics or guaranteed publication latency, or an implemented data-ingestion service records and validates actual arrival times before forecasts are issued.

## 2026-07-15 - Conditionally approve all five official weather variables for bulk QC only

- Decision: Assign the Phase 3.2 weather-data gate `CONDITIONAL GO`. Conditionally approve air temperature, relative humidity, rainfall, wind speed and wind direction for checksummed 2017-2024 acquisition and archive-scale quality control; do not approve weather feature generation or model training yet.
- Evidence: Five official NEA/data.gov.sg annual collections expose 45 child CSV datasets, 285,808,679 enumerated station-reading records, approximately 48.69 GiB, verified units/schemas and station coordinates. Their clean 2017-2024 intersection fully supports six existing rolling folds. Full missingness, long gaps, station lifecycle and 2025 backfill are not yet established.
- Alternatives: Issue `GO` from sparse samples, reject weather entirely, or fabricate a bulk archive from current-only forwarding.
- Reason: The historical route is technically and legally reproducible, but the missing archive-scale quality evidence prevents defensible modelling approval.
- Consequences: Phase 3.3 may perform immutable acquisition, streaming QC, station-history analysis and a repeated gate only. RQ1 and RQ3 remain partially testable over the restricted common period and are not answered by this decision.
- Revisit condition: Checksummed annual acquisition, full gap/missingness/duplicate/station-history audit, mapping review and record-level availability audit all pass a repeated gate.

## 2026-07-15 - Use W2 and deterministic nearest-centroid mapping as conservative weather candidates

- Decision: Use Weather Scenario W2 (weather observations through `t-2`) as the primary candidate while preserving PM2.5 Scenario B unchanged. Freeze nearest-official-PM2.5-label-centroid mapping as the reproducible geographic fallback and flag ambiguous assignments for review.
- Evidence: Official pages document five-minute publication frequency but no guaranteed delay or hour-boundary availability; **WEATHER PUBLICATION LATENCY NOT DOCUMENTED**. Timestamp interval meaning is also unresolved: **TIMESTAMP SEMANTICS NOT DOCUMENTED**. No official weather-station membership table or machine-readable five-region polygon was found; 29 of 88 sampled stations meet a pre-frozen mapping-uncertainty rule.
- Alternatives: Assume weather is available at `t` or `t-1`, select cutoffs from model performance, manually assign stations, or alter mapping after validation.
- Reason: W2 and deterministic centroid assignment are conservative, transparent and reproducible without claiming unsupported official semantics.
- Consequences: W1 remains sensitivity-only pending a full latency distribution. Every later row must also respect recorded update time at issue time. Uncertainty flags must be reviewed before aggregation; mapping is an approximation, not an official boundary.
- Revisit condition: An official mapping/polygon or publication-latency specification appears, or archive-scale evidence supports a new pre-registered operational rule.

## 2026-07-17 - Validate delivered archives by official record count, schema and checksum

- Decision: Preserve catalogue byte size as expected metadata but accept an annual CSV only when it matches the frozen official datastore record count, has the required readable schema and receives a successful SHA-256; record catalogue/delivered byte-size differences explicitly.
- Evidence: All 40 official downloads were complete readable CSVs and matched their official row counts exactly, while all delivered byte sizes were smaller than the collection metadata `datasetSize` values. The first completed `.part` also produced HTTP 416 when resumed, confirming that byte-size equality to catalogue metadata was not a defensible completeness rule.
- Alternatives: Reject all 40 official CSVs because catalogue bytes differ; trust delivered EOF without row/schema validation; discard and redownload the complete first partial.
- Reason: Independent record-count, schema/readability and checksum controls prove the acquired tabular object while retaining the metadata discrepancy as audit evidence.
- Consequences: The manifest stores expected/actual bytes, expected/actual records, size-match status and SHA-256 separately. No successfully checksummed raw file is overwritten.
- Revisit condition: data.gov.sg documents the exact semantics of `datasetSize` or republishes an archive with a changed official record count/schema.

## 2026-07-17 - Use order-independent bounded cadence QC and prepare the repeated weather gate

- Decision: Supersede the preliminary order-dependent QC counts, use bounded per-station cadence arrays for exact duplicate/unique/gap results under unsorted input, and mark the repeated weather gate ready for review while keeping weather modelling blocked.
- Evidence: The initial sequential assumption produced 1,999,296 apparent ordering effects. The corrected algorithm passes an adversarial unsorted-row test and reconciles 274,052,576 QC records exactly to all 40 manifest counts with bounded memory. It finds 21,376 source-order reversals but computes uniqueness, duplicates and cadence gaps independently of row order.
- Alternatives: Publish preliminary counts, sort multi-gigabyte files in memory, ignore source ordering, or proceed directly to weather feature/model training.
- Reason: Archive QC must be exact and reproducible without whole-file loading, and Phase 3.2 permits only acquisition/QC until a repeated gate reviews the findings.
- Consequences: Archive QC is complete; the gate evidence includes 186 conflicting duplicates, 33,307,495 missing cadence records, 70,380 invalid humidity values, 4,082 negative update delays, 91 station lifecycles, 30 boundary flags and 27 additional metadata flags. W2 and update-time availability remain unchanged. No modelling authorization is inferred.
- Revisit condition: The repeated weather gate explicitly approves the data/mapping/latency findings, or source documentation changes the timestamp, latency or mapping assumptions.

## 2026-07-20 - Conditionally approve selected weather variables for Phase 3.3B development

- Decision: Assign overall verdict `CONDITIONAL GO FOR SELECTED WEATHER FEATURES`. Conditionally approve air temperature, relative humidity, wind speed and wind direction for leakage-safe 2017-2024 development feature engineering; reject rainfall under the exact-complete-hour coverage rule. Keep final weather-model holdout evaluation blocked.
- Evidence: Independent revalidation passed for all 40 archives and 274,052,576 official records. Every approved variable exceeds 95% one-station region-hour coverage in all five regions after deterministic cleaning; rainfall's minimum is 94.8965%. Multi-station shortfalls remain explicit missing values. All 70,380 invalid humidity values, 186 conflicting duplicate rows and 4,082 negative delays have deterministic, tested treatment. All 80 tests and every requested quality check pass.
- Alternatives: Approve all variables because official sources exist; reject all weather because some regions miss the stricter two-station threshold; clip invalid humidity; silently retain first duplicate rows; or use negative delays as fast-publication evidence.
- Reason: The four selected variables retain broad development coverage and can be used conditionally with a two-station regional minimum, preserved missingness and W2 fail-closed timing. Rainfall fails the predeclared one-station coverage floor under the scientifically conservative requirement for all 12 five-minute totals.
- Consequences: A separate Phase 3.3B task may construct only selected-variable development features and run the frozen six-fold common-period experiment. The rainfall-only candidate is documented but not authorised, and the all-approved group excludes rainfall. Models, final features, SHAP, Streamlit and the sealed holdout were not accessed in this gate.
- Revisit condition: New official metadata changes timestamp/mapping semantics; a separately predeclared rainfall completeness rule is justified without performance selection; or a checksummed 2025-2026 acquisition passes its own QC gate.

## 2026-07-20 - Freeze hourly weather aggregation and W2 availability conventions

- Decision: Use Asia/Singapore, floor timestamps to left-labelled `[H,H+1)` hours, require at least two complete station-hour candidates for a regional value, and apply `observation_time <= issue_time-2h` plus a usable nonnegative `reading_update_timestamp <= issue_time`. Missing, malformed or negative update timestamps fail closed. Preserve a later ceiling/right-label sensitivity that cannot be selected from model scores.
- Evidence: Official interval and publication-latency semantics remain undocumented. Negative delays are only `-1` to `-43` seconds, concentrated in 2022-2023 across temperature/humidity/wind and absent from rainfall, which does not support an eight-hour timezone error or fast publication. Paired circular wind and exact 12-reading rainfall rules are deterministic and tested.
- Alternatives: Assume boundary-time availability, invent publication times, arithmetic-average wind degrees, sum rainfall across stations, zero-fill missing rainfall, or select hourly labels from validation performance.
- Reason: The frozen conventions are conservative, leakage-testable and preserve uncertainty without claiming unsupported source semantics.
- Consequences: Every later development row must retain source/update timestamps, station counts, missingness and anomaly flags. Mapping and hourly-boundary choices cannot be modified after forecast results are viewed.
- Revisit condition: Official documentation or an independently logged operational arrival-time study supports a new pre-registered rule.

## 2026-07-21 - Replace ambiguous W2 terminology and freeze the Phase 3.3B-1 feature contract

- Decision: Use `LATENCY_T_MINUS_2` only for the weather availability rule and the `FG_*` identifiers for feature groups. Freeze `FG0_PM25` as the exact 96-column Phase 3 Group D cyclical Scenario B reference with ordered feature-list SHA-256 `9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4`.
- Evidence: The source Phase 3 manifest checksum remains `840deb14ec74d835f83c56cefa5a4fb16e3977e782bfb304b1d2b46ea232697d`; the exact Group D cyclical list is fully reproducible. The old W2 label represented both timing and rainfall in prior design material.
- Alternatives: Continue overloading W2, rename historical reports, or reconstruct a new PM2.5 reference from prose.
- Reason: Separate timing and feature-group namespaces remove executable ambiguity while preserving historical evidence and the already selected PM2.5 information set.
- Consequences: New executable work uses `FG0_PM25`, `FG_FLAGS_ONLY`, `FG_TEMP_HUMIDITY`, `FG_WIND`, `FG_ALL_APPROVED_WEATHER`, `FG_RAIN_DOC_ONLY`, and `LATENCY_T_MINUS_2`. Historical reports are not rewritten. Rainfall remains non-executable.
- Revisit condition: Any PM2.5 predictor addition/removal/rename, masking change, calendar change, target change, or timing change requires a new reference hash and leakage gate.

## 2026-07-21 - Conditionally approve all four weather variables after actual issue-time coverage

- Decision: Retain air temperature, relative humidity, wind speed and wind direction in `FG_ALL_APPROVED_WEATHER` only as conditionally eligible variables with NaN and explicit counts/flags. Assign Phase 3.3B-1 verdict `CONDITIONAL READY FOR PHASE 3.3B-2 MODELLING`.
- Evidence: Minimum actual issue-time availability across the five regions is 72.1039% for temperature, 67.2513% for humidity, 70.4555% for wind speed and 70.0077% for wind direction. Every minimum is at least the frozen 60% conditional threshold but below the 80% primary threshold. Two exhaustive builds produced identical hashes for all four canonical local outputs; 108 pytest and 108 unittest tests and every requested quality check pass.
- Alternatives: Promote variables to primary despite sub-80% regions, reject variables despite exceeding the frozen conditional floor, drop PM2.5 rows with missing weather, or choose eligibility after observing model scores.
- Reason: This applies the predeclared engineering thresholds before model execution and preserves fair identical target rows.
- Consequences: Phase 3.3B-2 may run the frozen development-only comparison with missing weather retained. It must report regional missingness, especially North and Central, and may not reinterpret conditional eligibility from validation performance.
- Revisit condition: Source corrections or a feature-build defect changes actual coverage, or a separately frozen sensitivity design is approved before model execution.

## 2026-07-21 - Freeze nested selection, rainfall evaluation-only use, and final-holdout boundary

- Decision: Use a 90-day inner validation tail within each outer training window, the shared six-hour embargo, the existing three XGBoost configurations, and tie-breaking by MAE, then RMSE, then declared parameter order. Conditionally approve rainfall only as an evaluation-time stratifier. Keep weather-enhanced models ineligible for final holdout evaluation.
- Evidence: All 18 fold/horizon inner and outer embargo checks pass for folds 01-06. Rainfall has reproducible archive evidence but failed the prediction-feature gate and still has unresolved missingness-bias risk. Historical bulk weather ends in 2024.
- Alternatives: Select parameters on outer validation, expand the search, use rainfall as a predictor, change target rows for weather availability, or open the final holdout without 2025-2026 weather QC.
- Reason: Nested selection separates configuration choice from outer evaluation, and the final-holdout boundary prevents an incomplete weather history from becoming a deployed/final candidate.
- Consequences: Outer validation is evaluated once after refitting; all feature groups share issue/target row hashes. Rainfall cannot affect training, selection, targets or causal claims. PM2.5-only Scenario B remains eligible for eventual final evaluation; weather enhancement does not.
- Revisit condition: A separate checksummed 2025-2026 acquisition/QC gate passes, or the nested design is shown incompatible before any model score is viewed.

## 2026-07-28 - Select FG_WIND as the Phase 3.3B-2 development candidate

- Decision: Assign verdict `WEATHER FEATURES PROVIDE ROBUST DEVELOPMENT-FOLD VALUE` under the frozen Phase 3.3B-2 scientific rule and select `FG_WIND` for development interpretation. Retain the pooled direct architecture, Scenario B, `LATENCY_T_MINUS_2` and `xgb_p03_deeper_regularized` for 1h, 3h and 6h. Do not open the final holdout or begin SHAP automatically.
- Evidence: FG_WIND lowers macro MAE versus FG0 by `0.02654`, `0.03645` and `0.02327` at 1h, 3h and 6h (about `0.76%`, `0.91%` and `0.54%`), wins 16/18 macro fold-horizon pairs, and has negative mean deltas for all five regions. The flags-only model loses all 18 macro comparisons. Mapping exclusion retains a negative aggregate macro delta versus FG0, all 90 independent refits are numerically identical, and the leakage audit plus 126-test suite pass.
- Alternatives: Select FG_ALL_APPROVED_WEATHER from one-horizon numerical results, select temperature/humidity, retain FG0 despite consistent wind gains, expand the parameter search, modify station mappings, or evaluate the sealed holdout.
- Reason: FG_WIND has the lowest three-horizon mean macro MAE among the frozen weather candidates and satisfies the predeclared majority-fold, regional-stability, flags-only, reproducibility and mapping-sign conditions. The small magnitude and weakened mapping sensitivity are reported rather than hidden.
- Consequences: Phase 4 SHAP, if separately authorised, should explain the `FG_WIND` pooled direct models for all three horizons using the frozen p03 configuration. Interpretation remains associative and non-causal. Final weather-model evaluation remains ineligible until 2025-2026 weather acquisition/QC passes a separate gate.
- Revisit condition: A defect is found in the model-input/checkpoint/leakage evidence, or a separately preregistered final-weather gate changes eligibility without using holdout performance for selection.

## 2026-07-29 - Attribute FG_WIND gain to measurements, not availability controls

- Decision: Assign Phase 3.3B-2A verdict `WIND MEASUREMENTS PROVIDE INCREMENTAL VALUE BEYOND AVAILABILITY CONTROLS`. Retain `FG_WIND` as the development candidate and approve a separately authorised Phase 4 SHAP task for the pooled direct FG_WIND p03 models at 1h, 3h and 6h. Do not begin SHAP automatically and keep the final holdout sealed.
- Evidence: `FG0_PLUS_WIND_CONTROLS` contains the frozen 96 FG0 predictors plus exactly 14 wind count/availability fields (110 features; ordered hash `53dd035caf92d9442cf5710fd84ef08f8629515dbed49c1f5cc5fe69e9d38c5c`). Controls worsen mean macro MAE versus FG0 by `0.004554`, `0.002884` and `0.001850`, while FG_WIND improves versus the control by `0.031094`, `0.039335` and `0.025115` at 1h/3h/6h. Wind measurements win 16/18 macro and 76/90 region-fold comparisons, improve every horizon, and produce no systematically degraded region. Two full nested runs are prediction- and metric-identical; leakage checks and 140 tests pass.
- Alternatives: Attribute the prior gain mainly to availability controls, treat FG_WIND and the control as indistinguishable, retain FG0 for interpretation, expand model/search scope, or inspect the final holdout.
- Reason: The correct incremental control slightly degrades FG0 rather than reproducing its wind-group gain, and the actual measurement complement restores and exceeds the full observed improvement consistently enough to satisfy the frozen decision rule. The effect is explicitly characterised as small.
- Consequences: Phase 4 should explain only the validated Phase 3.3B-2 FG_WIND pooled direct XGBoost models using `xgb_p03_deeper_regularized` at 1h/3h/6h under Scenario B and `LATENCY_T_MINUS_2`. Control-field effects must not be described as physical meteorological effects. Weather-enhanced final evaluation remains blocked.
- Revisit condition: A defect is found in feature classification, row fairness, checkpoint reuse, nested selection, reproducibility or leakage evidence, or a separately gated 2025-2026 weather route changes final-evaluation eligibility without holdout-driven selection.

## 2026-07-29 - Qualify Phase 4 explanations as stable at family level but region-dependent

- Decision: Assign Phase 4 verdict `SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT`. Permit cautious development-stage use in the report/poster, with explicit North missing-path and Central mapping-sensitivity qualifications. Retain `FG_WIND`; Phase 4 does not reopen model selection.
- Evidence: All 18 primary explanations pass prediction reproduction and additivity over 194,400 validation rows; two independent refits yield exact SHAP equality. Median family-level fold Spearman is 0.9762/1.0000/1.0000 and no material family is driven by one fold. Observed wind attribution is non-trivial and observed-row MAE deltas exceed partial/missing-row gains. However, North has zero usable wind measurements, and excluding frozen uncertain stations changes Central coverage from 95.27% to zero and worsens mean MAE by about 0.049-0.056 across horizons.
- Alternatives: Claim fully stable explanations from aggregate correlations; reject explanations as missingness-driven; reinterpret North gains as local observed-wind evidence; omit Central sensitivity; or use SHAP to reconfirm candidate selection.
- Reason: Technical validity and broad family stability support model-level interpretation, but regional coverage and mapping evidence materially constrain physical wording. Partial stability is the only frozen verdict that preserves both results.
- Consequences: Use the terms model-associated contribution, predictive association and missing-path attribution. Never interpret normalized SHAP as forecast improvement, pollution-source share or causality. The final holdout remains sealed and the weather-enhanced model remains ineligible for final evaluation pending a separate 2025-2026 weather gate.
- Revisit condition: A defect changes frozen predictions/SHAP lineage, an independently registered mapping supplies usable North/Central observations without validation-based selection, or later final-evaluation evidence is authorised after a checksummed 2025-2026 weather QC gate.

## 2026-09-05 - Keep native XGBoost for the first real SBC feasibility trial

- Decision: Assign D3A verdict `EDGE INFERENCE FEASIBILITY CONDITIONAL`. Retain the unchanged native XGBoost `FG0_PM25` strict-replay runtime for D3B; require an actual 64-bit Linux Raspberry-Pi-class/SBC measurement before selecting or buying hardware, and do not begin model conversion.
- Evidence: The verified three-booster pack is 1.150 MiB (1.174 MiB including its manifest). Across 15 cold and 50 warm development-period requests, mean complete warm latency was 553.15 ms, native DMatrix plus prediction was 12.26 ms, booster loading was 23.39 ms, and p95 peak RSS was 339.84 MiB. History loading plus feature construction accounted for 91.6% of mean warm latency. All 65 requests reproduced one successful result identity and prediction hash without final-holdout access.
- Alternatives: Select or buy a specific Raspberry Pi from theoretical specifications, target a 512 MB device immediately, convert to ONNX/Treelite/TFLite before identifying a native-runtime problem, or treat desktop results as proof of ARM performance.
- Reason: The native model component is already small and non-dominant on the host, while ARM installation, memory headroom, CPU/thermal behaviour and cross-host numerical fidelity remain unmeasured. A real-device native trial is the narrowest evidence-producing next step.
- Consequences: D3B must test the pinned native stack first on an available 64-bit Linux SBC, preserve exact Scenario-B input semantics, and require `abs(edge_prediction - verified_host_prediction) <= 1e-12` for every region/horizon. No edge approximation may relax fidelity without a separately authorised scientific decision. ThingsBoard remains optional operational monitoring and adds no scientific value.
- Revisit condition: A real SBC trial fails a predeclared installation, latency, RSS, storage, CPU/thermal or fidelity gate and profiling attributes the failure to native XGBoost rather than the bounded history/feature path.

## 2026-12-07 — Use the Viva-confirmed Futuristic Demo Edition for the MSc branch

- The classroom operator confirmed that the penultimate 3 December build was used while the Command Center R2 successor was still in progress. Its archive supplied the exact UI, runtime and replay payloads for the release.
- Used the remediated main revision as the integration base to preserve the full research code and avoid reviving removed row-level artefacts. Kept original archive evidence and all earlier refs. The branch includes a checked set of historical replay inputs and released scientific aggregates.
- The release scope records the unresolved Git history and P001 boundaries. Revisit access and packaging before an external transfer.
