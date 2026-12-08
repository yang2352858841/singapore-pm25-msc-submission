# Document Register

**Version:** 2.2
**Date:** 2026-09-30
**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

Status labels:
- `CURRENT_SOURCE_OF_TRUTH`
- `FROZEN_EVIDENCE`
- `CURRENT_HUMAN_DRAFT`
- `HISTORICAL_REFERENCE`
- `SUPERSEDED`
- `ARCHIVE_ONLY`
- `EXTERNAL_GOVERNANCE`

## 1. Current governance

| Path / artefact | Status | Authority / use |
|---|---|---|
| `PROJECT_IDENTITY.md` | `CURRENT_SOURCE_OF_TRUTH` | Canonical name, target, horizons, regions, terminology and non-claims |
| `PROJECT_MASTER_STATE.md` | `CURRENT_SOURCE_OF_TRUTH` | Consolidated current state; points back to phase evidence |
| `RESEARCH_ARCHITECTURE.md` | `CURRENT_SOURCE_OF_TRUTH` | Architecture v2.1, future phases, forward-looking planning questions, Strategy Freeze, Phase 6, stop rules; not dissertation-RQ authority |
| `DOCUMENT_AUTHORITY_MATRIX.md` | `CURRENT_SOURCE_OF_TRUTH` | Conflict/supersession rules |
| `DOCUMENT_REGISTER.md` | `CURRENT_SOURCE_OF_TRUTH` | Document classification registry |
| `DECISIONS.md` | `CURRENT_SOURCE_OF_TRUTH` | Accepted decisions and revisit conditions |
| `KNOWN_LIMITATIONS.md` | `CURRENT_SOURCE_OF_TRUTH` | Accumulated scientific/deployment limitations |
| `PROGRESS.md` | `CURRENT_SOURCE_OF_TRUTH` | Chronological activity/status ledger; phase-specific reports may refine latest status |
| `DEPLOYMENT_SCOPE.md` | `CURRENT_SOURCE_OF_TRUTH` | Deployment and Edge-AI boundary |
| `docs/TERMINOLOGY.md` | `CURRENT_SOURCE_OF_TRUTH` | Approved terminology |
| `AGENTS.md` | `CURRENT_SOURCE_OF_TRUTH` | Codex operating instructions; embedded stale summaries yield to specialised newer Tier-0 files |
| `README.md` | `CURRENT_HUMAN_DRAFT` | Repository overview; not the authority for phase-specific status |

## 2. Architecture and deployment planning

| Path | Status | Notes |
|---|---|---|
| `docs/iot_deployment_architecture.md` | `CURRENT_SOURCE_OF_TRUTH` | D0 deployment architecture, extended by v2.1 Edge-AI planning |
| `docs/historical_replay_spec.md` | `CURRENT_SOURCE_OF_TRUTH` | Replay semantics; completed final-evaluation period excluded |
| `docs/iot_evaluation_plan.md` | `CURRENT_SOURCE_OF_TRUTH` | IoT/edge engineering evaluation separate from ML accuracy |
| `docs/DEMO_RUNBOOK.md` | `CURRENT_SOURCE_OF_TRUTH` | Phase 7D exact local launch, 3–5 minute sequence, MQTT commands, failure fallback and non-claims |
| `docs/research_gap_and_contribution.md` | `CURRENT_HUMAN_DRAFT` | Research contribution narrative; defer roadmap/status to v2.1 |
| `reports/research_architecture_v2_1_migration_report.md` | `FROZEN_EVIDENCE` | Records the v2.1 documentation migration |
| `reports/project_identity_migration_report.md` | `FROZEN_EVIDENCE` | Records identity/terminology migration |

## 3. Frozen scientific evidence chain

