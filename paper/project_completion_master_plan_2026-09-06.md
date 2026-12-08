# MSc Project Completion Master Plan
**Project:** Singapore Regional PM2.5 Forecasting  
**Degree:** MSc Artificial Intelligence  
**Date:** 2026-09-06  
**Status:** Strategic scope aligned; execution plan ready

---

## 1. Final objective

Complete a graduation-safe MSc Artificial Intelligence project centred on:

**Singapore five-region short-horizon PM2.5 forecasting**

Primary outputs:
- 1 h / 3 h / 6 h regional PM2.5 forecasts;
- rigorous issue-time-safe evaluation;
- fair classical-versus-deep temporal model comparison;
- evidence-first final model selection;
- uncertainty/failure communication;
- lightweight warning cues;
- current/live forecasting;
- stable local Web application;
- on-demand public Web showcase;
- final report, code/tests, demo video and viva preparation.

Graduation safety is the first priority. Higher marks are desirable only after the completion path is secure.

---

## 2. Frozen scope rules

### Core
Must remain forecasting-first.

### Final-model rule
- XGBoost is allowed to remain the final model.
- TCN/GRU may replace it only if improvement is clear, stable and reproducible.
- Default complexity threshold: roughly >=1% MAE improvement at every horizon plus fold/seed/regional stability.

### Weather
- Development weather evidence is valuable.
- Unresolved 2025-2026 weather provenance must not block completion.
- Final scientific holdout may be PM2.5-only.

### Live mode
- Current/live forecasting is a target.
- Official Singapore sources are preferred.
- Explicitly labelled third-party fallback is acceptable.
- Stale data may still produce forecasts, but the UI must prominently show STALE status and the exact source timestamp.
- Live API data are inputs; the project contribution is the forecasting transformation, not raw API display.

### Warning
- Lightweight rise-risk / high-value cues only.
- No full warning-system optimisation is required.

### Optional bonuses
Not required for project success:
- Vision / multimodal
- Raspberry Pi real-device deployment
- ThingsBoard
- native mobile app
- full complex alerting system

### Product
- Web first.
- Stable local version + on-demand public showcase.
- Academic rigour takes priority over UI polish.

### Scope freeze
- Late September 2026: final major supervisor scope gate.
- Early October 2026: final narrow adjustment window.
- After that: no new major model family, data source, platform or research question without a serious reason.

---

## 3. Current completed evidence

### Scientific / modelling
- official historical PM2.5 lineage;
- chronological split and Scenario B;
- matched persistence baseline;
- XGBoost FG0;
- weather feature groups and FG_WIND development evidence;
- wind-control diagnostic;
- SHAP;
- failure analysis;
- empirical uncertainty;
- event credibility patch / PR-AUC;
- strict replay FG0 reconstruction.

### Runtime / system
- CLI;
- JSON ForecastResult contract;
- Streamlit strict historical replay;
- MQTT publisher;
- Mosquitto real broker round-trip;
- subscriber;
- D3A edge-inference feasibility.

### Deep-learning preparation
- Phase 5B protocol frozen;
- Phase 5B-P1 neural implementation validation currently running.

---

## 4. Overall audit verdict

**No known earlier work needs to be discarded or fundamentally redone.**

The existing project already has a strong MSc-level research spine:
- real environmental problem;
- non-trivial forecasting task;
- leakage/availability methodology;
- matched baselines;
- model comparison;
- explainability;
- failure analysis;
- uncertainty;
- reproducibility;
- runnable system.

The main risk is not that the project is too weak. The main risks are:
1. uncontrolled scope growth;
2. leaving final model selection unresolved;
3. leaving live/current mode too late;
4. postponing final holdout/report/demo integration;
5. adding complexity that cannot be justified by stable performance.

---

## 5. Work still required

### MUST complete

#### A. Finish Phase 5B-P1
Need final P1 verdict and evidence:
- TCN smoke;
- GRU smoke;
- CUDA/runtime validation;
- determinism;
- timing;
- RAM/VRAM;
- no holdout access.

#### B. Bounded deep-model comparison
Proceed only after P1 passes.
Recommended staged route:
1. TCN pilot
2. bounded TCN comparison
3. GRU comparison only to the frozen budget needed for a fair MSc comparison
4. stop if deep models do not justify complexity

