# Project Master State v1.0

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Chinese title:** 新加坡区域 PM2.5 短时浓度预测与趋势解释  
**Canonical subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Consolidation date:** 2026-09-04 (Asia/Singapore)  
**Current-state refresh:** 2026-09-30 (Asia/Singapore)
**Purpose:** Single human-readable current-state summary. This document does not replace frozen experiment artefacts, manifests, hashes, or phase-specific verdicts.

**Current working technical report:**
`Singapore_PM25_Short_Horizon_Forecasting_Report_v0.9.3_A5_Academic.docx`.
It is the local current human dissertation working version, not the final
submitted dissertation. The controlled scholarly revision preserves the
completed scientific programme, Phases 7A-7D engineering evidence, all 19
tables and six figures. Word reports 19 pages and 14,372 words overall
(12,918 in chapters I-XIII). Conventional Harvard author-date styling is
implemented; the institutional variant and counting rule remain pending.
The four cover placeholders remain unresolved by explicit user instruction.
Report `reports/V093_SCHOLARLY_REVISION_INTEGRATION_REPORT.md` records the
checks. v0.9.2 remains the unchanged previous committed baseline. Version
v0.9 is the preserved editorial predecessor; v0.8 is the full-system
pre-editorial reference; v0.7 is the historical final-science
pre-engineering-integration reference. Version v1.0 is
reserved for final submission after the Canvas-dependent requirements are
confirmed. Historical predecessors must not be overwritten.

## 1. Governing principle

The project is a supervised time-series regression study that forecasts future regional PM2.5 concentration in Singapore for North, South, East, West and Central at 1h, 3h and 6h horizons.

Trend labels are derived interpretations of continuous forecasts. High-PM2.5 precision/recall/F1/PR-AUC are secondary event evaluations of regression outputs. The project is not full air-quality forecasting, PSI/AQI forecasting, pollution-source apportionment, causal source identification, or an official public-health warning service.

When this file conflicts with a lower-authority narrative draft, use the authority rules in `DOCUMENT_AUTHORITY_MATRIX.md`.

## 2. Current authoritative architecture

Research Architecture v2.1 is the active forward-looking architecture.

### Layer 1 — Data and evidence
- Official five-region PM2.5 observations.
- Official meteorological observations where issue-time validity can be demonstrated.
- Availability/provenance metadata.
- Candidate future remote-sensing, haze and hotspot context only behind Phase V0.

### Layer 2 — Forecasting models
- **Model A — Classical Leakage-Safe Reference:** matched persistence, XGBoost `FG0_PM25`, XGBoost `FG_WIND`.
- **Model B — Deep Temporal Forecasting:** TCN `tcn_01` and GRU `gru_01`
  development evaluations are complete. Both improve on persistence but
  underperform the matched `FG0_PM25` reference at every horizon and fail the
  predeclared replacement rule. Phase 5B is closed; no neural tuning or new
  family is authorised.
- **Model C — Vision + Time-Series Multimodal Forecasting:** conditional on `V0 PASS`.
- **Model D — Optional Spatiotemporal / Graph Extension:** stretch work only.

### Layer 3 — Availability-aware decision layer
- Phase 6A freezes the scientific route to PM2.5-only `FG0_PM25`; full live
  routing remains downstream. Phase 7A implements the official-source PM2.5
  live/current core, stale anchoring and ForecastResult-compatible output.
  Phase 7B integrates that exact path into the existing Streamlit application
  with explicit historical/live mode separation and fail-closed UI states.
  Phase 7C adds the separately identified post-evaluation operational pack
  `fg0_pm25_deployment_refit_v1` and switches only `LIVE / CURRENT` to it;
  historical replay and the immutable scientific release remain unchanged.
  Phase 7D closes the localhost Streamlit, dual-mode MQTT and reproducible demo
  path without changing any fitted model or scientific evidence.
- No reinforcement learning requirement.
- Live routing must respect region, modality validity, freshness, QC, mapping
  limitations and model eligibility; it cannot alter final scientific scores.

