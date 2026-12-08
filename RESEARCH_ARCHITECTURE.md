# Research Architecture v2.1

## Advanced AI, Vision, Deep Learning and Edge-AI Integration

### Document control

| Field | Value |
|---|---|
| Project | **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore** |
| Subtitle | **Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features** |
| Architecture version | `v2.1` |
| Status | Active planning architecture; Phase 6 scientific evaluation complete and immutable; Phase 7C operational refit and Phase 7D local demo/MQTT closure complete; no scientific rerun or post-score tuning authorised |
| Primary task | Supervised machine learning / time-series regression |
| Primary target | Future regional PM2.5 concentration in µg/m³ |
| Horizons | 1h, 3h and 6h |
| Regions | North, South, East, West and Central |
| Final holdout | Accessed once under the frozen Phase 6A protocol; scientific evaluation complete; prior byte-level incident retained as historical provenance |

Trend remains a derived interpretation of continuous forecasts, not the primary
classification target. This migration extends the research plan without
renaming the project, changing its scientific target or superseding completed
development evidence.

## 1. Frozen foundation and change boundary

The following completed evidence remains frozen historical development evidence:

- Phase 2 leakage-safe chronological design and horizon-aware purge;
- Phase 3 / 3.1 PM2.5 XGBoost modelling and matched baselines;
- Phase 3.3B-1 weather QC and leakage-safe feature engineering;
- Phase 3.3B-2 weather model comparison;
- Phase 3.3B-2A incremental wind availability-control diagnostic;
- Phase 4 SHAP and regional stability analysis;
- Phase 4B failure and residual uncertainty analysis; and
- Phase 4B-C credibility, bootstrap and high-PM2.5 evaluation correction.

`FG0_PM25`, `FG_WIND`, Scenario B, `LATENCY_T_MINUS_2`, all hashes, manifests,
model results and historical development metrics retain their original meanings
and identifiers. XGBoost `FG0_PM25` and `FG_WIND` are not obsolete. Together
with the matched persistence baseline, they form **Model A — Classical
Leakage-Safe Reference**. Every future candidate must be compared with this
reference under matched rows, horizons, folds and issue-time information.

Architecture v2.1 authorises planning and documentation only. It does not
authorise Phase 5A, Phase V0, model training, imagery acquisition, edge
implementation or final-holdout access.

## 2. Four-layer research architecture

### Layer 1 — Data and Evidence

Existing evidence inputs are:

- official regional PM2.5 observations;
- meteorological observations; and
- issue-time availability and provenance metadata.

Candidate future modalities are:

- remote-sensing imagery;
- haze-context imagery; and
- fire or hotspot spatial context.

Candidate modalities are not approved predictive features. Each must pass
**Phase V0 — Visual / Remote-Sensing Context Feasibility Gate** before it may
enter a model. The gate must establish that the modality was genuinely knowable
at the corresponding forecast issue time; retrospective imagery availability
alone is insufficient.

### Layer 2 — Forecasting Models

#### Model A — Classical Leakage-Safe Reference

- matched persistence;
- XGBoost `FG0_PM25`; and
- XGBoost `FG_WIND`.

This is the mandatory scientific reference for all future development
comparisons.

#### Model B — Deep Temporal Forecasting

The two predeclared candidates are:

- Temporal Convolutional Network (TCN): development evaluation complete; and
- Gated Recurrent Unit (GRU): development evaluation complete.

Their purpose is to test whether learned temporal representations outperform
engineered-feature XGBoost under the same issue-time boundary, target rows,
folds, regions and horizons. Transformer architectures are future/stretch
candidates only and are not required.

#### Model C — Vision + Time-Series Multimodal Forecasting

This model family is conditional on `V0 PASS`. A candidate structure is:

```text
issue-time-valid remote-sensing / haze imagery -> visual encoder
historical five-region PM2.5 sequence          -> temporal encoder
weather and availability information           -> auxiliary encoder
                                                   |
                                                   v
                                             fusion module
                                                   |
                                                   v
                                       direct 1h / 3h / 6h forecasts
```

The scientific purpose is to test incremental value for rapid PM2.5 rises,
elevated PM2.5, haze-related conditions and the failure cases already identified
in Phase 4B. Architectural novelty alone is not a reason for inclusion.

#### Model D — Optional Spatiotemporal / Graph Extension

