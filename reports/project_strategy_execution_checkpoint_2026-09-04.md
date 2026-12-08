# Project Strategy & Execution Checkpoint — 2026-09-04

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Checkpoint purpose:** Resolve three strategic questions after the full-project audit:
1. Whether Raspberry Pi / Edge AI should remain in the plan.
2. Whether future MSc modules can be expected to fill the remaining technical gaps.
3. When the project should move from research/document gates into a visibly running end-to-end system, and whether ThingsBoard is needed.

---

## 1. Decision: Raspberry Pi remains a conditional edge candidate, not a current build requirement

### Decision
**RETAIN, BUT DO NOT COMMIT HARDWARE YET.**

Raspberry Pi-class hardware remains useful because it can support the Architecture v2.1 edge question:

- host vs edge inference;
- local/offline execution;
- model size;
- memory use;
- inference latency;
- startup time;
- stale/cached-input behaviour;
- network independence.

However, it must not become a new project requirement before the forecasting/service pipeline works on the host.

### Correct sequence

```text
Desktop / laptop research pipeline
        ↓
D1 Forecast Service
        ↓
D2 Historical Replay + Streamlit
        ↓
D3A Edge-Inference Feasibility
        ↓
Is the selected model small and portable enough?
        ↓
   YES             NO
    │               │
Raspberry Pi      keep host inference
deployment        + lightweight terminal/display
```

### What not to do now
- do not buy hardware because “IoT needs hardware”;
- do not rewrite the model around Raspberry Pi limitations;
- do not require ESP32 to run the forecasting model;
- do not let hardware block scientific work;
- do not count an edge demo as a replacement for final model evaluation.

### Revisit gate
Only commit to a Raspberry Pi-class device after D3A measures:
- model artefact size;
- peak RAM;
- CPU inference latency;
- cold-start time;
- prediction fidelity versus host;
- offline/cached-input behaviour.

**Status:** `PLANNED / FEASIBILITY FIRST`.

---

## 2. Decision: Future courses can help, but cannot be relied on to “finish the missing parts”

### What the available course evidence supports

The known MSc material includes:

- **CS7050SR Artificial Intelligence** — broad AI foundations such as search, planning, logic, knowledge representation, intelligent applications and autonomous systems.
- **CS7080SR Cloud Computing and Internet of Things** — cloud/IoT architectures, latency, data management, interoperability, security, privacy, reliability and technical trade-offs. One assessment option explicitly discusses learning analytics at the edge.
- **CS7P01SR MSc Project** — expects students to apply course knowledge **and extend it into new areas**, including discovering relevant material from libraries and the Web.

Therefore:

### Likely supported well by existing/taught material
- Cloud/IoT architecture;
- MQTT/service concepts;
- deployment trade-offs;
- latency/reliability/freshness;
- ThingsBoard-style telemetry;
- edge-computing concepts;
- research methodology and evaluation.

### Not guaranteed by the available handbooks
- TCN implementation;
- GRU sequence forecasting;
- multimodal time-series + image fusion;
- satellite/remote-sensing preprocessing;
- model compression / ONNX / TFLite optimisation;
- spatiotemporal GNNs.

These must be treated as **project research/self-learning tasks unless a future module explicitly teaches them**.

### Planning rule
Do not postpone Phase 5B/V0 waiting for a future class to teach them.

If a later course happens to cover Deep Learning, Computer Vision or Edge AI:
- reuse that knowledge;
- update the project design where appropriate;
- do not change the frozen evaluation rules merely to match a class exercise.

**Status:** `COURSES HELP, BUT PROJECT MUST REMAIN SELF-SUFFICIENT`.

---

## 3. Decision: The code is already running scientifically; the missing milestone is a runnable product vertical slice

### Important distinction

The statement “the code has not really started running” is not scientifically accurate anymore.

Already running:
- data/QC code;
- feature engineering;
- XGBoost experiments;
- SHAP;
- failure/uncertainty analysis;
- portability resolver;
- test suite;
- current environment: Python 3.12.10;
- current full test suite: 203 passed.

What has **not** yet been built is a simple system that visibly behaves like:

```text
input at issue time
    ↓
feature preparation
    ↓
forecast model
    ↓
1h / 3h / 6h predictions
    ↓
status / uncertainty / provenance
    ↓
dashboard / MQTT consumer
```

That is the next engineering milestone.

---

## 4. Revised execution strategy: start a bounded runnable vertical slice before advanced-model work becomes too abstract

### Recommendation
After the current documentation checkpoint is committed, start a **development-period-only runnable vertical slice**.

This does not open the final holdout and does not wait for the blocked 2025–2026 weather route.

### Vertical Slice v0

Use:
- development-period data only;
- existing classical model/evidence;
- preferably FG0 as the guaranteed-safe baseline;
- FG_WIND only where the existing development semantics are valid;
- historical replay mode;
- explicit `HISTORICAL REPLAY / DEVELOPMENT DATA` label.

Build:

