# Document Authority Matrix

**Version:** 2.2
**Date:** 2026-09-30
**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

## 1. Purpose

This file defines which source controls when two project documents disagree. It exists because the repository contains valid historical proposals, reports, slides and phase records from different project stages.

A historical document may be scientifically valuable without being authoritative for current scope or status.

## 2. Authority tiers

### Tier 0 — Current governance / source of truth

These files control current identity, architecture, status and policy.

| Domain | Controlling source | Rule |
|---|---|---|
| Project name, target, horizons, regions, terminology, non-claims | `PROJECT_IDENTITY.md` | Highest authority for human-facing identity |
| Forward research architecture, planned phases, Strategy Freeze, Phase 6, stop rules | `RESEARCH_ARCHITECTURE.md` | Highest authority for future research plan |
| Dissertation scientific research questions | Registered IoT-integrated proposal wording, reconciled by `reports/phase8a1_research_question_traceability_audit.md` | Exactly two proposal-traceable RQs: forecast accuracy and incremental availability-aware wind value |
| Phase-specific current status | Latest phase-specific report/verdict, then `PROGRESS.md` | A later phase report refines older planning status |
| Accepted project decisions | `DECISIONS.md` | Controls accepted decisions unless explicitly superseded later |
| Known scientific/deployment limitations | Latest phase-specific evidence plus `KNOWN_LIMITATIONS.md` | Never use an older draft to remove a later limitation |
| Deployment scope and boundaries | `DEPLOYMENT_SCOPE.md` plus current D0 architecture docs | Controls IoT/edge scope |
| Canonical terminology | `docs/TERMINOLOGY.md` | Must remain consistent with `PROJECT_IDENTITY.md` |
| Codex operating instructions | `AGENTS.md` | Operational default; specialised newer Tier-0 files override stale embedded summaries |

### Tier 1 — Frozen scientific evidence

Phase reports, scientific verdicts, machine-readable result tables, manifests and hashes control scientific facts.

Order inside Tier 1:
1. final correction/patch verdict for the same phase;
2. final phase scientific verdict;
3. detailed phase report;
4. machine-readable summary/result table;
5. manifest/config/hash for exact executable lineage;
6. earlier audit/draft from the same phase.

Examples:
- Phase 2: `reports/phase2_post_correction_certification.md` overrides Phase 2 v1 claims.
- Phase 4B-C: `reports/phase4bc_patch_verdict.md` and `reports/phase4bc_credibility_and_alignment_patch.md` override uncorrected Phase 4B bootstrap interpretation.
- Exact numeric values should be traced to the matching `reports/tables/*.csv` or manifest where practical.

### Tier 2 — Current human-facing drafts

Proposal/report/slides that are still useful for narrative, diagrams and explanation.

They **must not override Tier 0 or Tier 1**.

Use them for:
- wording;
- explanation;
- presentation structure;
- figures/diagrams that remain valid;
- supervisor-facing narrative.

Do not use them to infer:
- current phase status;
- current next task;
- latest corrected metrics;
- current architecture;
- whether an experiment is complete;
- whether the holdout may be opened.

### Tier 3 — Historical / superseded / archive-only

Historical proposals, old reports, opening slides, old project names and superseded design notes.

They are retained for provenance. They may explain how the project evolved, but they are never the source of current scope/status.

## 3. Domain-specific conflict resolution