A later study may represent the five regions as graph nodes with geographical
or learned connectivity and wind-conditioned relationships. This is a stretch
model only, not a required MSc deliverable. It is eligible only after the core
strategy remains reproducible and its additional question cannot be answered by
simpler cross-region features.

### Layer 3 — Availability-Aware Decision Layer

**Phase 5D — Availability-Aware Forecast Orchestrator** converts scientific
constraints into a predeclared routing policy. Its first implementation must be
rule-based, knowledge-based, deterministic and auditable. Reinforcement learning
is not required.

The routing state may use only declared evidence such as region, PM2.5
availability, weather availability and QC, visual-data availability, data
freshness, mapping limitations, model-validation eligibility and uncertainty
status. Each route must emit the selected model/version, rejected routes,
reason codes, input freshness and uncertainty status.

Minimum rules include:

```text
IF modality timestamp > issue_time
THEN reject the modality as issue-time invalid.

IF weather QC fails
THEN prohibit every weather-dependent route.

IF visual context is unavailable, stale or V0 is not PASS
THEN use a validated non-visual route.

IF region = North AND observed local wind is unavailable
THEN do not claim a local-wind-supported forecast.

IF auxiliary modalities are unavailable
THEN use the validated PM2.5-only fallback.

IF cached inputs exceed the frozen freshness limit
THEN enter STALE state and do not represent the output as a fresh live forecast.
```

All rules, precedence, fallback behaviour and freshness thresholds must be
frozen before Phase 6. The orchestrator selects only among models already
eligible for the relevant information state; it does not make an unvalidated
model valid.

### Layer 4 — Host and Edge Deployment

Supervisor feedback motivated an **Edge AI Deployment Track** because the
forecasting models may be compact enough for useful offline inference. D3A has
completed host-side feasibility evidence; physical on-device implementation
remains optional and unexecuted. This track does not change the primary
research task.

Two inference modes are defined:

- **SERVER / HOST INFERENCE** — inference on the research host or forecast
  service; and
- **EDGE / ON-DEVICE INFERENCE** — inference on a documented edge platform
  using the same eligible issue-time input state and frozen model artefact.

Three operational states apply to both display and routing:

| State | Input condition | Permitted behaviour |
|---|---|---|
| `ONLINE` | Fresh official inputs are available | Normal eligible inference, with provenance and freshness displayed |
| `OFFLINE EDGE` | Network is temporarily unavailable but a sufficiently fresh, cached, issue-time-valid input state exists | Local inference may continue only for the already supported 1h/3h/6h horizons; show offline/cached status |
| `STALE` | Cached observations exceed the predeclared freshness limit | Warn that inputs are stale; do not present a fresh live forecast |

Offline inference never means unlimited forecasting without observations. No
model may recursively extend beyond the supported horizons or hide input age.

Candidate platforms include a compact Linux SBC or Raspberry Pi-class device,
and a microcontroller-class device only for a model proven to fit its resource
limits. The architecture is not committed to ESP32-only model inference. An
ESP32 may remain a display or lightweight delivery endpoint.

## 3. Planned scientific phases

### Track A — Data Readiness

#### Phase 5A — 2025–2026 Weather Acquisition and QC Gate

Status: `P0/P0.1 COMPLETE; BULK ACQUISITION BLOCKED`.

This separately authorised phase remains necessary before a weather-dependent
strategy can become eligible for final evaluation.

#### Phase V0 — Visual / Remote-Sensing Context Feasibility Gate

Status: `NOT YET STARTED`.

V0 must occur before any visual-model training. It must evaluate and record:

- historical archive availability and development-period overlap;
- temporal resolution, image timestamps, publication/update latency and
  issue-time validity;
- spatial coverage and relevance to Singapore and the surrounding region;
- missing imagery and cloud contamination;
- storage requirements and preprocessing cost;
- reproducibility, licensing and provenance;
- PM2.5 temporal alignment; and
- whether each historical image could genuinely have been known at forecast
  issue time.

The gate has exactly two valid verdicts:

- `V0 PASS` — a predeclared, reproducible, issue-time-valid visual feature route
  is authorised for development-only modelling; or
- `V0 FAIL` — Phase 5C is cancelled for the MSc core and vision is recorded as
  future work.

V0 cannot pass merely because imagery exists retrospectively.