```text
Replay issue time
      ↓
Forecast runner
      ↓
1h / 3h / 6h outputs
      ↓
JSON/message contract
      ↓
Streamlit
```

### Why this should happen now
It gives the project:
- a visible software artefact;
- an integration test target;
- a stable interface for later XGBoost/TCN/GRU/Vision models;
- a place to expose uncertainty and limitations;
- a foundation for MQTT and later Edge AI;
- a demo path that does not depend on the unresolved weather holdout.

### What it must not do
- no Phase 6 scoring;
- no final model selection;
- no 2025–2026 retrospective weather workaround;
- no claim that replay is live;
- no dependence on Raspberry Pi;
- no advanced-model training as part of the first slice.

---

## 5. ThingsBoard decision

### Decision
**OPTIONAL. DO NOT BUILD IT FIRST.**

The primary research dashboard remains **Streamlit**.

ThingsBoard becomes useful only when the project has an actual telemetry/message stream to monitor.

### Good use of ThingsBoard later

After D1 MQTT/service exists, ThingsBoard can display engineering/operations information such as:

- node online/offline;
- last message time;
- data freshness;
- issue time;
- selected region;
- 1h/3h/6h forecast payloads;
- delivery latency;
- duplicate/retry status;
- `ONLINE / OFFLINE EDGE / STALE`;
- host vs edge source;
- optional device health.

### Bad use of ThingsBoard

Do not use it as:
- the main scientific model-evaluation dashboard;
- a substitute for MAE/RMSE/skill/SHAP evidence;
- a reason to create fake sensor data;
- a replacement for Streamlit;
- a prerequisite before forecasting code works.

### When to add it

```text
D1 Forecast Service / MQTT works
        ↓
D2 Streamlit works
        ↓
Need an IoT telemetry view?
        ↓
YES → add ThingsBoard
NO  → skip it
```

ThingsBoard is an **optional observability layer**, not a research dependency.

---

## 6. Revised near-term roadmap

### Immediate — Archive and commit
- commit full-project audit;
- commit this strategy checkpoint;
- commit/confirm Phase 5A-P0.1 documentation;
- keep final holdout sealed.

### Workstream A — External scientific blocker
In parallel:
- send the NEA/data.gov.sg update-provenance enquiry;
- do not bulk-download 2025–2026 weather yet.

### Workstream B — Runnable software
Start:
**D1-lite / D2-lite Development Replay Vertical Slice**

Target:
- one command launches a replay forecast;
- returns structured forecast payload;
- Streamlit displays the five regions and 1h/3h/6h values;
- clearly labels replay/development status;
- works offline.

### Workstream C — Advanced research
After/alongside the bounded vertical slice:
1. V0 source survey;
2. v2.1 literature refresh;
3. Phase 5B TCN/GRU protocol freeze;
4. Phase 5B training;
5. conditional 5C;
6. 5D routing/fallback;
7. D3A edge feasibility.

### Workstream D — Hardware
Only after D3A:
- decide Raspberry Pi vs host-only + lightweight terminal;
- do not buy/build first and justify later.

### Final
- Strategy Freeze;
- one-time Phase 6 holdout;
- final Streamlit/MQTT/optional ThingsBoard/Edge demo;
- dissertation + viva.

---

## 7. Three-question final answer

### Q1. Should Raspberry Pi remain in the plan?
**Yes, as a conditional Edge-AI candidate. No, it should not be a mandatory current build.**

### Q2. Can future courses finish the missing technical pieces?
**Partly. Cloud/IoT/edge concepts are already supported by CS7080, but the available course evidence does not guarantee TCN/GRU/Vision/multimodal implementation. The project must be able to learn and implement those independently.**

### Q3. When can the project start visibly running, and is ThingsBoard required?
**Now.** The scientific code already runs; the next milestone should be a development-period historical-replay vertical slice using the existing classical model and Streamlit.  
**ThingsBoard is not required now.** Add it only after MQTT/service transport exists and only if an IoT telemetry view adds value.

---

## 8. Frozen strategic decisions from this checkpoint

1. `RASPBERRY_PI = CONDITIONAL_EDGE_CANDIDATE`
2. `HARDWARE_PURCHASE = NOT_AUTHORISED_BY_PLAN_YET`
3. `FUTURE_COURSES = SUPPORTIVE_NOT_DEPENDENCY`
4. `NEXT_VISIBLE_ENGINEERING_MILESTONE = DEVELOPMENT_REPLAY_VERTICAL_SLICE`
5. `STREAMLIT = PRIMARY_RESEARCH_DASHBOARD`
6. `THINGSBOARD = OPTIONAL_IOT_OBSERVABILITY`
7. `PHASE6_HOLDOUT = SEALED`
8. `2025_2026_WEATHER_ACQUISITION = NOT_AUTHORISED`
9. `ADVANCED_MODELS = MUST_BE_COMPARED_UNDER_MATCHED_INFORMATION_BOUNDARIES`
10. `EDGE_AI = FEASIBILITY_FIRST`