| Conflict | Current controlling rule |
|---|---|
| "Air Quality Prediction / Pollution Source Correlation" vs PM2.5 forecasting | `PROJECT_IDENTITY.md` wins. Current project is PM2.5 concentration forecasting, not general air-quality or source-correlation analysis. |
| Trend classification vs regression | `PROJECT_IDENTITY.md` + `docs/TERMINOLOGY.md` win. Regression is primary; trend is derived. |
| Phase 2 v1 vs corrected v2 | `phase2_post_correction_certification.md` wins. Use `phase2_chronological_v2_horizon_purged` only. |
| Old eight-fold PM2.5 results vs six-fold weather-study results | Both are valid in their own scope. Never compare them as if they were the same population. |
| "Phase 4B-C pending" in old report vs current phase status | Phase 4B-C final patch verdict wins: COMPLETE. |
| Old Phase 4B bootstrap vs corrected bootstrap | Phase 4B-C corrected fold-preserving bootstrap wins. |
| Proposal v4.0 "Phase 5A -> final holdout" roadmap vs Architecture v2.1 | `RESEARCH_ARCHITECTURE.md` wins: 5A/V0, advanced development, Strategy Freeze, then Phase 6. |
| Architecture v2.1 "Phase 5A not started" vs later 5A-P0 report | Latest phase-specific report wins: 5A-P0 COMPLETE; acquisition BLOCKED. |
| Older governance / TCN milestone / GRU readiness vs completed Phase 5B evidence | `reports/phase5b_gru_development_milestone_summary.md` and `reports/phase5b_learned_temporal_comparison_closure.md` win: TCN COMPLETE, GRU COMPLETE, neither replaces FG0 and Phase 5B CLOSED. Phase 6A separately controls the later frozen final route. Earlier readiness statements remain historical provenance. |
| Pre-Phase-6A planning vs completed Strategy Freeze | `reports/phase6a_pre_final_strategy_freeze.md` and `reports/tables/phase6a_strategy_freeze.json` control the frozen scientific choices. Their recorded "not executed" state is historical and is superseded for current status by the final release and Phase 6C. |
| Phase 6A frozen protocol vs Phase 6B execution readiness | Phase 6A remains authoritative for scientific choices. `reports/phase6b_final_holdout_execution_preflight.md`, its JSON and runner config control only their historical fail-closed readiness state; they did not authorise access or alter the protocol. Current execution status is controlled by the final release and Phase 6C. |
| Phase 6B supervisor gate vs supervisor-unavailable contingency | `reports/phase6b1_supervisor_unavailable_contingency_amendment.md` superseded only the earlier claim that supervisor confirmation must precede scientific evaluation. Acknowledgement was preferred and documented if available, but non-blocking absent an explicit controlling university rule. Phase 6A continued to control every scientific choice; the later one-time execution and Phase 6C record that the gate was satisfied without changing the protocol. |
| Historical Phase 6B token vs amendment-aware execution gate | `reports/phase6b2_amendment_aware_final_holdout_preflight.md`, its JSON and `configs/phase6b_final_evaluation_v2.json` controlled the final pre-execution readiness state. The v1 token asserting supervisor confirmation is retired, and the v2 token is consumed. Phase 6B2 changed no scientific element of the Phase 6A protocol and is now historical execution provenance. |
| Pre-release Phase 6 status vs completed final evaluation | The immutable release under `reports/final/phase6a_fg0_pm25_final_evaluation_v1`, then `reports/phase6c_final_holdout_evaluation_summary.md` and its validation manifest control current Phase 6 status and results. Phase 6A/6B/6B1/6B2 remain frozen pre-release authority/provenance but no longer describe current execution status. |
| Scientific release model vs Phase 7C operational refit | The Phase 6 release remains the sole authority for scientific results. `reports/phase7c_fg0_deployment_refit.md` and its manifest control only the later operational pack `fg0_pm25_deployment_refit_v1`; former-holdout training rows do not create a new scientific evaluation claim. |
| Historical replay model vs live/current model | Historical replay remains controlled by `strict_replay_fg0_fold06_model_pack_v1`. Phase 7C controls the `LIVE / CURRENT` default only; predictions may differ because the fitted packs have distinct roles and populations. |
| D1 MQTT v0 vs Phase 7D MQTT v1 | D1 v0 remains frozen historical-replay transport evidence. `reports/phase7d_demo_and_deployment_closure.md` and `configs/phase7d_mqtt_v1.json` control the dual-mode demo transport and do not alter scientific evidence. |
| v0.5.1 GRU-pending language vs completed Phase 5B evidence | Tier-1 Phase 5B closure wins. `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.5.1_A5.docx` is an unchanged historical reference; it is not current phase-status authority. |
| v0.9.3 human dissertation working version vs Tier-0/Tier-1 governance and evidence | `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.9.3_A5_Academic.docx` is the local current human draft. It preserves the completed scientific programme and Phases 7A-7D evidence, but cannot override governance or frozen evidence and is not the final submitted dissertation. v0.9.2 is the unchanged previous committed baseline; v0.9 and v0.8 remain historical predecessors; v1.0 remains reserved. |
| Fixed ESP32 deployment vs edge feasibility | Current deployment architecture wins: D3A feasibility precedes hardware commitment; ESP32 may be display/lightweight endpoint. |
| Server-only inference vs on-device inference | Architecture v2.1 extends D0. D3A host-side feasibility evidence is complete; physical on-device implementation remains optional and unexecuted. |
| Weather gain as causal evidence | Tier-1 phase verdicts win: association only; no causal source claim. |
| Empirical residual bands called confidence/guaranteed intervals | Tier-1 Phase 4B/4B-C wording wins: transfer-calibrated empirical residual bands without formal guarantee. |
| North weather interpretation | Phase 4 evidence wins: zero usable local wind; no observed local-wind claim. |
| Central weather interpretation | Phase 4 evidence wins: materially mapping-dependent. |
| Fixed-55 warning claim | Phase 4B-C wins: rare support and weak recall; not a reliable warning model. |
| Current assessment requirements vs old planning note | Official module handbook/Canvas brief wins over repository summaries. |