### Layer 4 — Host and edge deployment
- Host/server inference and edge/on-device inference are separate deployment modes.
- Operational states: `ONLINE`, `OFFLINE EDGE`, `STALE`.
- D3A completed host-side edge/runtime feasibility evidence; this is not a
  physical on-device deployment.
- Hardware is not frozen. Raspberry Pi/Linux-SBC-class and sufficiently capable
  microcontroller-class devices remain optional future candidates.

## 3. Frozen data and scientific foundations

### 3.1 PM2.5 target
- Official NEA historical five-region 1-hour PM2.5.
- Coverage: April 2014 through May 2026.
- Raw rows: 106,656.
- Immutable raw SHA-256:
  `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.

### 3.2 Weather development archive
- 40 approved annual files covering 2017–2024.
- Five audited variables: air temperature, relative humidity, rainfall, wind speed, wind direction.
- Total archive size: 40.79 GiB.
- Delivered station readings: 274,052,576.
- Previously audited station IDs: 91.
- Temperature, humidity, wind speed and wind direction are conditionally approved under frozen rules.
- Rainfall is rejected as a predictive feature under the frozen exact-complete-hour rule; it may be evaluation-only only under a separately frozen route.

### 3.3 Frozen information semantics
- Active PM2.5 information setting: **Scenario B**.
- Latest PM2.5 observation available to the primary forecasting model: `y(t-1)`.
- Weather timing: **`LATENCY_T_MINUS_2`**.
- Hour aggregation convention: Asia/Singapore, left-labelled `[H,H+1)`.
- Weather records require a usable issue-time-valid update timestamp under the frozen development route.
- Regional weather aggregation requires at least two valid stations; insufficient support remains missing with explicit controls.
- Station-to-region mapping is a deterministic nearest-centroid approximation, not an official NEA membership map.

## 4. Corrected validation and final-holdout boundary

### Phase 2
The only current Phase 2 split is:

`phase2_chronological_v2_horizon_purged`

The original Phase 2 v1 split/results are superseded for current scientific use.

The corrected design passed 24/24 strict horizon-aware target-boundary checks.

### Final holdout after one-time scientific evaluation
- Issue-time start: `2025-05-31T19:00:00+08:00`
- Last issue time with all 1h/3h/6h targets: `2026-05-31T18:00:00+08:00`
- Status: **SCIENTIFIC EVALUATION COMPLETE — ACCESSED ONCE**
- The frozen Phase 6A protocol was executed once on 2026-09-18 and published
  under `reports/final/phase6a_fg0_pm25_final_evaluation_v1`.
- The prior byte-level procedural access incident remains historical
  provenance. It is not erased or relabelled as zero-byte access.
- No further scientific access, rerun, retuning, refit or result-changing
  mutation is authorised.

## 5. Frozen development evidence

### 5.1 Phase 3 / 3.1 — matched Scenario B PM2.5 reference

Eight-fold Scenario B development comparison:

| Horizon | Persistence MAE | XGBoost MAE | Persistence skill |
|---:|---:|---:|---:|
| 1h | 3.9246 | 3.4929 | 0.1113 |
| 3h | 4.7498 | 4.0193 | 0.1554 |
| 6h | 5.3437 | 4.3384 | 0.1896 |

Interpretation: leakage-safe pooled XGBoost improves on matched persistence under Scenario B. These eight-fold results must not be mixed numerically with the later six-fold 2017–2024 weather-study results.

### 5.2 Phase 3.3B-1 — weather feature gate

Frozen executable groups include:
- `FG0_PM25`
- `FG_FLAGS_ONLY`
- `FG_TEMP_HUMIDITY`
- `FG_WIND`
- `FG_ALL_APPROVED_WEATHER`
- `FG_RAIN_DOC_ONLY`
- `LATENCY_T_MINUS_2`

`FG0_PM25` contains 96 predictors. Its ordered feature-list hash is:

`9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4`

Phase 3.3B-1 feature outputs were reproduced byte-identically across two exhaustive builds.

### 5.3 Phase 3.3B-2 — weather model comparison

Six-fold common-period macro MAE:

| Horizon | `FG0_PM25` | `FG_TEMP_HUMIDITY` | `FG_WIND` | `FG_ALL_APPROVED_WEATHER` |
|---:|---:|---:|---:|---:|
| 1h | 3.5021 | 3.4981 | 3.4756 | 3.4745 |
| 3h | 3.9935 | 3.9862 | 3.9571 | 3.9656 |
| 6h | 4.3175 | 4.3043 | 4.2942 | 4.2922 |

Frozen verdict:

**WEATHER FEATURES PROVIDE ROBUST DEVELOPMENT-FOLD VALUE**

`FG_WIND` is the selected parsimonious development candidate/reference. Its improvement over `FG0_PM25` is small: approximately 0.76%, 0.91% and 0.54% at 1h, 3h and 6h.

### 5.4 Phase 3.3B-2A — measurement versus availability-control diagnostic

`FG0_PLUS_WIND_CONTROLS` macro MAE:
- 1h: 3.506657
- 3h: 3.996432
- 6h: 4.319327

`FG_WIND` minus control MAE:
- 1h: -0.031094
- 3h: -0.039335
- 6h: -0.025115

Frozen verdict:

**WIND MEASUREMENTS PROVIDE INCREMENTAL VALUE BEYOND AVAILABILITY CONTROLS**

The effect remains small, associative and development-fold only.

### 5.5 Phase 4 — SHAP

Frozen verdict:

**SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT**

Global normalized feature-family shares:

| Horizon | Shifted rolling PM2.5 | Cross-region PM2.5 lags | Own-region PM2.5 lags | Calendar |
|---:|---:|---:|---:|---:|
| 1h | 31.41% | 29.04% | 27.19% | 5.38% |
| 3h | 42.17% | 29.75% | 13.49% | 8.42% |
| 6h | 48.74% | 29.44% | 6.93% | 10.58% |

Wind measurements are supplementary. SHAP is model-associated attribution, not causality.

Six-fold observed wind support:
- North: 0%.
- South: about 94.44%.
- East: about 93.88%.
- West: about 95.41%.
- Central: about 95.27% under the primary mapping, but 0% under frozen high-uncertainty-station exclusion.

North forecasts remain possible from PM2.5 history and pooled structure, but no observed local-wind interpretation is allowed. Central interpretation is mapping-dependent.

### 5.6 Phase 4B — failure and uncertainty

Frozen prediction population: 194,400 untouched outer-validation rows.

`FG_WIND` macro MAE:
- 1h: 3.4756
- 3h: 3.9571
- 6h: 4.2942

Aggregate empirical 90% residual-band coverage:
- 1h: 88.86%
- 3h: 88.13%
- 6h: 87.68%

Frozen verdict:

**RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT**

Rapid rises and rare/high PM2.5 conditions are substantially harder than ordinary conditions. Residual bands are transfer-calibrated empirical error summaries, not formal conformal/probabilistic guarantees.

### 5.7 Phase 4B-C — credibility correction

Frozen patch verdict:

**PHASE 4B BOOTSTRAP CORRECTION REQUIRED AND COMPLETED**

The corrected fold-preserving moving-block bootstrap retains negative `FG_WIND - FG0` MAE intervals for every horizon at both 24h and 168h block lengths.

Fixed event definition: `PM2.5 > 55 µg/m³`.

Support is only 90 positive rows out of 64,800 per horizon (0.1389%). `FG_WIND` fixed-55 recall is:
- 1h: 0.3000
- 3h: 0.2222
- 6h: 0.0000

Average-precision / PR-AUC is higher for `FG0_PM25` than `FG_WIND` at every horizon:
- 1h: 0.6291 vs 0.6041
- 3h: 0.5398 vs 0.5200
- 6h: 0.3673 vs 0.3331

Therefore `FG_WIND` must not be presented as a reliable high-pollution warning model.

### 5.8 Phase 5B TCN — learned temporal development comparison

The frozen TCN candidate `tcn_01` completed all 91 authorised fits under
`phase5b_deep_temporal_v1_1_compute_amendment`: 18 epoch-selection fits, 18
full-inner refits, 54 outer refits and one fixed repeat. The released evidence
contains 54 outer cells, 972 metric rows and 54 summary rows; all 364 checkpoint
files remained byte-identical and the repeat maximum difference is 0.0.

Equal-region macro development metrics averaged over six folds and three seeds:

| Horizon | TCN MAE | TCN RMSE | `FG0_PM25` MAE | Persistence MAE |
|---:|---:|---:|---:|---:|
| 1h | 3.743637 | 4.994892 | 3.502104 | 3.972639 |
| 3h | 4.344195 | 5.759804 | 3.993549 | 4.793364 |
| 6h | 4.689419 | 6.197937 | 4.317478 | 5.399151 |

TCN improves on matched persistence but underperforms frozen `FG0_PM25` at all
three horizons, by 6.90%, 8.78% and 8.61% MAE respectively. It therefore does
not meet the predeclared complexity threshold. TCN development evaluation is
closed with no post-hoc tuning. At this TCN-only milestone, `FG0_PM25` remained
the leading PM2.5-only candidate pending the frozen GRU baseline; Section 5.9
records the later completed comparison.

### 5.9 Phase 5B GRU and learned-temporal comparison closure

GRU `gru_01` completed the unchanged 91-fit schedule: 18 epoch-selection fits,
18 full-inner refits, 54 outer refits and one fixed repeat. Ledger status is 91
complete and zero pending, running, interrupted or failed. All 91 checkpoint
manifests and 273 member files pass their identity, size and SHA-256 checks;
the family lock binds the ordered checkpoint set. Outer scores were released
after family lock with `plan_mutated=false`.

Equal-region macro development metrics averaged over six folds and three seeds:

| Horizon | GRU MAE | GRU RMSE | `FG0_PM25` MAE | Persistence MAE |
|---:|---:|---:|---:|---:|
| 1h | 3.777887 | 5.057037 | 3.502104 | 3.972639 |
| 3h | 4.454445 | 5.874567 | 3.993549 | 4.793364 |
| 6h | 4.832043 | 6.344364 | 4.317478 | 5.399151 |

GRU improves on persistence but underperforms FG0 by 7.8748%, 11.5410% and
11.9182% MAE. It records 0/6 seed-mean fold wins and 0/3 positive-gain seeds at
every horizon; RMSE degrades by 8.5221%, 11.4922% and 11.8384%, and all five
regions trigger the predeclared systematic-degradation condition. Integrity and
the fixed repeat (maximum difference 0.0) pass, but the predictive threshold
fails.

TCN and GRU are therefore both `COMPLETE` and neither replaces FG0. Phase 5B is
closed without post-hoc tuning. Phase 5B selected `FG0_PM25` as its PM2.5-only
development candidate/default, and Phase 6A subsequently froze it as the
primary final scientific route. This is not final-holdout performance evidence
or permission to open the holdout.

## 6. Deployment status

### D0 — IoT Architecture Freeze
Status: **COMPLETE**

Frozen principles:
- five virtual regional deployment nodes are logical endpoints, not sensors;
- official environmental observations are not simulated;
- historical replay uses authorised development-period data only;
- Streamlit is the primary research dashboard;
- MQTT/IoT evaluation is separate from forecasting accuracy;
- optional local PM sensing must be labelled `LOCAL SENSING DEMONSTRATION ONLY`.

### Revised deployment roadmap
1. D1 — Forecast Service + MQTT — **COMPLETE**
2. D2 — Historical Replay + Streamlit — **COMPLETE**
3. D3A — Edge-Inference Feasibility — **COMPLETE AS A FEASIBILITY ASSESSMENT**
4. D3B — On-Device Model Deployment — **OPTIONAL / NOT STARTED**
5. D3C — Physical Forecast Terminal — **OPTIONAL / NOT STARTED**
6. D4 — Online / Offline End-to-End Evaluation — **LOCAL DEMO PATH COMPLETE; PUBLIC HOSTING OPTIONAL / NOT DEPLOYED**

The older fixed "ESP32 must run the full model" interpretation is not current. Hardware is selected after D3A. ESP32 may remain a display/lightweight endpoint.

## 7. Research Architecture v2.1 future roadmap

### Track A — Data readiness
- Phase 5A — 2025–2026 Weather Acquisition and QC Gate
- Phase V0 — Visual / Remote-Sensing Context Feasibility Gate

### Track B — Advanced development
- Phase 5B — TCN / GRU deep temporal baselines
- Phase 5C — multimodal Vision forecasting **only if `V0 PASS`**
- Phase 5D — availability-aware deterministic forecast orchestrator
- Phase 5E — optional spatiotemporal/GNN study

### Strategy Freeze
Status: **COMPLETE** under `phase6a_pre_final_strategy_freeze_v1`.

- Final scientific route: PM2.5-only XGBoost `FG0_PM25`.
- Frozen configuration: `xgb_p03_deeper_regularized`, one pooled direct model
  per horizon, exact 96-feature Scenario B contract.
- Weather remains development-stage evidence unless final-period issue-time
  provenance is separately resolved before final evaluation.
- Stale/live, descriptive uncertainty, lightweight risk-cue, regional and
  deployment-refit boundaries are frozen in the Phase 6A report.
- Protocol `phase6a_fg0_pm25_final_evaluation_v1` was executed exactly once and
  its immutable release has been validated by Phase 6C.
- Phase 6B, Phase 6B1 and Phase 6B2 remain historical pre-execution governance
  and readiness provenance. Their one-time execution token has been consumed
  and retired by the persistent lock and immutable release.
- No further scientific holdout access, rerun, retuning, refit, route change or
  result-changing mutation is authorised. Supervisor feedback received after
  release is prospective only and cannot alter the scientific result.

### Phase 6
Status: **COMPLETE — ONE-TIME FINAL SCIENTIFIC EVALUATION RELEASED**.

Equal-region macro final MAE/RMSE is 3.6284726664301465/4.905233572924574 at
1 h, 4.202227215527399/5.600485443527473 at 3 h and
4.496690088058716/5.924236568905668 at 6 h. MAE skill versus matched
persistence is 0.12561632277003942, 0.1728382458863813 and
0.20353667658642882. Exact regional, failure/event and integrity evidence is
in `reports/phase6c_final_holdout_evaluation_summary.md` and the authoritative
release directory.

## 8. Current Phase 5A state after the 2026-09-04 preflight

Architecture v2.1 originally recorded Phase 5A as "NOT YET STARTED". The later, phase-specific preflight now refines that status:

- **Phase 5A-P0 preflight: COMPLETE**
- **Bulk acquisition: BLOCKED**
- **Weather-enhanced final-holdout scoring: NOT EXECUTED / NO LONGER AN
  AUTHORISED SCIENTIFIC ROUTE**
- **Final holdout: SCIENTIFIC EVALUATION COMPLETE — ACCESSED ONCE**

Required acquisition envelope:

`[2025-01-01T00:00:00+08:00, 2026-06-01T00:00:00+08:00)`

Strict final-holdout-only weather observation interval:

`[2025-05-31T16:00:00+08:00, 2026-05-31T16:00:00+08:00)`

Four active blockers:

1. **Scientific/provenance blocker:** the 2025–2026 real-time API response lacks the frozen annual archive's record-level `reading_update_timestamp` / equivalent update provenance required by fail-closed `LATENCY_T_MINUS_2`.
2. **Environment blocker:** no project `.venv`; default Python 3.10.2 is outside the required 3.11–<3.13 range and dependencies are absent.
3. **Portability blocker:** frozen acquisition-manifest `raw_path` entries point to the previous school-PC absolute path and resolve 0/40 on the personal PC; the frozen manifest must not be edited in place.
4. **Storage blocker:** D: has 61.70 GiB free; estimated acquisition/QC peak is 15–20 GiB while policy requires 50 GiB free after completion. Minimum start floor is 70 GiB; 75 GiB is recommended.

Estimated high-volume real-time backfill route: about 125,904 response-body requests over 516 daily partitions. Acquisition is not authorised until provenance and portability are resolved.

## 9. Current scientific status register

| Component | Current status |
|---|---|
| Project identity | `FROZEN` |
| Phase 2 corrected chronology | `COMPLETE / CERTIFIED` |
| Phase 3 / 3.1 Scenario B XGBoost evidence | `COMPLETE` |
| Phase 3.3B-1 weather feature gate | `COMPLETE` |
| Phase 3.3B-2 weather comparison | `COMPLETE` |
| Phase 3.3B-2A wind-control diagnostic | `COMPLETE` |
| Phase 4 SHAP | `COMPLETE` |
| Phase 4B failure/uncertainty | `COMPLETE` |
| Phase 4B-C credibility patch | `COMPLETE` |
| `FG_WIND` | `FROZEN DEVELOPMENT CANDIDATE / MODEL A REFERENCE` |
| IoT Deployment D0 | `COMPLETE` |
| Research Architecture v2.1 | `FROZEN PLANNING ARCHITECTURE` |
| Phase 5A-P0 | `COMPLETE` |
| Phase 5A acquisition | `BLOCKED` |
| Phase V0 | `NOT STARTED` |
| Phase 5B protocol | `COMPLETE` |
| Phase 5B P1 implementation validation | `COMPLETE` |
| Phase 5B P1.5 compute adjudication | `COMPLETE` |
| Phase 5B TCN scientific training | `COMPLETE — 91/91 FITS` |
| Phase 5B TCN aggregation | `COMPLETE — 54 OUTER CELLS VALIDATED` |
| Phase 5B GRU scientific training | `COMPLETE — 91/91 FITS` |
| Phase 5B GRU aggregation | `COMPLETE — 54 OUTER CELLS VALIDATED` |
| Phase 5B learned-temporal comparison | `CLOSED — NEITHER TCN NOR GRU REPLACES FG0` |
| Phase 5B PM2.5-only development candidate | `FG0_PM25` |
| Phase 6A Strategy Freeze | `COMPLETE` |
| Phase 6B final-holdout execution preflight | `HISTORICAL PRE-EXECUTION EVIDENCE` |
| Phase 6B1 supervisor-unavailable contingency | `FROZEN — ACKNOWLEDGEMENT PREFERRED / NON-BLOCKING ABSENT AN EXPLICIT UNIVERSITY RULE` |
| Phase 6B2 amendment-aware preflight | `COMPLETE / EXECUTION TOKEN CONSUMED` |
| Complete-strategy selection | `FROZEN — PM2.5-ONLY FG0_PM25` |
| Weather-enhanced final route | `PROVENANCE-BLOCKED` |
| PM2.5-only final route | `FROZEN — FG0_PM25 / xgb_p03_deeper_regularized` |
| Phase 5C | `CONDITIONAL / NOT STARTED` |
| Phase 5D | `SCIENTIFIC POLICY FROZEN / PHASE 7C OPERATIONAL REFIT COMPLETE` |
| Phase 7A live PM2.5 runtime | `COMPLETE` |
| Phase 7B Streamlit live/current integration | `COMPLETE` |
| Phase 7C FG0 operational deployment refit | `COMPLETE — DEPLOYMENT ONLY / DISTINCT FROM SCIENTIFIC MODEL` |
| Phase 7D demo and deployment closure | `COMPLETE — LOCAL DEMO / MQTT / RUNBOOK` |
| Phase 5E | `OPTIONAL` |
| D3A / edge feasibility | `COMPLETE AS FEASIBILITY EVIDENCE` |
| Physical edge implementation | `OPTIONAL / NOT EXECUTED` |
| Phase 6 protocol | `EXECUTED ONCE / SCIENTIFIC EVALUATION COMPLETE` |
| Phase 6 final holdout | `ACCESSED ONCE UNDER FROZEN PROTOCOL / NO RERUN OR POST-SCORE TUNING` |
| Phase 6C release validation | `COMPLETE / RELEASE INTEGRITY PASS` |

## 10. Stop rules

- If V0 fails, cancel Phase 5C for the MSc core.
- TCN and GRU did not show stable development-fold benefit; retain XGBoost
  `FG0_PM25` as the Phase 5B PM2.5-only development candidate.
- If complexity is not justified by robust predictive/deployment benefit, prefer the simpler validated model.
- Under time pressure cut, in order: optional GNN, multimodal Vision, optional IoT/hardware extras.
- Never cut scientific validation, reproducibility, dissertation completion or final-holdout integrity.

## 11. Explicit no-go actions

Do not:
- rerun, rescore or reopen the final holdout for scientific evaluation;
- retune, refit or alter the frozen model, protocol, features, thresholds,
  event definitions, routing or released score in response to final results;
- use later observations as historical predictors;
- silently replace missing record-level update provenance with retrieval time;
- retune models on final-holdout results;
- claim North has local observed-wind support;
- claim Central weather interpretation is mapping-independent;
- describe SHAP as causal pollution-source attribution;
- describe empirical residual bands as guaranteed prediction intervals;
- describe fixed-55 event performance as an operational warning system;
- describe virtual regional nodes as sensors;
- let deployment metrics substitute for scientific forecast accuracy.

## 12. Immediate next work

Phase 6A Strategy Freeze, the Phase 6B1 contingency, Phase 6B2 execution gate,
the one-time Phase 6 scientific evaluation and Phase 6C release validation are
complete. Report v0.9.3 is the local current human dissertation working version.
The controlled scholarly revision has passed document, citation, frozen-result
consistency and layout checks; v0.9.2 remains the unchanged previous committed
baseline. No optional G4 cuts or new scientific execution occurred. Official
institutional formatting and word-count compliance remain pending. Report v0.9 is the
unchanged historical editorial predecessor. Report v0.8 is the
unchanged historical full-system pre-editorial reference, and v0.7 is the
unchanged historical final-science reference from before engineering
integration. Version v1.0 remains reserved until student/supervisor details,
the official Canvas template and word-limit interpretation, the submission date
and the remaining video/viva deliverables are confirmed.
No additional TCN/GRU tuning or deep family is authorised. Vision remains
optional and inactive behind Phase V0. The Phase 7A official-source PM2.5 live
runtime and Phase 7B Streamlit integration are complete. Phase 7C has switched
`LIVE / CURRENT` to `fg0_pm25_deployment_refit_v1`, trained after scientific
evaluation on the maximum legitimate labelled PM2.5 history. Historical replay
continues to use `strict_replay_fg0_fold06_model_pack_v1`. Phase 7D has closed
the stable local Streamlit, dual-mode MQTT and demo-runbook path; this local path
is the authoritative demonstration route. Public on-demand hosting remains
optional and is not deployed. Broader routing/fallback and optional edge or
physical-terminal work remain separately authorised downstream work and cannot
alter final scientific claims. Dissertation and demo-video preparation may now
proceed from the frozen scientific evidence and Phase 7D local demonstration.

The unresolved 2025–2026 weather provenance blocks the weather-enhanced final
route; it does not block the frozen PM2.5-only final route. Any
regional weather deployment policy remains exploratory and optional,
not a graduation or final-evaluation prerequisite.

Do not run or rerun TCN/GRU, begin bulk weather acquisition, imagery download,
routing implementation, edge deployment, repeat scientific FG0 fitting, rerun
Phase 6 or perform another deployment refit without exact new authorisation.
Supervisor feedback received later is prospective only and cannot change the
released score. The stale-live rule and risk-cue depth are live/demo-only;
edge/hardware continuation and Vision are optional and non-blocking.