| Path | Status | Controls |
|---|---|---|
| `reports/phase2_post_correction_certification.md` | `FROZEN_EVIDENCE` | Corrected Phase 2 v2 certification and holdout isolation |
| `reports/phase3_information_set_fairness_audit.md` | `FROZEN_EVIDENCE` | Scenario A/B information-set fairness |
| `reports/phase3_xgboost_validation_report.md` | `FROZEN_EVIDENCE` | Phase 3 XGBoost development results |
| `reports/phase3b1_feature_engineering_gate.md` | `FROZEN_EVIDENCE` | Weather feature gate, hashes, leakage controls |
| `reports/phase3b1_weather_feature_readiness_review.md` | `FROZEN_EVIDENCE` | Phase 3.3B-1 readiness qualifications |
| `reports/phase3b2_weather_model_comparison.md` | `FROZEN_EVIDENCE` | Six-fold weather model comparison |
| `reports/phase3b2_weather_scientific_verdict.md` | `FROZEN_EVIDENCE` | FG_WIND development-candidate verdict |
| `reports/phase3b2a_incremental_wind_control_diagnostic.md` | `FROZEN_EVIDENCE` | Measurements-vs-controls diagnostic |
| `reports/phase3b2a_scientific_verdict.md` | `FROZEN_EVIDENCE` | Incremental wind-value verdict |
| `reports/phase4_shap_explanation_and_stability.md` | `FROZEN_EVIDENCE` | SHAP family/region/stability evidence |
| `reports/phase4_shap_scientific_verdict.md` | `FROZEN_EVIDENCE` | Phase 4 final verdict |
| `reports/phase4b_failure_and_uncertainty.md` | `FROZEN_EVIDENCE` | Failure slices, residuals, empirical bands |
| `reports/phase4b_scientific_verdict.md` | `FROZEN_EVIDENCE` | Phase 4B scientific verdict |
| `reports/phase4bc_credibility_and_alignment_patch.md` | `FROZEN_EVIDENCE` | Corrected bootstrap, fixed-55 and PR-AUC |
| `reports/phase4bc_errata_and_clarifications.md` | `FROZEN_EVIDENCE` | Clarification layer |
| `reports/phase4bc_patch_verdict.md` | `FROZEN_EVIDENCE` | Authoritative Phase 4B-C patch verdict |
| `reports/weather_repeated_gate_review.md` | `FROZEN_EVIDENCE` | 2017–2024 weather gate and unresolved publication latency |
| `reports/weather_repeated_gate_decision.md` | `FROZEN_EVIDENCE` | Conditional weather approval and final-weather holdout block |
| `reports/phase5a_weather_preflight.md` | `FROZEN_EVIDENCE` | 2026-09-04 preflight: 5A-P0 complete, acquisition blocked |
| `reports/phase5b_p1_6b0_scientific_executor_integration.md` | `FROZEN_EVIDENCE` | Dedicated fail-closed TCN scientific CLI/executor integration; no scientific fit |
| `reports/tables/phase5b_p1_6b0_executor_preflight.json` | `FROZEN_EVIDENCE` | Machine-readable no-training environment/disk/budget/run-state dry-run |
| `configs/phase5b_p1_6b_tcn_execution.json` | `CURRENT_SOURCE_OF_TRUTH` | Exact plan-bound scientific execution contract and stable run identity |
| `reports/phase5b_p1_6b5_windows_metrics_publication_recovery.md` | `FROZEN_EVIDENCE` | Final TCN aggregation recovery, checkpoint integrity, exact metrics and reliability provenance |
| `reports/phase5b_tcn_development_milestone_summary.md` | `FROZEN_EVIDENCE` | Concise final TCN development interpretation and milestone freeze |
| `reports/tables/phase5b_p1_6b5_final_validation.json` | `FROZEN_EVIDENCE` | 91-fit completion, checkpoint preservation, repeat, metric and summary validation |
| `reports/phase5b_gru_gate_readiness.md` | `FROZEN_EVIDENCE` | Historical pre-run GRU contract/fairness/infrastructure readiness gate; superseded for completion status by the GRU milestone and Phase 5B closure |
| `configs/phase5b_gru_execution_v1.json` | `FROZEN_EVIDENCE` | Exact executed fail-closed GRU family/configuration, plan identity, environment, resource guards, budget and acknowledgement |
| `experiments/manifests/phase5b_gru_authorised_fit_plan.json` | `FROZEN_EVIDENCE` | Deterministic predeclared 91-fit GRU plan; no result values |
| `reports/tables/phase5b_gru_preflight.json` | `FROZEN_EVIDENCE` | Machine-readable pre-run population/environment/disk/budget/ledger-state gate; retained as execution provenance |
| `reports/phase5b_gru_development_milestone_summary.md` | `FROZEN_EVIDENCE` | Final GRU development interpretation, checkpoint/result reconciliation, variability and threshold adjudication |
| `reports/phase5b_learned_temporal_comparison_closure.md` | `FROZEN_EVIDENCE` | Authoritative matched persistence/FG0/TCN/GRU closure and Strategy-Freeze handoff |
| `reports/phase6a_pre_final_strategy_freeze.md` | `FROZEN_EVIDENCE` | Authoritative Phase 6A model/modality/live/stale/uncertainty/risk/regional/final-protocol/deployment-refit freeze |
| `reports/phase6b_final_holdout_execution_preflight.md` | `FROZEN_EVIDENCE` | No-holdout-access final-runner readiness, guard design, supervisor-gate classification and conditional verdict; contains no final score |
| `reports/phase6b1_supervisor_unavailable_contingency_amendment.md` | `FROZEN_EVIDENCE` | Current contingency authority for the supervisor-acknowledgement classification only; preserves the Phase 6A scientific protocol and requires separate one-time execution authorisation |
| `reports/phase6b2_amendment_aware_final_holdout_preflight.md` | `FROZEN_EVIDENCE` | Historical final no-access execution-gate readiness; binds Phase 6A and Phase 6B1, retires the supervisor-confirmation token and records the pre-execution zero-evaluation state |
| `reports/final/phase6a_fg0_pm25_final_evaluation_v1/` | `FROZEN_EVIDENCE` | Authoritative immutable one-time Phase 6 release: models, protected predictions, exact metrics, failure/event summaries, environment, contract, markers and execution manifest |
| `reports/phase6c_final_holdout_evaluation_summary.md` | `FROZEN_EVIDENCE` | Post-release validation, exact result summary, scientific interpretation, post-score freeze and report-successor plan |
| `reports/phase7a_live_pm25_ingestion_and_runtime.md` | `CURRENT_SOURCE_OF_TRUTH` | Operational official-source PM2.5 contract, stale policy, runtime-model identity, CLI, tests and Streamlit-readiness verdict |
| `reports/phase7b_streamlit_live_mode_integration.md` | `CURRENT_SOURCE_OF_TRUTH` | Streamlit historical/live mode boundary, exact Phase 7A integration, UI states, real-source smoke, validation and Phase 7B verdict |
| `reports/phase7c_fg0_deployment_refit.md` | `CURRENT_SOURCE_OF_TRUTH` | Post-evaluation deployment boundary, exact training population, separate model identity, pack hashes, live integration, smoke, validation and Phase 7C verdict |
| `reports/phase7d_demo_and_deployment_closure.md` | `CURRENT_SOURCE_OF_TRUTH` | Final local Streamlit, live/replay, dual-mode MQTT, visual QA, public-showcase assessment, hardware disposition and Phase 7D verdict |
| `reports/phase8b_submission_readiness_audit.md` | `FROZEN_EVIDENCE` | Completed pre-editorial audit of v0.8 covering dissertation structure, literature, methodology, LSEP, claims, citations, figures, tables, placeholders, word count and the authorised v0.9 successor scope |
| `configs/phase6b_final_evaluation_v1.json` | `FROZEN_EVIDENCE` | Historical Phase 6B runner contract retained unchanged; its supervisor-confirmation execution token is retired and cannot authorise execution |
| `configs/phase6b_final_evaluation_v2.json` | `FROZEN_EVIDENCE` | Executed amendment-aware one-time gate for the unchanged `phase6a_fg0_pm25_final_evaluation_v1` protocol; its token is consumed and cannot authorise a rerun |
| `configs/phase7c_fg0_deployment_refit_v1.json` | `CURRENT_SOURCE_OF_TRUTH` | Exact no-search deployment-refit training, feature, population, output and scientific-release protection contract |
| `configs/live_pm25_runtime_v1.json` | `CURRENT_SOURCE_OF_TRUTH` | Phase 7A source/freshness contract with Phase 7C deployment-pack default; no scientific-selection authority |
| `configs/phase7d_mqtt_v1.json` | `CURRENT_SOURCE_OF_TRUTH` | Dual-mode MQTT v1 schema/profile, localhost broker, five topics, QoS 1 and retain=false |
| `models/deployment/fg0_pm25_deployment_refit_v1/` | `CURRENT_SOURCE_OF_TRUTH` | Compact three-model operational pack, feature contract, training-population record and hash-bound manifest; not scientific evidence |