## 4. Resolved governance distinctions

The distinctions below are resolved current policy, not pending cleanup.

### 4.1 Dissertation RQs versus Architecture v2.1 planning questions

The authoritative dissertation scientific RQs are the two exact
proposal-traceable questions: forecast accuracy and the incremental value of
availability-aware wind. The three XGBoost-era analytical questions remain
historical/core-foundation framing only. Architecture v2.1's four questions are
forward-looking planning/governance questions only.

**Resolution:** `AGENTS.md` now states this distinction explicitly. TCN/GRU is
supporting comparison evidence, Phase V0 is a future feasibility gate and Phase
7 is engineering/demo evidence; none creates an additional dissertation
scientific RQ.

### 4.2 Completed Phase 5B versus general deep-learning restriction

The earlier general restriction did not itself authorise an advanced model.
TCN and GRU later received separate matched-protocol authority and completed
their Phase 5B development evaluations.

**Resolution:** Phase 5B is closed; neither TCN nor GRU replaces FG0. No rerun,
retuning, extra neural family or roadmap item is automatically authorised.

### 4.3 Human-facing draft roadmaps

Several Word/PPT drafts predate Architecture v2.1 and/or Phase 4B-C.

**Resolution:** retain them unchanged for provenance. Any new Proposal/Report/PPT version must be generated from Tier 0 + Tier 1, not by editing an old status table in place.

### 4.4 Historical phase reports versus current status

Phase reports remain frozen provenance for the state and evidence at their
recorded time. Current execution/completion status comes from the latest
phase-specific report/verdict and current Tier-0 governance. Historical words
such as `READY`, `sealed` or `not executed` must not be lifted out of their
dated context to override completed Phase 6 or Phase 7 status.

### 4.5 Assessment wording

`AGENTS.md` lists a 2,500-word IEEE-style case report as an expected artefact and explicitly says exact assessment requirements are provisional. The June 2026 MSc Project handbook states the summative coursework is a written major report of up to 15,000 words plus artefact and a compulsory viva.

**Resolution:** do not delete the 2,500-word case-report artefact if it is separately required, but use the official handbook/Canvas brief for final summative submission requirements.

