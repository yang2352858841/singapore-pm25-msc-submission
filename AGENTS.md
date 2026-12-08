# Mandatory project naming rule

The authoritative project identity is defined in PROJECT_IDENTITY.md.

All new human-facing outputs must use the canonical project title and terminology from that file:

- **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**
- **Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**
- **新加坡区域 PM2.5 短时浓度预测与趋势解释**

Do not use legacy titles such as:
- Singapore Regional Air Quality Forecasting
- Singapore Regional PM2.5 Forecasting and Pollution-Related Factor Interpretation System
- Pollution Source Identification System

The primary task is time-series regression of future regional PM2.5 concentration.
Trend labels are derived interpretations, not the primary ML target.

Do not rename frozen experiment identifiers, feature-group names, manifests, hashes, or historical phase artefacts solely for presentation consistency.

# Mandatory governance read order

After reading this file completely, every substantial task must read the
current governance and evidence chain in this order before acting:

1. `PROJECT_IDENTITY.md`
2. `PROJECT_MASTER_STATE.md`
3. `RESEARCH_ARCHITECTURE.md`
4. `DOCUMENT_AUTHORITY_MATRIX.md`
5. `DOCUMENT_REGISTER.md`
6. `DECISIONS.md`
7. `KNOWN_LIMITATIONS.md`
8. `PROGRESS.md`
9. `DEPLOYMENT_SCOPE.md` when deployment is relevant
10. the latest phase-specific report or verdict relevant to the task

Read the machine-readable tables and manifests required for exact scientific
numbers after this chain. Current governance controls current scope and status;
frozen phase evidence controls scientific facts and numbers. Do not remove or
rewrite frozen provenance merely to make historical material appear current.

# AGENTS.md — Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

## 0. Purpose of this file

This file is the authoritative project instruction set for Codex. Read it completely before doing any work. Treat it as the default specification for research, coding, experiments, documentation, testing, and deliverables.

The user is completing an MSc Artificial Intelligence project under module `CS7P01SR`. The project must be a real, reproducible AI artefact supported by rigorous research and evaluation. It is **not** a literature-only essay and **not** a simple API dashboard.

Work autonomously when the requirement is clear. Do not repeatedly ask for confirmation. When information is uncertain, research it, record the evidence, make the safest defensible choice, and document the decision.

---

## 1. Project identity and scope

### Canonical project title

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**
**新加坡区域 PM2.5 短时浓度预测与趋势解释**

### Canonical subtitle

**Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**

Use the canonical identity in all new human-facing material. Preserve older titles only inside frozen historical artefacts or explicit terminology-audit records.

### Core scope statement

Build a local, reproducible AI prototype that:

1. forecasts Singapore five-region **1-hour PM2.5 concentration** for **1-, 3-, and 6-hour horizons**;
2. uses official historical observations for model development;
3. uses current public APIs only as an optional latest-observation/demo input;
4. compares strong naive baselines with XGBoost;
5. evaluates forecasts with leakage-safe time-series validation;
6. supports trend interpretation and model-associated feature analysis with SHAP and feature-group ablation;
7. presents forecasts, evidence, uncertainty/error information, freshness, and limitations in a local Streamlit dashboard.

### Explicit non-claims

The system is:

- not an official NEA forecast;
- not a medical or public-health decision system;
- not a production national alert service;
- not a causal pollution-source apportionment system;
- not evidence of emissions mass, source shares, or causality;
- not an API-forwarding wrapper.

Use the wording **trend interpretation**, **model-associated feature contribution**, **predictive association**, and **scenario sensitivity**. Do not claim that SHAP identifies true pollution sources.

---

## 2. Course-oriented outcomes

The project should produce a complete research-and-engineering loop:

`research -> data acquisition -> data audit -> feature engineering -> baselines -> XGBoost -> rolling-origin evaluation -> ablation/SHAP -> dashboard -> reproducible repository -> report/video/dissertation support`

Expected course artefacts currently include:

- a working AI prototype;
- a reproducible GitHub repository;
- a 2,500-word IEEE-style case report;
- a 10-minute demonstration video;
- a longer final dissertation and viva materials.

These repository assessment-format notes, including the 2,500-word IEEE-style
case report, are provisional and may describe a separate or interim artefact.
The current official MSc Project handbook and Canvas assessment brief control
the final summative requirements. The June 2026 handbook records an up-to-15,000-word
major report, an artefact and a compulsory viva. Do not invent a submission
deadline or an additional Canvas requirement that is not documented.

---

## 3. Research questions

### Authoritative dissertation research questions

The dissertation retains exactly the two proposal-traceable scientific
research questions below. Research Architecture v2.1 did not amend or replace
them.

**RQ1.** How accurately can regional PM2.5 concentrations in Singapore be
forecast 1, 3 and 6 hours ahead using only information available at forecast
issue time?

**RQ2.** Does availability-aware wind information provide incremental
predictive value beyond the PM2.5-history forecasting backbone?

RQ1 is answered by the completed one-time final scientific evaluation. RQ2 is
partially answered by the matched development-stage weather experiments;
final-period weather update provenance remains unresolved and no
weather-enhanced final evaluation was performed.

### Completed/core-foundation analytical questions

The following three questions are the completed XGBoost-era/core-foundation
analytical questions. Retain them as historical context for the completed
classical programme; they are not the authoritative dissertation RQs.

**RQ1. Forecasting performance**  
Does a leakage-safe XGBoost model improve 1-, 3-, and 6-hour regional PM2.5 forecasts over persistence and seasonal-naive baselines?

**RQ2. Feature-group value**  
Do meteorological observations and cross-region PM2.5 lags provide measurable predictive value beyond own-region PM2.5 history?

**RQ3. Interpretation robustness**  
Are SHAP rankings and feature-group effects sufficiently stable across time folds, regions, horizons, and selected conditions to support cautious model-level interpretation?

The Streamlit dashboard is an artefact objective, not necessarily a separate research question.

### Forward-looking architecture/planning questions

The four questions in `RESEARCH_ARCHITECTURE.md` v2.1 govern forward planning
only. They do not replace, renumber or expand the two dissertation RQs:

1. How accurately can leakage-safe models forecast regional PM2.5 concentrations
   1, 3 and 6 hours ahead using only information available at forecast issue time?
2. Do learned temporal representations improve upon the engineered-feature
   XGBoost reference under matched information and validation constraints?
3. Does issue-time-valid remote-sensing or haze-context information provide
   incremental predictive value, particularly during rapid-rise and
   elevated-PM2.5 conditions?
4. Can an availability-aware decision policy reliably route forecasts across
   regions and missing-modality conditions while preserving leakage-safe
   information boundaries?

TCN/GRU are completed supporting model-comparison evidence, Phase V0 remains an
unexecuted future feasibility gate, and Phase 7 is supporting engineering/demo
work. None is an additional dissertation scientific RQ. The planning question
about visual context becomes eligible only after `V0 PASS`; otherwise it
remains future work. `RESEARCH_ARCHITECTURE.md` controls the wording and scope
of these planning questions, while the two proposal-traceable questions above
control dissertation RQ traceability.

---

## 4. Mandatory research phase before major implementation

Before building the final pipeline, create the following research outputs:

1. `docs/research_landscape.md`
2. `docs/data_source_audit.md`
3. `docs/methodology_decisions.md`
4. `docs/reference_library.bib`
5. `docs/research_gap_and_contribution.md`

### 4.1 Research standards

Research must use current, verifiable sources. Prefer this order:

1. Singapore government and official data portals;
2. NEA, data.gov.sg, LTA, SingStat, and other primary government sources;
3. official dataset documentation and API specifications;
4. peer-reviewed journal or conference papers;
5. official software documentation for libraries and methods.

For technical claims, prefer primary papers or official documentation. Do not rely on blogs when a primary source is available.

For every source, record:

- title;
- author/organisation;
- publication or update date;
- URL/DOI;
- access date;
- exact claim supported;
- whether it is a primary source;
- any licence, access, or reproducibility constraint.

Use IEEE-style numbered citations in research/report outputs. Do not fabricate references, DOIs, dataset coverage, endpoints, or performance values.

### 4.2 Literature review topics

Research and summarise:

- Singapore air-quality reporting and the distinction between 1-hour PM2.5 and 24-hour PSI;
- short-horizon PM2.5 forecasting;
- persistence and seasonal-naive baselines;
- statistical time-series models such as SARIMA/SARIMAX;
- gradient-boosted tree forecasting, especially XGBoost;
- direct multi-horizon forecasting versus recursive forecasting;
- time-series validation and leakage prevention;
- multi-station or multi-region environmental forecasting;
- interpretable ML for environmental time series;
- SHAP limitations under correlated features;
- feature-group ablation and explanation stability;
- empirical, quantile, or conformal prediction intervals;
- rare elevated-pollution event evaluation;
- transparent communication of uncertainty and official-source disclaimers.

### 4.3 Research output format

Each research document must separate:

- verified facts;
- evidence-backed recommendations;
- assumptions;
- unresolved questions;
- implementation consequences.

End each document with a compact decision table:

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|

---

## 5. Data and API boundary — non-negotiable

### 5.1 Historical data route

Historical official datasets are used for model training, validation, and final evaluation.

The core target should be official historical **five-region 1-hour PM2.5 observations** for:

- North;
- South;
- East;
- West;
- Central.

Historical weather observations may include:

- temperature;
- relative humidity;
- rainfall;
- wind speed;
- wind direction.

Use the phrase **publicly released station-level observations**, not **raw sensor signals**, unless official documentation explicitly confirms raw unprocessed sensor data.

### 5.2 Current API route

Current public APIs may be used only for:

- optional latest-observation refresh;
- data freshness display;
- demo context;
- comparison with the latest observed value after the forecast is issued.

Never pass an API observation through as the project prediction. The dashboard must visually separate:

- latest official observation;
- project-generated forecast;
- forecast issue time;
- target time/horizon;
- model version;
- data freshness.

### 5.3 External/proxy data

Treat the following as optional or stretch work unless historical alignment is proven:

- LTA Traffic Speed Bands;
- ERA5;
- Sentinel-5P;
- OpenAQ;
- industrial-location proxies;
- external haze or fire products.

Do not include current-only traffic data as a core historical predictor. Include it only if a sufficiently long, timestamped, legally usable archive is available and aligned to the modelling period.

### 5.4 Source audit requirement

Before coding each connector, verify and document:

- official dataset/endpoint name;
- current access method;
- authentication requirements;
- schema;
- time zone;
- units;
- spatial structure;
- temporal resolution;
- historical coverage;
- update latency;
- missingness;
- revision policy;
- licence/terms;
- availability at forecast issue time.

Never hardcode an endpoint, threshold, field name, or band boundary until it has been verified against current official documentation. Put verified values in configuration files, not scattered through code.

---

## 6. Target definition and modelling table

### 6.1 Primary target

The single primary target is:

`regional 1-hour PM2.5 concentration in µg/m³`

Forecast horizons:

- `h = 1 hour`;
- `h = 3 hours`;
- `h = 6 hours`.

For every modelling row, store at least:

- `issue_time`;
- `target_time`;
- `region`;
- `horizon_hours`;
- `target_pm25_ugm3`;
- `feature_version`;
- `split_id`;
- `model_version`;
- source freshness fields.

### 6.2 PSI boundary

24-hour PSI may be displayed only as contextual official information or studied as a clearly separated secondary experiment. Do not mix PSI values, categories, targets, or evaluation metrics into the core PM2.5 regression pipeline.

### 6.3 Pooled regional design

Default modelling design:

- train one pooled model per forecast horizon;
- include region identity;
- include own-region PM2.5 history;
- include cross-region lagged PM2.5 features;
- report performance separately for all five regions.