## 4. Machine-readable summary tables in the consolidation pack

| Path | Status | Use |
|---|---|---|
| `reports/tables/phase3_information_set_summary.csv` | `FROZEN_EVIDENCE` | Eight-fold Scenario B reference metrics |
| `reports/tables/phase3b2_summary_metrics.csv` | `FROZEN_EVIDENCE` | Six-fold FG0/weather summary metrics |
| `reports/tables/phase3b2a_summary_metrics.csv` | `FROZEN_EVIDENCE` | Wind-control diagnostic summary |
| `reports/tables/phase4_wind_coverage_by_fold_region.csv` | `FROZEN_EVIDENCE` | Region/fold wind support |
| `reports/tables/phase4b_overall_error_metrics.csv` | `FROZEN_EVIDENCE` | Phase 4B point-error summary |
| `reports/tables/phase4bc_block_bootstrap_mae_delta.csv` | `FROZEN_EVIDENCE` | Corrected block-bootstrap result |
| `reports/tables/phase4bc_fixed55_event_metrics.csv` | `FROZEN_EVIDENCE` | Fixed `>55` event metrics |
| `reports/tables/phase4bc_fixed55_pr_auc.csv` | `FROZEN_EVIDENCE` | Fixed `>55` PR-AUC |
| `reports/tables/project_identity_legacy_term_audit.csv` | `FROZEN_EVIDENCE` | Legacy terminology audit |
| `reports/tables/weather_2025_2026_route_plan.csv` | `FROZEN_EVIDENCE` | Predeclared weather-extension route options |
| `reports/tables/phase5b_tcn_vs_fg0_persistence.csv` | `FROZEN_EVIDENCE` | Exact report-ready TCN, FG0 and persistence comparison |
| `reports/tables/phase5b_tcn_development_milestone_manifest.json` | `FROZEN_EVIDENCE` | TCN plan/run lineage, fit/checkpoint counts, paths, validation and holdout status |
| `reports/tables/phase5b_gru_vs_fg0_tcn_persistence.csv` | `FROZEN_EVIDENCE` | Exact report-ready six-fold persistence, FG0, TCN and GRU MAE/RMSE comparison and deltas |
| `reports/tables/phase5b_gru_development_milestone_manifest.json` | `FROZEN_EVIDENCE` | GRU plan/run/lock identities, fit/checkpoint/result counts, reconciliation, threshold and closure status |
| `reports/tables/phase6a_strategy_freeze.json` | `FROZEN_EVIDENCE` | Machine-readable selected FG0 route, policies, frozen Phase 6 protocol identity, supervisor items and holdout status |
| `reports/tables/phase6b_final_holdout_preflight.json` | `FROZEN_EVIDENCE` | Machine-readable metadata-only dry-run, runner identities, environment/resources, zero scientific executions and conditional readiness |
| `reports/tables/phase6b2_final_holdout_preflight.json` | `FROZEN_EVIDENCE` | Machine-readable amendment-aware final no-access dry-run, retired-token status and pre-execution readiness snapshot |
| `reports/tables/phase6c_final_holdout_summary.csv` | `FROZEN_EVIDENCE` | Exact report-ready final macro/regional FG0, matched-persistence and development-comparison values |
| `reports/tables/phase6c_final_holdout_release_manifest.json` | `FROZEN_EVIDENCE` | Machine-readable Phase 6C path/schema/hash, one-time execution, publication and post-score-freeze validation |
| `reports/tables/phase7c_fg0_deployment_refit_manifest.json` | `CURRENT_SOURCE_OF_TRUTH` | Machine-readable operational identity, exact configuration/population, environment, model hashes and unchanged scientific-release snapshot |
| `reports/tables/phase7d_mqtt_live_smoke.json` | `FROZEN_EVIDENCE` | Real local-broker live payload, QoS acknowledgement, exact projection and duplicate-delivery evidence |
| `reports/tables/phase7d_visual_qa.json` | `FROZEN_EVIDENCE` | Browser-rendered live/replay and automated failure-state visual QA record |
| `reports/tables/phase8b_submission_checklist.csv` | `FROZEN_EVIDENCE` | Machine-readable Phase 8B submission-readiness findings and v0.9 editorial actions |

