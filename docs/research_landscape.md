# Research Landscape

Last verified: 2026-07-10.

This note records the Phase 1 research position for the MSc project. It is deliberately conservative: official observations are treated as inputs and evidence, while the project forecast, feature attribution and dashboard are research artefacts rather than official public-health or regulatory products.

## Verified Facts

1. Singapore's official air quality information is provided by NEA. NEA states that air quality is continuously monitored across the island, that PM2.5 is the predominant pollutant during transboundary haze, and that 1-hour PM2.5 and 24-hour PSI are reported for five regions: North, South, East, West and Central [1].
2. NEA distinguishes 1-hour PM2.5 concentration from 24-hour PSI. The 1-hour PM2.5 value reflects current short-term conditions and is intended for immediate activity decisions, while the 24-hour PSI is a longer-duration index with an accompanying health advisory [1].
3. NEA says 1-hour PM2.5 concentrations can be volatile during haze periods and that 1-hour PM2.5 bands were introduced to help interpret short-term fluctuations [1].
4. The official historical 1-hour PM2.5 dataset on data.gov.sg covers Apr 2014 to May 2026, was last updated on 2026-06-15, provides regional values measured in ug/m3, and has columns for the five regions [2].
5. data.gov.sg also provides a current PM2.5 real-time API. The real-time API documentation identifies the endpoint `https://api-open.data.gov.sg/v2/real-time/api/pm25`, returns readings by major region, accepts an optional SGT `date` parameter, includes `regionMetadata`, and uses ug/m3 as the unit [3].
6. NEA weather APIs on data.gov.sg provide station-level observations for air temperature, rainfall, relative humidity, wind direction and wind speed. Coverage begins between May 2016 and Dec 2016 depending on variable, and the pages warn that automated observations can contain gaps and can be corrected later [4]-[9].
7. The Singapore Open Data Licence permits use, access, download, copying, distribution, modification and adaptation of datasets, subject to conditions including attribution, no implication of official endorsement, and "as is" availability/quality disclaimers [10].
8. Simple forecasting methods are accepted benchmark methods. Hyndman and Athanasopoulos describe naive forecasting as using the last observed value and seasonal naive forecasting as using the last observation from the same season [11].
9. Time-series cross-validation should use training observations that occur before the test observation; rolling forecasting origin evaluation is the standard idea for repeated forecast-origin testing [12]. scikit-learn's `TimeSeriesSplit` documentation similarly warns that ordinary cross-validation is inappropriate for time-ordered data because it can train on future data and evaluate on past data [13].
10. XGBoost is a scalable tree-boosting system intended for efficient gradient-boosted tree learning [14].
11. SHAP provides additive feature attributions for model predictions [15], but feature dependence can make standard SHAP approximations misleading; Aas et al. explicitly warn that independence assumptions may give wrong explanations when features are dependent [16].
12. Multi-step forecasting can be handled by direct, recursive and multiple-output strategies. A review of multi-step strategies supports treating strategy choice as a methodological decision rather than assuming recursion is automatically best [17].

## Evidence-Backed Recommendations

1. Keep the primary target as five-region 1-hour PM2.5 concentration in ug/m3 for 1-, 3- and 6-hour horizons. This aligns with the official historical PM2.5 dataset and avoids mixing 24-hour PSI into the regression target.
2. Use 24-hour PSI only as context or as a separately labelled secondary experiment. The NEA distinction between current 1-hour PM2.5 and forward-planning 24-hour PSI makes a mixed target scientifically unsafe.
3. Use persistence, previous-day same-hour and rolling mean/median baselines before XGBoost. These baselines are strong for autocorrelated hourly environmental series and are needed to show real forecast skill.
4. Use direct forecasting: one pooled regional model per horizon. This keeps the 1h, 3h and 6h target definitions explicit and avoids recursive error propagation in the MVP.
5. Use rolling-origin or expanding-window validation with an untouched final holdout. This is the central leakage-control design.
6. Treat SHAP as model-behaviour explanation only. It can support "model-associated feature contribution" language, not causal pollution-source claims.
7. Exclude LTA traffic, satellite, ERA5 and neural architectures from the core MVP until the historical PM2.5-only and weather-fusion pipeline is reproducible.

## Assumptions

1. All official timestamps can be converted to Singapore time and aligned to hourly issue times. This must be proven during ingestion.
2. Historical weather observations are retrievable through the listed data.gov.sg APIs for the documented coverage period. The pages show coverage, but the connector still needs to verify query parameters, pagination and rate limits.
3. A fixed station-to-region mapping can be designed without using final-test performance.
4. A pooled regional XGBoost model will be feasible for the dataset size. If it performs poorly, a per-region fallback can be compared later.

## Unresolved Questions

1. The PM2.5 API dataset page says update frequency is every 15 minutes, while the real-time API guide says PM2.5 is updated hourly from NEA. The connector must verify actual response cadence and timestamp semantics before demo use [3].
2. The historical PM2.5 CSV column data types are listed as text; numeric parsing and missing/non-numeric sentinels must be audited.
3. Historical weather endpoint pagination, maximum date range, rate limits and station metadata stability still need connector-level verification.
4. The supplied opening-presentation claims about specific Singapore ML papers were not verified in this session. They should not be cited until bibliographic details are confirmed.
5. Exact course assessment weights and official module handbook requirements are still supplied only through project materials, not an official Canvas/module document in the repository.

## Implementation Consequences

1. Build a source manifest before coding connectors.
2. Store source timestamp, retrieval timestamp, dataset id, licence, source freshness and coverage metadata in every derived table.
3. Convert all lag and rolling features with explicit `source_time <= issue_time` checks.
4. Add tests that deliberately inject future timestamps and expect the feature-availability audit to fail.
5. Keep the Streamlit dashboard out of scope until Phase 2-4 evidence exists.

## Decision Table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Use five-region 1-hour PM2.5 as the sole primary target. | NEA/data.gov.sg historical PM2.5 dataset and NEA FAQ [1], [2]. | Mixed PM2.5/PSI target. | PSI and PM2.5 have different meanings and exposure windows. | Modelling table has `target_pm25_ugm3`, not PSI. |
| Use historical data for training and current API only for demo refresh. | Historical CSV exists; real-time PM2.5 API exists separately [2], [3]. | API-forwarding dashboard. | API outages or stale latest data. | Separate historical source files from current observation cache. |
| Use leakage-safe rolling-origin validation. | Forecasting literature and scikit-learn docs [12], [13]. | Random or shuffled CV. | Slower experiments. | Save split manifests and feature availability audits. |
| Use XGBoost as main enhanced MVP model. | XGBoost primary paper [14] and project feasibility. | LSTM/Transformer/stacking as core. | XGBoost may not beat persistence at all horizons. | Report negative skill honestly; keep neural models stretch only. |
| Use SHAP plus ablation for interpretation, not causality. | SHAP paper and feature-dependence limitations [15], [16]. | Causal source-apportionment claims. | Correlated lag/weather features can redistribute attribution. | Add non-causal wording to reports and later dashboard. |