This yields three primary XGBoost models, not fifteen unrelated models. If pooled modelling is demonstrably poor, compare against a per-region fallback and document the trade-off.

---

## 7. Leakage prevention — highest-priority methodological rule

Every feature for a forecast issued at time `t` must be available at or before `t`.

### Forbidden

- random train/test splitting;
- shuffled cross-validation;
- future observed weather;
- target-time traffic measurements;
- unshifted target rolling means;
- centred rolling windows;
- fitting imputers/scalers/encoders on the full dataset;
- tuning hyperparameters on the final held-out period;
- selecting station mappings or features after inspecting final-test performance.

### Required

- chronological split definitions saved to a file;
- expanding-window or rolling-origin validation;
- final untouched held-out period;
- preprocessing fitted inside training windows;
- lags and rolling statistics explicitly shifted;
- source timestamps retained through feature construction;
- automated feature-availability audit;
- unit tests that deliberately inject a future timestamp and confirm rejection.

Create `reports/leakage_audit.md` and machine-readable `reports/leakage_audit.json` for every final experiment run.

---

## 8. Feature engineering

Start simple and add complexity only after a working baseline pipeline exists.

### 8.1 Core temporal features

Candidate own-region features:

- lags: 1, 2, 3, 6, 12, 24, and 48 hours;
- previous-day same-hour;
- past-only shifted rolling mean;
- past-only shifted rolling median;
- past-only shifted rolling maximum;
- recent change/difference features.

Do not assume all windows are useful. Validate them.

### 8.2 Cross-region features

Use lagged PM2.5 from the other four regions. Begin with a small, interpretable set. Avoid graph neural networks in the core MVP.

Possible derived summaries may include:

- mean of other-region lags;
- max of other-region lags;
- region-pair lag features;
- optional wind-informed upwind proxy only if the mapping is defensible.

### 8.3 Weather features

Candidate features available up to issue time:

- temperature;
- humidity;
- hourly rainfall sum/max;
- recent-rain indicator;
- wind speed;
- wind direction encoded as sine/cosine;
- station/region coverage count;
- source-specific missingness flags.

Document station-to-region mapping. Use a fixed lookup, polygon rule, or nearest-centroid rule selected before final evaluation. Do not change the mapping after viewing final-test metrics.

### 8.4 Calendar/context features

Possible features:

- hour of day;
- day of week;
- month;
- weekend;
- public holiday;
- a clearly defined haze-season indicator.

These are contextual associations, not pollution sources.

### 8.5 Missing data

- preserve missingness information;
- use past-only imputation where necessary;
- fit imputation within training windows;
- report missingness by source, station/region, and period;
- compare core results with and without imputed weather when useful.

---

## 9. Models

### 9.1 Mandatory baselines

Implement and evaluate:

1. **Persistence**: latest observed PM2.5 in the same region used as the h-step forecast.
2. **Previous-day same-hour**: same region and hour from the previous day.
3. **Rolling median/mean**: a fixed past-only window selected without test leakage.

### 9.2 Optional statistical baseline

SARIMAX is optional. Implement it only if it does not delay the core artefact. A well-evaluated project with strong naive baselines and XGBoost is preferable to a partially working model zoo.

### 9.3 Main model

Use XGBoost as the main enhanced model:

- one direct pooled regressor per horizon;
- deterministic seeds;
- parameter search only within training windows;
- modest search space;
- early stopping where methodologically valid;
- saved model artefacts and configurations.

The earlier gate against advanced models has been satisfied by completion of
the classical core through Phase 4B-C. This does not automatically authorise
deep-learning work. TCN and GRU completed their separately authorised matched
Phase 5B development evaluations and neither replaced `FG0_PM25`; do not rerun,
retune or expand those neural families without new explicit authority.
Transformers remain future/stretch candidates, and GNN work remains optional
Phase 5E. No advanced model may be trained merely because it appears in the
roadmap. LSTM, stacking and cloud AutoML remain outside the current authorised
plan unless separately governed later.