Other manifests/configs/result tables remain Tier-1 scientific lineage even if not copied into the compact consolidation pack.

## 5. Repository Word/PDF/PPT narrative artefacts

| Artefact | Status | Interpretation |
|---|---|---|
| `paper/Singapore_PM25_Short_Horizon_Project_Proposal.docx` | `CURRENT_HUMAN_DRAFT` | Repository proposal narrative; roadmap/status defer to Architecture v2.1 and latest phase reports |
| `Singapore_PM25_Short_Horizon_Project_Proposal_v3.1_A5.docx` | `HISTORICAL_REFERENCE` | Identity-aligned proposal successor from an earlier stage; not current architecture |
| `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.9.3_A5_Academic.docx` | `CURRENT_HUMAN_DRAFT` | Local controlled scholarly successor; 19 pages, Word 14,372 overall / 12,918 main chapters; scientific content preserved; cover and institutional-format requirements pending; not final submission |
| `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.9.2_A5_Academic.docx` | `HISTORICAL_REFERENCE` | Previous committed dissertation baseline; retained byte-for-byte unchanged as the v0.9.3 integration source |
| `reports/V093_SCHOLARLY_REVISION_INTEGRATION_REPORT.md` | `CURRENT_HUMAN_DRAFT` | v0.9.3 editorial integration and verification record; does not authorise scientific execution or final submission |
| `reports/tables/v093_scholarly_revision_integration_validation.json` | `CURRENT_HUMAN_DRAFT` | Machine-readable editorial validation record with hashes, citation resolution and preservation checks; not a new scientific result |
| `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.9_A5.docx` | `HISTORICAL_REFERENCE` | Preserved submission-oriented editorial predecessor; superseded as the current human dissertation baseline by v0.9.2 |
| `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.8_A5.docx` | `HISTORICAL_REFERENCE` | Preserved full-system pre-editorial dissertation draft integrating the completed scientific programme with Phases 7A-7D; retained unchanged for provenance |
| `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.7_A5.docx` | `HISTORICAL_REFERENCE` | Preserved final-science working report before Phase 7 engineering integration; retained unchanged for provenance |
| `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.6_A5.docx` | `HISTORICAL_REFERENCE` | Preserved pre-final working report integrating GRU completion, Phase 5B closure and Phase 6A before final-score release; retained unchanged for provenance |
| `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.5.1_A5.docx` | `HISTORICAL_REFERENCE` | TCN-complete/GRU-pending predecessor retained unchanged for provenance; superseded for current status by Phase 5B closure, Phase 6A, Phase 6C and the current v0.9.3 working draft |
| `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.5_A5.docx` | `HISTORICAL_REFERENCE` | Completed-TCN predecessor retained unchanged for provenance |
| `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.4_A5.docx` | `HISTORICAL_REFERENCE` | Pre-TCN predecessor retained unchanged for provenance |
| `paper/Singapore_PM25_IEEE_Report_Draft_v0.3_A5.docx` | `HISTORICAL_REFERENCE` | Valuable technical draft but status sections predate Phase 4B-C completion |
| `Singapore_PM25_IEEE_Report_Draft_v0.3_A5.docx` | `HISTORICAL_REFERENCE` | Same-generation v0.3 technical draft; not current status authority |
| `project_materials/MSc project plan.docx` | `HISTORICAL_REFERENCE` | Early planning provenance |
| `project_materials/新加坡区域PM2.5预测项目方案_最终核查修订版.docx` | `HISTORICAL_REFERENCE` | Earlier Chinese PM2.5 plan |
| `project_materials/新加坡区域PM2.5预测项目方案_最终核查修订版.pdf` | `HISTORICAL_REFERENCE` | PDF counterpart |
| `project_materials/新加坡区域空气质量预测与污染源关联分析系统 - 开题汇报.pptx` | `SUPERSEDED` | Old broad air-quality/source-correlation project identity; preserve only as provenance |

