# Research Gap and Contribution

Last verified: 2026-07-10.

## Verified Facts

1. Official NEA/data.gov.sg services provide authoritative observations and APIs for PM2.5, PSI and weather, but they do not constitute a student-built forecasting model, evaluation study or explanation pipeline [1]-[9].
2. The historical PM2.5 dataset provides a feasible official target source for an independently trained forecasting artefact [2].
3. NEA guidance distinguishes immediate 1-hour PM2.5 use from longer-horizon 24-hour PSI planning and health advisory use [1].
4. Forecasting methodology requires baselines and rolling-origin evaluation to avoid overstating model performance [11]-[13].
5. SHAP can explain model predictions but does not prove causality, especially when features are dependent [15], [16].
6. The supplied project materials contain an older, broader framing involving traffic, LSTM/stacking, React/FastAPI and health/source claims. `PROJECT_IDENTITY.md` and the root `AGENTS.md` now define a defensible short-horizon regional PM2.5 concentration forecasting and trend-interpretation artefact.

## Research Gap

Official services answer "what is the latest official reading?" and, during haze, provide official 24-hour PSI forecast guidance. They do not expose an independent reproducible research pipeline that:

1. constructs a leakage-safe historical PM2.5 modelling table;
2. compares strong naive baselines with XGBoost for 1h, 3h and 6h regional PM2.5 forecasts;
3. tests whether meteorology and cross-region PM2.5 lags add value beyond own-region history;
4. evaluates skill by horizon, region, fold and elevated-PM2.5 support;
5. interprets model-associated factors while explicitly rejecting causal source-apportionment claims;
6. communicates uncertainty/error, freshness, official-source boundaries and limitations in a local reproducible dashboard.

## Proposed Contribution

The MSc contribution is not a new official warning service and not a novel sensor network. It is a reproducible AI engineering and evaluation artefact:

1. A versioned source audit and dataset-building process for Singapore five-region PM2.5.
2. Leakage-safe direct multi-horizon forecasting for 1h, 3h and 6h horizons.
3. A rigorous baseline comparison using persistence, previous-day same-hour and rolling-window baselines.
4. An XGBoost modelling pipeline with split manifests, source timestamps and feature-availability checks.
5. Feature-group ablation to quantify the value of weather and cross-region PM2.5 lags.
6. SHAP and stability analysis for cautious model-level interpretation.
7. Empirical residual/error bands and failure analysis for honest communication of uncertainty.
8. A later local Streamlit dashboard that displays official observations and project forecasts separately.

## Evidence-Backed Recommendations

1. Position the project as **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**, with the subtitle **Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**.
2. Avoid "pollution source correlation analysis" as the technical claim unless explicitly framed as model association, not source apportionment.
3. Make leakage prevention a visible methodological contribution, not a background detail.
4. Use negative or mixed results as valid findings. The question is whether additional features and XGBoost improve over persistence, not whether an arbitrary target MAE is reached.
5. Treat rare elevated-PM2.5 events carefully. Report support counts before precision/recall/F1 interpretations.

## Assumptions

1. The core PM2.5-only baseline can be implemented quickly enough to leave time for weather fusion, ablation and explanation.
2. Official historical PM2.5 coverage is sufficient for rolling-origin validation.
3. Weather features may improve some horizons/regions but may also add missingness and mapping noise.

## Unresolved Questions

1. Which months or episodes provide enough elevated PM2.5 support for meaningful event metrics?
2. How stable are SHAP rankings across folds and horizons?
3. Does weather add value once own-region and cross-region PM2.5 lags are present?
4. Does a pooled model outperform or underperform per-region models for any region?
5. Can the dashboard communicate experimental status clearly enough to avoid official or medical interpretation?

## Implementation Consequences

1. The first experiment should be PM2.5-only to establish the scientific backbone.
2. Weather integration must be introduced as an ablation layer, not as an untested assumption.
3. Every report section should link claims to source evidence, experiment manifests or known limitations.
4. The eventual demo should show data lineage, split/leakage checks and limitations, not only forecast charts.

## Decision Table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Research contribution is evaluation and interpretation, not API display. | Official services already provide current readings [1]-[4]. | Simple weather/air-quality query tool. | User may expect a faster dashboard. | Prioritise data, splits, metrics and explainability evidence. |
| Treat traffic/satellite/deep models as stretch. | Core official data already supports the central questions; traffic archive unverified [18]. | Broad model/data zoo. | Less flashy system. | Protect reproducibility and timeline. |
| Use cautious interpretation language. | SHAP dependence limitations [16]. | Causal source-share language. | Interpretations may feel less dramatic. | Use "trend interpretation", "model-associated feature contribution" and "predictive association" wording. |
| Accept negative findings as research-valid. | Baselines can be strong [11]. | Tune until XGBoost wins everywhere. | May be uncomfortable in report. | Explain where and why the model fails. |
| Local Streamlit later, not now. | AGENTS.md phase order and project-material final proposal. | React/FastAPI/PostgreSQL stack. | Less production-like. | Build reproducible local artefact first. |