### 9.4 Direct forecasting

Use direct forecasting by default:

- model 1 predicts `t+1`;
- model 2 predicts `t+3`;
- model 3 predicts `t+6`.

Do not recursively feed model predictions into future steps in the core system.

---

## 10. Evaluation

Report metrics by:

- forecast horizon;
- region;
- rolling fold;
- final held-out period;
- month/season where support is adequate;
- selected elevated/haze or adverse-weather episodes where evidence exists.

### 10.1 Continuous forecast metrics

Mandatory:

- MAE;
- RMSE.

Optional/descriptive:

- R²;
- median absolute error;
- bias/mean error.

Do not report one aggregate score only.

### 10.2 Forecast skill

Compute forecast skill relative to persistence, for example:

`MAE skill = 1 - MAE_model / MAE_persistence`

A positive value indicates improvement. Report negative results honestly.

### 10.3 Elevated-PM2.5 event metrics

Verify the current official 1-hour PM2.5 band boundary before use, store it in configuration, and cite the official source.

For the verified elevated-or-worse threshold, report:

- event support/count;
- precision;
- recall;
- F1;
- PR-AUC when meaningful;
- confusion matrix;
- episode-level plots.

Avoid strong conclusions when event support is small.

### 10.4 Ablation experiments

At minimum compare:

A. own-region PM2.5 history only;  
B. A + meteorology;  
C. A + cross-region PM2.5;  
D. A + meteorology + cross-region PM2.5;  
E. optional full model with calendar/missingness features.

Answer whether each feature group adds consistent value across horizons and regions.

### 10.5 Failure analysis

Analyse at least:

- elevated/haze episodes;
- heavy rain;
- low wind;
- missing weather data;
- abrupt distribution shifts;
- weak-performing regions;
- longer horizons;
- stale API/demo data.

For each failure type, explain likely causes, evidence, severity, and operational limitation.

### 10.6 Uncertainty/error communication

Minimum acceptable implementation:

- empirical residual quantiles by horizon and region, estimated without final-test leakage.

Optional advanced implementation:

- quantile regression;
- conformal prediction.

If prediction intervals are shown, evaluate:

- empirical coverage;
- average interval width;
- coverage by region/horizon.

Do not show decorative uncertainty bands without validation.

---

## 11. Explainability and factor interpretation

Use SHAP and feature-group ablation to explain model behaviour.

### Required outputs

- global SHAP summary for each horizon;
- grouped feature-importance summary;
- at least one local waterfall/decision explanation;
- ablation table;
- top-k feature overlap or rank correlation across folds;
- discussion of correlated-feature limitations.

### Interpretation rules

Allowed:

- “Recent West-region PM2.5 had a large model contribution.”
- “Meteorological features improved forecast skill in these folds.”
- “Low observed wind speed was associated with higher model predictions in this sample.”

Not allowed:

- “Traffic caused 30% of pollution.”
- “SHAP proves the pollution source.”
- “This feature is a causal emissions contribution.”

When features are correlated, explicitly state that attribution can be redistributed among correlated predictors and does not establish causality.

---

## 12. Streamlit dashboard

The core artefact is a local Streamlit application. Do not introduce React, FastAPI, PostgreSQL, or cloud deployment as mandatory dependencies.

### Required views

1. **Overview**
   - five regions;
   - latest official observation, clearly labelled;
   - project forecasts for 1h/3h/6h;
   - issue time and target time;
   - model/data version;
   - freshness timestamp.

2. **Forecast detail**
   - historical context chart;
   - forecast value;
   - official band descriptor after verification;
   - empirical error/uncertainty information;
   - experimental-forecast disclaimer.

3. **Model evidence**
   - baseline versus XGBoost metrics;
   - horizon/region breakdown;
   - forecast-skill plot;
   - selected failure cases.

4. **Factor interpretation**
   - SHAP summary;
   - local explanation;
   - feature-group ablation;
   - non-causality warning.

