# Terminology

This glossary implements the canonical identity in
[`PROJECT_IDENTITY.md`](../PROJECT_IDENTITY.md). It governs new human-facing
documentation, reports, proposals, repository descriptions and future user
interface text. Frozen identifiers such as `FG0_PM25`, `FG_WIND`, Scenario B
and `LATENCY_T_MINUS_2` retain their exact spelling.

| Term | Approved meaning | Approved wording | Wording to avoid |
|---|---|---|---|
| PM2.5 observation | An officially released regional concentration value for a completed observation period. It is an input or later verification value, not a project prediction. | “latest official PM2.5 observation”; “historical regional PM2.5 observation” | “project forecast”; “raw sensor signal”; “official project prediction” |
| PM2.5 forecast | A project-generated estimate of future regional PM2.5 concentration for a stated horizon and target time. | “project PM2.5 forecast”; “forecast future regional PM2.5 concentration” | “official NEA forecast”; “air-quality prediction”; “PSI forecast” |
| Forecast issue time | The timestamp at which a forecast is considered issued and after which no observation may enter its features. | “forecast issue time”; “all features were available by the issue time” | “prediction time” when it obscures feature availability; any wording that permits target-time observations |
| Regression | Supervised learning that predicts a continuous future PM2.5 concentration in µg/m³. This is the primary machine-learning task. | “time-series regression”; “pooled direct XGBoost regression” | “primary classification task”; “pollution classification” |
| Trend interpretation | A rising, falling or stable interpretation derived from continuous PM2.5 forecasts under an explicitly documented rule. It is not the primary target. | “trend interpretation derived from continuous forecasts” | “trend prediction”; “trend classification” unless an actual classifier is separately implemented |
| Persistence baseline | A leakage-safe naive forecast that carries the latest observation permitted by the frozen information set forward to the target horizon. | “persistence baseline”; “scenario-matched persistence” | “no-change model” without defining its observation cutoff; a baseline using unavailable current observations |
| `FG0_PM25` | Frozen identifier for the PM2.5-history reference feature group used in experiments. | “`FG0_PM25`, the PM2.5-history backbone” | Renaming the identifier; describing it as weather-enhanced |
| `FG_WIND` | Frozen identifier for the selected weather-enhanced feature group that adds issue-time-safe wind information under the existing experimental definition. | “`FG_WIND`, the weather-enhanced feature group” | Renaming the identifier; implying wind causally determines pollution; implying uniform observed wind coverage |
| High-PM2.5 event | A threshold-defined evaluation condition applied to observed concentrations and continuous regression outputs. It is secondary to continuous-error evaluation. | “high-PM2.5 event evaluation”; state the threshold, comparison operator and support | “pollution classification”; “separate classification model”; “warning event” |
| SHAP attribution | A model-conditional allocation of prediction differences among fitted features. Correlated features can redistribute attribution. | “SHAP attribution”; “model-associated feature contribution” | “causal effect”; “source share”; “SHAP proves the pollution source” |
| Empirical residual band | A forecast-error communication band formed from historical residual quantiles under the frozen calibration procedure. | “empirical residual band”; state horizon, calibration source, coverage and limitations | “confidence interval” or “guaranteed prediction interval” without supporting assumptions and validation |
| Leakage | Any use of information not available by the forecast issue time, or any training/selection/evaluation contamination that gives the model future or held-out information. | “data leakage”; “issue-time availability”; “leakage-safe rolling validation” | “future-aware feature”; “random split” for the forecasting evaluation; claims of leakage safety without an audit |
| Final holdout | The chronological evaluation period accessed once under the frozen Phase 6A protocol. Scientific evaluation is complete, the earlier byte-level procedural access incident remains historical provenance, and the released result may not trigger tuning, refitting, threshold changes or reinterpretation. | “final holdout was accessed once for the frozen scientific evaluation”; “scientific evaluation is complete”; “no post-score tuning is authorised” | “sealed final holdout” as current status; “untouched final evaluation period”; “validation set”; “development fold”; wording implying repeated evaluation or post-score model selection |

## Consistency rules

- Use **PM2.5 concentration forecasting** instead of broad project-level wording
  about predicting air quality.
- Use **time-series regression** for the primary machine-learning task.
- Use **trend interpretation** for labels derived from continuous forecasts.
- Use **high-PM2.5 event evaluation** for threshold-based secondary metrics.
- Use **predictive association** instead of causal-effect language.
- Use **weather-enhanced** only for the incremental weather feature group.
- Use **PM2.5-history backbone** for the primary information source.
