# Current FG_WIND audit

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**
**Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**

2026-11-04. Scope: source code, configurations, frozen development manifests and published safe summaries. No raw archive, mixed-period PM2.5 table or protected final row is needed.

| Item | Verified existing implementation | Evidence |
|---|---|---|
| Inputs | 96 FG0_PM25 predictors + four wind values + 14 wind counts/QC/missingness controls = 114 | `phase3b1_pm25_reference_spec.csv`, frozen feature-group manifest and specification |
| Speed | Finite nonnegative knots, exact zeros retained. Station-hour median with at least 30 valid native readings; region-hour median with at least two valid stations | `weather_features.py`: value cleaning, numeric station-hour and regional aggregators |
| Direction | Degrees in [0,360], 360 wrapped to 0 for trig; FROM bearing per MSS convention. Native pairing by station, assigned region, observation time and hour; speed > 0 required | `weather_features.py`: native cleaning and `aggregate_wind_direction_station_hours` |
| Circular aggregation | Station-hour mean sin/cos, at least 30 valid non-calm pairs; regional mean of valid station summaries, at least two stations. R=hypot(mean sin,mean cos) | `aggregate_wind_direction_station_hours`, `aggregate_wind_region_hours` |
| Regional assignment | Frozen nearest PM2.5 label-centroid mapping, approximate rather than official polygon membership | Phase 3B1 configuration/mapping contract |
| Available hour | Original `LATENCY_T_MINUS_2`: hour [H,H+1), end ≤ t−2; latest H=t−3. Native observation ≤ t−2; nonnegative update time ≤ t | `phase3b_weather_feature_engineering.json`, frozen weather manifest, source cleaning |
| Missingness | Insufficient stations/readings or rejected data → NaN and controls; no weather-driven target-row exclusion; native XGBoost NaN | Frozen feature manifest and model comparison configuration |
| Reference target | Scenario B: newest PM2.5 y(t−1), same-region y(t+h), direct pooled models h=1,3,6 | Frozen reference specification |
| Validation | Six original outer folds; 90-day inner selection, six-hour embargo, same three XGBoost settings; no outer selection | `phase3b1_nested_split_manifest.json`, `phase3_xgboost.json` |

**Availability is conditional on the recorded archive provenance.** Conservative lagging and recorded-update checks do not independently prove original real-time publication history or resolve later-period weather provenance. The extension therefore does not enable weather-enhanced final evaluation.

The source record's 10-minute mean and 1-minute sampling are followed by the project's hourly aggregation; this is not an instantaneous wind field. Regional median speed and circular direction may have different supports. Cardinal signs are validated using synthetic tests rather than inferring direction from PM2.5 outcomes.

**Original scientific evidence remains unchanged:** six-fold macro MAE FG0 = 3.502103688415186 / 3.993548803951269 / 4.317477660466124; FG_WIND = 3.4755636030913872 / 3.957097662150124 / 4.294212546245551 at 1/3/6 h. Published improvements remain 0.76% / 0.91% / 0.54%. They are development results, not final results.

## Extension gate

The two consumed development CSVs are recognized by their original manifest SHA-256 before parsing. Their issue/target bounds are rechecked, and reconstructed FG0/FG_WIND matrices, row hashes and target hashes must equal the original Phase 3B2 input manifest. Original SQLite is connected with `mode=ro&immutable=1`; only `primary/outer/primary` FG0/FG_WIND checkpoints are retrieved. Each cached prediction payload is hash-verified, paired against the validation keys/targets, and checked against published safe fold metrics. The original CLI and its mixed-period raw-PM2.5 hash validator are deliberately not invoked.

The current environment matches NumPy, pandas, XGBoost and scikit-learn versions. Python 3.12.10 differs from recorded 3.12.13 and SciPy 1.18.1 from 1.18.0. One isolated original FG_WIND h1/fold01 fit is a mandatory runtime witness before candidate fitting; it must match original predictions within 10⁻¹². This witness checks the executed pathway, not all possible effects of environment drift. Exact outcomes appear in the machine-readable QA records.

Original code, model records, published results and R3 are read-only. All new writes and candidate checkpoints are confined to this extension directory. No Git commands, final-data acquisition or dashboard/Viva changes are part of this run.

## Regional support: keep denominators separate

The all-years engineering table covers 2017–2024, including early training years. It must not be confused with the six later outer-validation folds. The authoritative Phase 4 fold-region coverage table records **0% usable local wind in North across those six folds**. South/East/West have substantial support; Central has about 95.27% under the original mapping but 0% after the frozen high-uncertainty-station exclusion. This extension preserves the original mapping and does not repeat or expand that sensitivity experiment. A North error change can arise through pooled model structure/training representation; it is not evidence of newly observed local wind. Candidate proxy coverage is reported separately for the full development pool and the actual outer windows.