### Track B — Advanced Development

#### Phase 5B — Deep Temporal Baselines

Status: `CLOSED — TCN COMPLETE; GRU COMPLETE; NEITHER REPLACES FG0`.

TCN `tcn_01` and GRU `gru_01` have completed their frozen development
evaluations under the matched PM2.5-only protocol. Both improve on persistence
but underperform XGBoost `FG0_PM25` at 1 h, 3 h and 6 h. Neither meets the
predeclared complexity threshold. TCN and GRU are closed to further tuning,
epochs, configurations and seeds; no additional deep family is planned.

The closed comparison includes matched persistence, XGBoost `FG0_PM25`, TCN
and GRU on the corrected six-fold population. Existing `FG_WIND` remains a
supplementary weather-enhanced reference because it uses an additional
modality. `FG0_PM25` is the Phase 5B PM2.5-only development candidate/default
for Strategy Freeze. No observation after issue time may enter a sequence.

#### Phase 5C — Multimodal Vision Forecasting

Status: `CONDITIONAL / NOT STARTED`; authorised only by `V0 PASS`.

General evaluation must include MAE, RMSE, regional performance and horizon
performance. Failure-focused evaluation must include rapid-rise MAE,
rapid-fall MAE, elevated/high-PM2.5 subsets, fixed high-PM2.5 event behaviour,
tail residual behaviour and uncertainty coverage. Inclusion requires robust
incremental value under matched information boundaries, not merely use of an
advanced architecture.

#### Phase 5D — Availability-Aware Forecast Orchestrator

Status: `SCIENTIFIC POLICY FROZEN; PHASE 7C OPERATIONAL REFIT IMPLEMENTED`.

Phase 7A implements and tests the official-source PM2.5-only live core,
provenance/freshness reporting, stale anchoring and strict FG0 feature/runtime
route. Broader modality routing, third-party fallback, offline/cache recovery
remain downstream. Phase 7B connects the exact Phase 7A path to the existing
Streamlit application with separate replay/live modes, source freshness,
five-region current/forecast views and fail-closed diagnostics. None may change
Phase 6 scientific scoring. Phase 7C switches only live/current inference to
the separately identified post-evaluation pack
`fg0_pm25_deployment_refit_v1`; strict historical replay and the released
scientific artefacts remain unchanged.

#### Phase 5E — Optional Spatiotemporal / GNN Study

Status: `OPTIONAL`.

This study proceeds only if scientific value, time and reproducibility justify
it after required work. It is first to be removed under scope pressure.

### Strategy Freeze

Status: `COMPLETE` under `phase6a_pre_final_strategy_freeze_v1`.

The frozen primary scientific route is pooled direct XGBoost `FG0_PM25` using
the exact 96-feature Scenario B contract and
`xgb_p03_deeper_regularized` configuration for 1 h, 3 h and 6 h. TCN and GRU
do not replace FG0; no additional deep family or post-hoc tuning is authorised.
Weather remains development-stage evidence unless issue-time-valid final-period
provenance is separately resolved before holdout access; unresolved weather
does not block the PM2.5-only route.

The freeze also records:

- official-source-first live input with clearly labelled third-party fallback;
- prominent source timestamp and freshness display;
- no fabricated or forward-filled unseen observations;
- a stale anchored-output policy retained as a downstream operational item;
- descriptive empirical uncertainty without formal guarantee and without
  transferring FG_WIND bands to FG0;
- lightweight caution/risk cues rather than official warning language;
- regional weather findings as interpretation evidence only; and
- separation of the scientific model from any later deployment refit.

Phase 6B1 subsequently reclassifies supervisor acknowledgement of the
PM2.5-only FG0 route as `PREFERRED / DOCUMENTED IF AVAILABLE`, not a
methodological blocker while the supervisor is unavailable, unless an explicit
controlling university rule requires approval. Contact attempts continue. The
stale-live and risk-cue items remain operational, while hardware and Vision
remain optional. This contingency does not change the scientific route or any
element of the frozen Phase 6 protocol.

Protocol `phase6a_fg0_pm25_final_evaluation_v1` was executed exactly once on
2026-09-18. Its immutable release was validated by Phase 6C. No component may
be changed using final-holdout results.

### Phase 6 — Final Science

Status: `COMPLETE — ONE-TIME SCIENTIFIC EVALUATION RELEASED`.