## 5. Numerical-evidence precedence

When a number appears in multiple places:

1. identify the phase and population;
2. use the latest correction/patch for that phase;
3. prefer the matching machine-readable result table;
4. retain the phase report/verdict for interpretation;
5. never copy a number from an older Word/PPT if a Tier-1 source exists.

Examples:
- Use Phase 4B-C tables for corrected bootstrap and fixed-55 metrics.
- Use Phase 3.3B-2 tables for six-fold FG0/FG_WIND comparison.
- Use Phase 3 information-set summary for eight-fold Scenario B reference results.
- Use `reports/tables/phase5b_gru_vs_fg0_tcn_persistence.csv` only for the
  matched six-fold persistence/FG0/TCN/GRU comparison; do not mix the older
  eight-fold PM2.5 summary into that table.
- Use `reports/tables/phase6a_strategy_freeze.json` for the frozen final-route
  policy and protocol identity. It contains no final-holdout score.
- Use `reports/tables/phase6b_final_holdout_preflight.json` for no-access runner
  readiness and recorded code/config/environment identities. It contains no
  final-holdout row or score and does not authorise execution.
- Use `reports/tables/phase6b2_final_holdout_preflight.json` for the current
  amendment-aware pre-execution gate, retired-token status and the final
  no-access readiness snapshot. It contains no final-holdout row or score and
  is now historical execution provenance.
- Use the released tables under
  `reports/final/phase6a_fg0_pm25_final_evaluation_v1/` for exact final scores,
  event/failure evidence and prediction/model hashes. Use
  `reports/tables/phase6c_final_holdout_release_manifest.json` for the
  post-release integrity verdict and one-time execution-state reconciliation.
- Do not combine eight-fold and six-fold summaries into one unlabeled performance table.

## 6. Historical-document handling rule

Historical artefacts are immutable provenance unless a clearly versioned successor is created.

For the current report line, v0.9.3 is the local active human working draft;
v0.9.2 remains the unchanged previous committed baseline. It preserves Tier-1
Phase 5B closure, Phase 6A policy, the immutable one-time final results, Phase
6C validation and the completed Phase 7A-7D engineering evidence, while adding
the controlled full-package scholarly revision without scientific execution.
Its institutional Harvard variant, counting rule and cover fields remain
pending; it is not the final submitted dissertation. Version v0.8 is the historical full-system pre-
editorial reference and v0.7 is the historical final-science reference before
engineering integration. Versions v0.9.2, v0.9, v0.8, v0.7, v0.6, v0.5.1, v0.5 and v0.4 must
not be overwritten or silently updated. Version v1.0 is reserved for final
submission after the remaining Canvas-dependent requirements are confirmed.

Allowed:
- retain old title inside old file;
- quote historical decision with explicit date/version;
- reuse still-valid figures after checking Tier-1 evidence;
- create a new version aligned to current governance.

Not allowed:
- silently rewrite old frozen artefacts;
- use old status text as current status;
- rename frozen experiment IDs for presentation;
- restore superseded terminology into new outputs.

## 7. AI/Codex read order

For every substantial new task, read in this order:

1. `PROJECT_IDENTITY.md`
2. `PROJECT_MASTER_STATE.md`
3. `RESEARCH_ARCHITECTURE.md`
4. `DOCUMENT_AUTHORITY_MATRIX.md`
5. `DECISIONS.md`
6. `KNOWN_LIMITATIONS.md`
7. `PROGRESS.md`
8. `DEPLOYMENT_SCOPE.md` when deployment is relevant
9. the latest phase-specific report/verdict for the task
10. machine-readable tables/manifests needed for exact numbers

`AGENTS.md` remains mandatory, but where an embedded summary conflicts with a newer specialised Tier-0 source, the specialised source controls.

## 8. Final rule

**Current governance controls scope. Frozen phase evidence controls science. Historical human-facing drafts preserve provenance but never override either.**