## 6. Library / earlier-chat narrative artefacts

| Artefact | Status | Interpretation |
|---|---|---|
| `Singapore_PM25_Project_Proposal_3000w_A5_v0.1.docx` | `HISTORICAL_REFERENCE` | Early scope stage |
| `Singapore_PM25_Project_Proposal_3000w_A5_v0.2_Scope_Clarified.docx` | `HISTORICAL_REFERENCE` | Important regression/trend/scope clarification, but title/roadmap superseded |
| `Singapore_PM25_Short_Horizon_Project_Proposal_v4.0_IoT_Integrated_A5.docx` | `HISTORICAL_REFERENCE` | Strong IoT-integrated narrative baseline; its Phase 5A->holdout roadmap and fixed ESP32 emphasis are superseded by v2.1 |
| `Singapore_PM25_IEEE_Report_Draft_v0.1.docx` | `HISTORICAL_REFERENCE` | Early technical report |
| `Singapore_PM25_IEEE_Report_Draft_v0.1.1.docx` | `HISTORICAL_REFERENCE` | Early report; later phases shown pending |
| `Singapore_PM25_IEEE_Report_Draft_v0.3_A5.docx` | `HISTORICAL_REFERENCE` | Strong development evidence narrative; Phase 4B-C status superseded |
| `Singapore_PM25_Research_Project_Presentation_10min_v0.1.pptx` | `HISTORICAL_REFERENCE` | Presentation structure/figures may be reusable after evidence check |
| `新加坡区域 PM2.5 短时浓度预测与 IoT 部署原型整合报告` | `HISTORICAL_REFERENCE` | D0 reasoning source; server/display recommendation extended by Edge-AI plan |
| old "Singapore Regional Air Quality Prediction..." proposals | `SUPERSEDED` | Legacy project identity only |