Phase 6 executed the complete frozen strategy once on the final holdout. The
release contains three FG0 horizon models and 131,400 protected prediction rows.
Equal-region macro MAE is 3.6284726664301465, 4.202227215527399 and
4.496690088058716 at 1 h, 3 h and 6 h; matched-persistence MAE skill is
0.12561632277003942, 0.1728382458863813 and 0.20353667658642882. The prior
byte-level procedural access incident remains historical provenance. Score
release cannot trigger tuning, refitting, modality, routing, event-definition
or threshold changes, and no second scientific evaluation is authorised.

## 4. Deployment roadmap

`D0 — IoT Architecture Freeze` remains `COMPLETE`. Current deployment status is:

1. **D1 — Forecast Service + MQTT:** `COMPLETE`
2. **D2 — Historical Replay + Streamlit:** `COMPLETE`
3. **D3A — Edge-Inference Feasibility:** `COMPLETE AS FEASIBILITY EVIDENCE`
4. **D3B — On-Device Model Deployment:** `OPTIONAL / NOT EXECUTED`
5. **D3C — Physical Forecast Terminal:** `OPTIONAL / NOT EXECUTED`
6. **D4 — Online / Offline End-to-End Evaluation:**
   `LOCAL DEMO PATH COMPLETE / PUBLIC HOSTING OPTIONAL / NOT DEPLOYED`

The physical platform is intentionally not frozen. D3A established host-side
runtime/resource feasibility evidence; it did not execute on physical edge
hardware. D3B and D3C remain optional future work and do not block the
authoritative local Streamlit + MQTT demonstration path.

## 5. Edge-AI evaluation protocol

Scientific model evaluation and deployment evaluation remain separate. For each
host/edge candidate, deployment evaluation should measure:

- prediction fidelity versus host inference;
- inference latency;
- model artefact size;
- RAM/memory requirement;
- startup time;
- CPU load where available;
- network independence;
- cached-input handling;
- stale-input handling;
- reconnection behaviour; and
- offline-to-online recovery.

Power consumption is optional if practical. Tests must record platform,
software/runtime versions, precision/quantisation, input fixture checksum,
sample size and warm-up procedure. Forecast MAE/RMSE may not be inferred from
latency, fidelity or delivery measurements.

The explicit design objective is to study **accuracy versus complexity versus
deployability**.

## 6. Model-selection and deployability principle

If a more complex model provides only negligible development-fold improvement
while substantially increasing model size, compute requirements, instability,
missing-modality sensitivity, reproducibility burden or edge-deployment
difficulty, the simpler validated model may be preferred. The numerically lowest
development MAE does not automatically define the preferred system model.

Before comparison, Phase 5B/5C must predeclare what counts as negligible
improvement and how deployment costs are normalised. Any final choice must show
both predictive and deployment evidence rather than collapsing them into an
untraceable score.

## 7. Forward-looking architecture/planning questions

These questions govern Architecture v2.1 planning only. They do not replace or
renumber the dissertation's two proposal-traceable scientific RQs: forecast
accuracy and the incremental value of availability-aware wind. TCN/GRU, Phase
V0 and Phase 7 remain supporting comparison, future-feasibility and engineering
work respectively rather than additional dissertation scientific RQs.

**RQ1.** How accurately can leakage-safe models forecast regional PM2.5
concentrations 1, 3 and 6 hours ahead using only information available at
forecast issue time?

**RQ2.** Do learned temporal representations improve upon the engineered-feature
XGBoost reference under matched information and validation constraints?

**RQ3.** Does issue-time-valid remote-sensing or haze-context information provide
incremental predictive value, particularly during rapid-rise and elevated-PM2.5
conditions?

RQ3 is active only after `V0 PASS`. If V0 fails, it remains a documented future
research question and is not answered in the MSc core.

**RQ4.** Can an availability-aware decision policy reliably route forecasts
across regions and missing-modality conditions while preserving leakage-safe
information boundaries?

## 8. Stop rules

### Stop Rule A — Vision

If V0 fails, cancel Phase 5C for the MSc core and record vision as future work.

### Stop Rule B — Deep Learning

TCN and GRU did not show stable development-fold benefit over `FG0_PM25`.
Retain `FG0_PM25` as the Phase 5B PM2.5-only development candidate and keep
Phase 5B closed without expanding the neural search.