5. **Data and limitations**
   - data lineage;
   - station-to-region mapping;
   - missingness;
   - known limitations;
   - link/reference to official NEA information.

### Demo resilience

The dashboard must work without internet using:

- cached sample observations;
- precomputed forecasts;
- saved models;
- a visible “offline/demo data” status.

Live API failure must not break the core demonstration.

---

## 13. Repository structure

Use this structure unless an existing repository requires a compatible adaptation:

```text
.
├── AGENTS.md
├── README.md
├── pyproject.toml              # preferred, or requirements.txt if necessary
├── .env.example
├── configs/
│   ├── base.yaml
│   ├── data_sources.yaml
│   ├── features.yaml
│   ├── models.yaml
│   └── thresholds.yaml
├── data/
│   ├── README.md
│   ├── raw/                    # immutable, usually gitignored
│   ├── interim/
│   ├── processed/
│   └── sample/                 # small legal fallback dataset
├── docs/
│   ├── research_landscape.md
│   ├── data_source_audit.md
│   ├── methodology_decisions.md
│   ├── research_gap_and_contribution.md
│   ├── data_dictionary.md
│   ├── station_region_mapping.md
│   └── reference_library.bib
├── src/pm25_forecasting/
│   ├── __init__.py
│   ├── data/
│   ├── features/
│   ├── models/
│   ├── evaluation/
│   ├── explainability/
│   ├── dashboard/
│   └── utils/
├── scripts/
│   ├── audit_sources.py
│   ├── build_dataset.py
│   ├── build_splits.py
│   ├── train_baselines.py
│   ├── train_xgboost.py
│   ├── run_evaluation.py
│   ├── run_ablation.py
│   ├── run_shap.py
│   └── export_dashboard_assets.py
├── tests/
│   ├── test_time_alignment.py
│   ├── test_no_future_features.py
│   ├── test_feature_shifting.py
│   ├── test_splits.py
│   ├── test_metrics.py
│   └── test_dashboard_fallback.py
├── experiments/
│   ├── README.md
│   └── manifests/
├── models/                     # generated, usually gitignored except small demo artefacts
├── reports/
│   ├── figures/
│   ├── tables/
│   ├── leakage_audit.md
│   └── experiment_summary.md
├── app.py
├── DECISIONS.md
├── PROGRESS.md
└── KNOWN_LIMITATIONS.md
```

Do not commit secrets, large raw datasets, or data that violates source terms.

---

## 14. Engineering standards

### Python

- target Python 3.11+ unless dependency constraints require otherwise;
- use type hints for public functions;
- use clear docstrings;
- use `pathlib`;
- use structured logging, not scattered prints;
- use deterministic random seeds;
- keep configuration outside code;
- fail with actionable error messages;
- avoid unnecessary dependencies.

### Quality tools

Prefer:

- `pytest`;
- `ruff`;
- `mypy` where practical;
- `pre-commit` if it does not add excessive setup burden.

### Testing

Before marking a milestone complete, run:

1. formatting/lint checks;
2. unit tests;
3. leakage tests;
4. small end-to-end sample pipeline;
5. Streamlit offline fallback smoke test.

Record commands and results in `PROGRESS.md`.

### Reproducibility

Every experiment must save:

- git commit hash if available;
- timestamp;
- data version/checksum;
- feature version;
- split version;
- configuration;
- random seed;
- library versions;
- model artefact path;
- metrics;
- output paths.

Do not overwrite prior final experiment outputs. Use timestamped or versioned directories.

---

## 15. Phased execution plan

### Phase 0 — Repository and evidence audit

Deliver:

- repository inventory;
- missing-input list;
- official-source research plan;
- risk register;
- `PROGRESS.md` initialised.

### Phase 1 — Research and data-source verification

Deliver:

- all mandatory research documents;
- current official dataset/API verification;
- data licence/access notes;
- frozen target and source plan.

Do not build a final connector before this phase is complete.