## 7. Q&A recovery status

The recovered `QandA.zip` contains one file, `QandA.docx`, with a file size of **0 bytes**.

Status: `ARCHIVE_ONLY / EMPTY_PLACEHOLDER`

No substantive Q&A text is recoverable from this backup, so it must not be cited as evidence. Supervisor-facing clarifications about regression vs classification, official observation vs forecast, and leakage are instead supported by the later scope-clarified proposals and current governance files.

If a non-empty copy is discovered later, add it as a separate historical reference and do not silently replace this recovery record.

## 8. External governance

| Artefact | Status | Use |
|---|---|---|
| `MSc Project-CS7P01SR-Module Handbook (JUNE 2026 TERM)` | `EXTERNAL_GOVERNANCE` | Final module assessment requirements; overrides provisional repo summaries on summative format/word count |
| Current Canvas/official assessment brief if later supplied | `EXTERNAL_GOVERNANCE` | Highest authority for submission deadline, exact format and assessment instructions |

## 9. Preservation rules

- Do not delete superseded artefacts solely because they use an old title.
- Do not rename frozen experiment identifiers.
- Do not edit historical reports to make their old status tables look current.
- Create versioned successors for new Proposal/Report/PPT outputs.
- Every new human-facing draft must be generated against current Tier 0 and Tier 1 evidence.