### Stop Rule C — Complexity

If additional complexity is not justified by robust predictive or deployment
benefit, prefer the simpler validated model.

### Stop Rule D — Time / Scope

If scope threatens final scientific validation, reproducibility, the final
dissertation or final-release integrity, cut in this order:

1. optional GNN;
2. multimodal vision; and
3. optional IoT/hardware extras.

Scientific validation must not be cut.

## 9. Current status register

| Item | Status |
|---|---|
| Project identity | `FROZEN` |
| Classical XGBoost development evidence | `COMPLETE` |
| `FG_WIND` | `FROZEN DEVELOPMENT CANDIDATE / REFERENCE` |
| Phase 4B-C | `COMPLETE` |
| IoT Deployment D0 | `COMPLETE` |
| Phase 5A | `P0/P0.1 COMPLETE / ACQUISITION BLOCKED` |
| Phase V0 | `NOT YET STARTED` |
| Phase 5B TCN | `EVALUATED / DEVELOPMENT COMPLETE / DOES NOT MEET COMPLEXITY THRESHOLD` |
| Phase 5B GRU | `EVALUATED / DEVELOPMENT COMPLETE / DOES NOT MEET COMPLEXITY THRESHOLD` |
| Phase 5B learned-temporal comparison | `CLOSED — NEITHER NEURAL CANDIDATE REPLACES FG0` |
| XGBoost `FG0_PM25` | `FROZEN PRIMARY FINAL SCIENTIFIC ROUTE` |
| Strategy Freeze | `COMPLETE — PHASE 6A` |
| Phase 6B1 supervisor-unavailable contingency | `FROZEN — ACKNOWLEDGEMENT PREFERRED / NON-BLOCKING ABSENT AN EXPLICIT UNIVERSITY RULE` |
| Phase 5C | `CONDITIONAL / NOT STARTED` |
| Phase 5D | `SCIENTIFIC POLICY FROZEN / PHASE 7C OPERATIONAL REFIT COMPLETE` |
| Phase 7C deployment refit | `COMPLETE — OPERATIONAL ONLY / NOT SCIENTIFIC EVALUATION` |
| Phase 7D local demo/MQTT closure | `COMPLETE — AUTHORITATIVE LOCAL DEMO PATH` |
| Phase 5E | `OPTIONAL` |
| Phase 6 final protocol | `EXECUTED ONCE / COMPLETE` |
| Phase 6 final holdout | `ACCESSED ONCE UNDER FROZEN PROTOCOL / NO RERUN OR POST-SCORE TUNING` |
| Phase 6C release validation | `COMPLETE / INTEGRITY PASS` |
| D3A / edge feasibility | `COMPLETE AS FEASIBILITY EVIDENCE` |
| Physical edge implementation | `OPTIONAL / NOT EXECUTED` |

## 10. Migration decision table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Preserve Model A as the mandatory reference | Completed leakage-safe XGBoost, baseline, weather and diagnostic phases | Declare XGBoost obsolete | New candidates could be favoured by unmatched inputs | Every future model uses matched information and validation |
| Require V0 before vision | Visual archive availability and issue-time validity are not established | Train first and audit later | Leakage, licensing and irreproducibility | No imagery acquisition or model training without a separate gate |
| Plan TCN and GRU as Phase 5B | They test learned temporal representations with manageable scope | Require a Transformer/model zoo | Compute and dissertation scope | Two focused deep baselines; retain XGBoost if benefit is unstable |
| Use deterministic routing first | Current data-availability constraints are explicit and auditable | Require reinforcement learning | Opaque or poorly supported routing | Freeze rules and fallbacks before final evaluation |
| Separate edge and scientific evaluation | Deployment metrics do not establish forecasting accuracy | Select models on latency or MAE alone | Misleading system claims | Report accuracy, complexity and deployability separately |
| Seal Phase 6 until strategy freeze | Model, routing, modality and fallback choices can all leak final evidence | Evaluate candidates incrementally on holdout | Final-test selection bias | One-time evaluation of the complete frozen strategy |
| Freeze FG0 as the primary final route | Both neural candidates underperform FG0; weather final-period provenance remains unresolved | Extend neural search or require weather | Simpler route omits a small development weather gain | Preserve the completed one-time PM2.5-only release without rerun or post-score tuning |
