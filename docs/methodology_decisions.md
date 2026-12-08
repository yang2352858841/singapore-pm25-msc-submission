# Methodology Decisions

Last verified: 2026-07-10.

This document freezes the Phase 1 methodology choices that are safe enough to guide implementation. It does not contain experimental results.

## Verified Facts

1. The official target source supports a five-region, hourly PM2.5 regression task [2].
2. NEA explicitly separates short-term 1-hour PM2.5 readings from 24-hour PSI and says 1-hour PM2.5 is for immediate activity decisions while 24-hour PSI supports next-day planning and longer-exposure advice [1].
3. Forecasting literature supports naive and seasonal naive forecasts as simple but strong benchmarks [11].
4. Rolling forecasting-origin evaluation uses only observations before the forecast origin and can be extended to multi-step forecasts [12].
5. `TimeSeriesSplit` is designed for time-ordered data where ordinary cross-validation would train on future observations [13].
6. XGBoost is a strong tabular nonlinear model family and is practical for engineered lag, calendar, region and weather features [14].
7. SHAP is appropriate for feature attribution but explanations are sensitive to feature dependence; correlated PM2.5 lags and weather variables require cautious wording and stability checks [15], [16].
8. Direct multi-step strategies are an established alternative to recursive forecasting and avoid feeding forecast errors forward in the MVP [17].

## Evidence-Backed Recommendations

1. Modelling rows must include `issue_time`, `target_time`, `region`, `horizon_hours`, `target_pm25_ugm3`, `feature_version`, `split_id`, `model_version`, `source_time_max` and `retrieved_at`.
2. Use one direct pooled XGBoost regressor per horizon: h=1, h=3 and h=6.
3. Use a pooled regional design with a region identifier, own-region lag features and cross-region lag features. Report all metrics separately by region.
4. Required baselines are persistence, previous-day same-hour seasonal naive and a fixed past-only rolling mean/median.
5. Use expanding-window or rolling-origin validation with a final untouched holdout. Hyperparameter tuning must be inside training windows.
6. Use feature groups for ablation: own-region PM2.5 history, meteorology, cross-region PM2.5, calendar/missingness.
7. Use empirical residual quantiles for the minimum uncertainty/error-band implementation. Estimate them from validation folds, not the final holdout.
8. Use SHAP global summaries, local explanations, grouped feature summaries and fold-level stability metrics only after the model and split protocol are fixed.

## Assumptions

1. Pooled regional XGBoost has enough samples to model shared temporal patterns across five regions.
2. Weather station mapping can be fixed before final evaluation using geography rather than performance.
3. Historical PM2.5 has enough elevated observations for event analysis, but support must be measured before conclusions.
4. SARIMAX is optional and should not delay the core PM2.5-only pipeline.

## Unresolved Questions

1. Final train/validation/test dates cannot be frozen until source coverage and missingness are measured.
2. Exact weather aggregation rules need station metadata and mapping verification.
3. Official 1-hour PM2.5 band thresholds need to be stored in configuration before event metrics; currently verified boundary is Normal <=55 ug/m3 and Elevated 55-150 ug/m3 from NEA FAQ wording [1].
4. Whether XGBoost improves on persistence is unknown and must not be assumed.

## Implementation Consequences

1. `build_splits.py` must write chronological split manifests before training.
2. Feature generation must shift rolling statistics and reject any feature with `source_time > issue_time`.
3. Scalers/imputers/encoders must be fit only within training windows.
4. Final held-out data must not be used for feature selection, station mapping or hyperparameter tuning.
5. Evaluation must report MAE, RMSE and skill relative to persistence by horizon and region.

## Decision Table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Direct pooled model per horizon. | Direct strategies are established; data are five-region hourly [2], [17]. | Recursive model feeding predictions forward. | Three models to train and version. | Create separate target tables for h=1,3,6. |
| Persistence is primary skill benchmark. | Naive forecasts are strong benchmarks [11]. | Comparing XGBoost only to weak models. | Persistence may beat XGBoost. | Report skill honestly, including negative skill. |
| Rolling-origin validation. | Time-series CV must use only past observations [12], [13]. | Shuffled/random CV. | More implementation complexity. | Save split manifests and leakage audit. |
| SHAP plus ablation, with non-causal wording. | SHAP method plus dependence limitation evidence [15], [16]. | "Source contribution" claims. | Attribution instability under correlation. | Add stability metrics and wording checks. |
| Delay dashboard until data and leakage design are verified. | AGENTS.md phase order and source-audit requirement. | Build UI first. | Slower visible progress. | Create research docs and source plan first. |