Do not expand to Transformer merely to force a win.

#### C. Freeze final development model/strategy
Choose the final candidate using:
- MAE primary;
- RMSE secondary;
- persistence-relative skill;
- fold/seed/regional stability;
- model size/runtime;
- deployment complexity.

#### D. Implement current/live data path
Need:
- current PM2.5 source adapter;
- source provenance;
- issue-time/freshness checks;
- STALE handling;
- safe fallback;
- current ForecastRequest generation;
- same forecasting runtime as replay mode.

#### E. Lightweight warning layer
Need only:
- rise-risk / elevated-value cue;
- source/freshness status;
- limitation messaging;
- no claim of official warning authority.

#### F. Final Web product
Need:
- research replay mode;
- live/current mode;
- five-region presentation;
- 1h/3h/6h;
- trend;
- warning cues;
- source/freshness;
- limitations;
- local stable path;
- public on-demand path.

#### G. Final scientific freeze and holdout
Before any final holdout:
- freeze final model;
- freeze thresholds/policy;
- freeze live/product science boundary;
- freeze selected PM2.5-only route if weather remains unresolved.

Then perform the one-time final holdout evaluation.

#### H. Final submission package
Need:
- dissertation/report;
- final source code;
- tests/evidence;
- reproducibility notes;
- demo video;
- presentation/viva material;
- known-limitations section;
- final supervisor-alignment record.

---

## 6. SHOULD complete

High-value but not graduation blockers:
- supervisor scope-alignment Word document;
- concise current architecture diagram;
- model-comparison summary table;
- live-source provenance table;
- demo script;
- focused viva Q&A pack;
- final product polish pass.

---

## 7. DEFER / CUT unless later justified

- Vision / multimodal
- Raspberry Pi purchase
- ThingsBoard
- native phone app
- full warning classifier
- 24/7 public hosting
- additional deep model families
- new major external data sources

---

## 8. Expected runtime feasibility

Current evidence strongly supports practical runtime feasibility:

- strict replay CLI works;
- Streamlit works;
- MQTT real broker round-trip works;
- model pack is small;
- native XGBoost inference is very fast;
- host RAM is moderate;
- near-real-time hourly forecasting is operationally easy on the current PC.

Therefore current/live forecasting is expected to be feasible once the current-data adapter and freshness logic are implemented.

The largest uncertainty is not inference speed; it is data-source/provenance handling and final-model integration.

---

## 9. September–December execution schedule

### Now -> late September
- finish 5B-P1;
- run bounded TCN/GRU work;
- identify likely final model;
- design live/current adapter;
- prepare supervisor scope-alignment document;
- preserve stable XGBoost demo.

### Late September supervisor gate
Show:
- old scope vs current scope;
- completed evidence;
- deep-model status;
- live/current plan;
- PM2.5-only weather fallback;
- warning scope;
- edge/offline status;
- explicit optional items.

Ask for confirmation, not permission to restart the project.

### Early October
- apply only narrow supervisor-driven corrections;
- freeze major scope;
- finish final development comparison;
- freeze strategy/model.

### October–November
- current/live mode;
- warning cues;
- final Web integration;
- one-time final holdout;
- result interpretation;
- report drafting;
- public on-demand deployment.

### December
- final report polish;
- demo video;
- reproducibility check;
- viva/presentation package;
- submission packaging;
- no new major features.

---

## 10. Immediate next action

Do not start a new major branch while Phase 5B-P1 is still running.

When P1 completes:
1. capture its exact verdict;
2. review modified/new files;
3. verify holdout boundary;
4. decide whether to authorise the TCN pilot;
5. preserve the current stable XGBoost/Streamlit/MQTT path.

The next technical task should be chosen from P1 evidence, not from ambition.

---

## 11. Graduation-sufficiency judgment

Based on the work already completed, the project appears to have a **credible graduation-safe path even if every optional bonus is cut**.

The project does not depend on:
- Vision;
- Raspberry Pi;
- ThingsBoard;
- a native mobile app;
- a full alerting system;
- weather-enhanced final holdout.

The remaining priority is to close the core cleanly rather than broaden it further.