### Phase 2 — Minimal PM2.5-only pipeline

Deliver:

- historical PM2.5 ingestion;
- validated regional-hourly table;
- fixed rolling-origin splits;
- persistence, previous-day same-hour, rolling-median baselines;
- 1h XGBoost first, then 3h and 6h;
- MAE/RMSE/skill tables.

This phase is the minimum scientific backbone and must work before adding weather.

### Phase 3 — Weather fusion and ablation

Deliver:

- station-to-region mapping;
- weather aggregation;
- missingness audit;
- leakage-safe merged feature table;
- feature-group ablations;
- regional/horizon robustness analysis.

### Phase 4 — Explainability and uncertainty

Deliver:

- SHAP global/local outputs;
- stability analysis;
- empirical residual bands or validated intervals;
- non-causal interpretation text;
- failure analysis.

### Phase 5 — Streamlit integration

Deliver:

- complete local dashboard;
- current API refresh only if verified and stable;
- offline fallback;
- freshness/disclaimer labelling;
- screenshots and demo workflow.

### Phase 6 — Submission support

Deliver:

- polished README;
- clean-environment run instructions;
- final figures and tables;
- IEEE report evidence pack;
- 10-minute demo script;
- dissertation chapter outline;
- viva question-and-answer notes;
- final archive manifest.

---

## 16. Acceptance criteria

The core MVP is complete only when all of the following are true:

- historical ingestion -> validated feature table -> baselines/XGBoost -> evaluation -> SHAP/ablation -> Streamlit works end to end;
- five regions and 1h/3h/6h horizons are supported;
- no random split is used;
- all features pass issue-time availability checks;
- final held-out data remain untouched until final evaluation;
- persistence is implemented and used as the primary skill benchmark;
- MAE and RMSE are reported by region and horizon;
- negative or inconsistent forecast skill is reported honestly;
- feature-group ablation is complete;
- SHAP is presented as model interpretation, not source causality;
- official observations and project forecasts are visually distinct;
- uncertainty/error information is evidence-based;
- current API failure does not break the offline demo;
- README instructions reproduce a sample run;
- data lineage, mapping, split, and model versions are recorded;
- known limitations are explicit.

Do not use arbitrary absolute MAE/RMSE targets as the definition of success. The main scientific criterion is transparent, reproducible performance relative to strong baselines across rolling folds and the held-out period.

---

## 17. Required final outputs from Codex

Maintain and update these deliverables during the project:

### Research

- `docs/research_landscape.md`
- `docs/data_source_audit.md`
- `docs/research_gap_and_contribution.md`
- `docs/methodology_decisions.md`
- `docs/reference_library.bib`

### Data and methodology

- source manifest;
- data dictionary;
- station-region mapping;
- missingness report;
- leakage audit;
- split manifest;
- processed sample dataset.

### Experiments

- baseline metrics;
- XGBoost metrics;
- fold/region/horizon tables;
- forecast-skill results;
- event metrics after official threshold verification;
- ablation matrix;
- SHAP figures;
- explanation-stability results;
- uncertainty/error-band evaluation;
- failure-case report.

### Software

- tested Python package;
- scripts/CLI commands;
- saved configurations;
- Streamlit app;
- offline fallback;
- reproducible environment;
- complete README.

### Academic/submission support

- IEEE-report outline and evidence-linked draft sections;
- figure/table inventory with captions;
- 10-minute demo script;
- dissertation outline;
- viva defence notes;
- limitations and ethics/governance summary.

---

## 18. Decision and progress discipline

Maintain:

### `DECISIONS.md`

For every important choice, record:

- date;
- decision;
- evidence;
- alternatives;
- reason;
- consequences;
- revisit condition.

### `PROGRESS.md`

For every work session, record:

- completed work;
- files changed;
- commands run;
- tests/results;
- blockers;
- next action.

### `KNOWN_LIMITATIONS.md`

Continuously record:

- data limitations;
- modelling limitations;
- interpretation limitations;
- deployment limitations;
- ethical/communication limitations.

Never hide a failed experiment. Save it, explain it, and use it to refine the methodology.

---

## 19. Behaviour when blocked

If a data source, API, or official definition cannot be verified:

1. do not invent it;
2. document the failed verification;
3. search for an official downloadable dataset or archived alternative;
4. use a clearly labelled local sample/fallback for software development;
5. keep the unverified source out of final scientific claims;
6. continue with the PM2.5-only core pipeline where possible.

If internet access is unavailable, create a precise verification checklist and continue with local repository work. Mark all unverified statements explicitly.

---

## 20. First action for a new Codex session

When starting from this repository, do the following in order:

1. Read `AGENTS.md` completely.
2. Follow the mandatory governance read order at the beginning of this file.
3. Inspect the task-relevant repository files and supplied proposal/course
   documents without treating historical drafts as current authority.
4. Check Git status and preserve unrelated or historical work.
5. Confirm the latest phase-specific status and authorisation boundary before
   starting implementation, acquisition, training, deployment or holdout work.
6. Update `PROGRESS.md`, `DECISIONS.md`, and `KNOWN_LIMITATIONS.md` only when the
   task materially requires it.

Do not assume that an item in the roadmap is authorised. Phase 5B, Phase 6A
Strategy Freeze and the one-time Phase 6 final scientific evaluation are
complete. The final holdout was accessed once under
`phase6a_fg0_pm25_final_evaluation_v1`; do not rerun, retune, refit or alter the
released result. Phase 5A acquisition, Phase V0, routing, Edge AI and any later
deployment refit still require their own explicit scope.

---

## 21. Research Architecture v2.1 planning extension

`RESEARCH_ARCHITECTURE.md` defines the forward-looking advanced-development and
edge-deployment plan. It extends this specification without changing the
canonical identity, target, horizons, regions or frozen evidence.

### 21.1 Frozen classical reference

Treat persistence, XGBoost `FG0_PM25` and XGBoost `FG_WIND` as **Model A —
Classical Leakage-Safe Reference**. Preserve Scenario B,
`LATENCY_T_MINUS_2`, manifests, hashes and completed development metrics. Every
future candidate must use a fair matched-information comparison.

### 21.2 Authorisation boundary

Architecture v2.1 is planning only. Do not infer permission to acquire 2025-2026
weather, acquire imagery, train or rerun TCN/GRU, build a visual model, implement
routing, deploy edge inference, refit for deployment or access the final holdout
again. Each remaining execution phase requires separate authorisation.

### 21.3 Planned phases

- Phase 5A: 2025-2026 weather acquisition and QC gate.
- Phase V0: visual/remote-sensing feasibility gate before any vision training.
- Phase 5B: matched-information TCN and GRU temporal baselines.
- Phase 5C: multimodal vision forecasting only after `V0 PASS`.
- Phase 5D: predeclared deterministic availability-aware forecast orchestrator.
- Phase 5E: optional spatiotemporal/GNN stretch study only if justified.
- Strategy Freeze: freeze models, modality requirements, regional/fallback rules,
  uncertainty route and edge candidate.
- Phase 6: `COMPLETE`; preserve the immutable one-time final-holdout release.

Transformers, GNNs, reinforcement learning and visual modelling are not required
core models. Stop or defer complexity that lacks stable development-fold or
deployment benefit. If scope threatens final validation, reproducibility or the
dissertation, cut optional GNN, then multimodal vision, then optional
IoT/hardware extras. Never cut scientific validation.

### 21.4 Edge AI boundary

The deployment track may compare server/host and edge/on-device inference. It
must distinguish `ONLINE`, `OFFLINE EDGE` and `STALE` states. Offline inference
requires a sufficiently fresh cached issue-time-valid input state and never
permits unlimited forecasting without new observations. Evaluate prediction
fidelity, latency, model size, memory, startup, compute, cached/stale handling,
reconnection and recovery separately from scientific MAE/RMSE evidence.

