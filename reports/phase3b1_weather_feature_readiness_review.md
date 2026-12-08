# Phase 3.3B-1 Weather Feature Readiness Review

## Verdict

**CONDITIONAL READY FOR PHASE 3.3B-2 MODELLING**

The corrected issue-time feature build is complete for the 2017-2024 development period. No XGBoost model, baseline comparison, SHAP analysis, Streamlit work, 2025-2026 weather acquisition, or final-holdout evaluation was performed.

## Frozen reference and timing

- FG0_PM25 is the exact 96-column Phase 3 Group D cyclical Scenario B reference.
- Ordered feature-list SHA-256: `9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4`.
- Weather timing is `LATENCY_T_MINUS_2`, applied to completed hour end, every native observation, and every usable update timestamp.
- For issue 12:00, [09:00,10:00) may be used; [10:00,11:00) may not be used.

## Actual issue-time coverage

- air_temperature: 72.1039% minimum regional availability — CONDITIONALLY ELIGIBLE WITH NAN AND EXPLICIT MISSINGNESS FLAGS
- relative_humidity: 67.2513% minimum regional availability — CONDITIONALLY ELIGIBLE WITH NAN AND EXPLICIT MISSINGNESS FLAGS
- wind_direction: 70.0077% minimum regional availability — CONDITIONALLY ELIGIBLE WITH NAN AND EXPLICIT MISSINGNESS FLAGS
- wind_speed: 70.4555% minimum regional availability — CONDITIONALLY ELIGIBLE WITH NAN AND EXPLICIT MISSINGNESS FLAGS

Weather missingness never removes a PM2.5 target row. Variables below 80% but at or above 60% in every region remain conditional with NaN and explicit flags.

| Variable | North | South | East | West | Central | Decision |
|---|---:|---:|---:|---:|---:|---|
| Air temperature | 72.1039% | 93.8527% | 94.3931% | 94.3346% | 82.3922% | Conditional |
| Relative humidity | 67.2513% | 92.7590% | 93.9168% | 93.7357% | 77.7407% | Conditional |
| Wind speed | 70.4555% | 91.6396% | 93.0684% | 93.2153% | 80.2675% | Conditional |
| Wind direction | 70.0077% | 91.1947% | 92.6235% | 92.7718% | 79.8198% | Conditional |

The archive audit contained 70,380 invalid humidity records. After issue-time/update eligibility was applied, 69,400 invalid humidity records remained in the station-hour analytical path; all became NaN with flags and none was clipped. The difference consists of records already excluded by the stricter availability rule.

## As-of duplicates

- Source conflict groups audited: 171.
- As-of results: 166 selected latest eligible values; 5 unavailable at issue time; 0 unresolved same-update value conflicts.
- Post-issue candidate corrections rejected in the source conflict audit: 10.
- Physical archive order is never a decision rule. Synthetic regression tests additionally prove rejection of later revisions and permutation independence.

## Feature groups

`FG_FLAGS_ONLY` contains only station/native counts and missingness/anomaly flags. `FG_RAIN_DOC_ONLY` is non-executable. Temperature/humidity, wind, and all-approved groups contain only the latest eligible completed hour plus corresponding counts and flags.

Rainfall is **CONDITIONALLY APPROVED AS EVALUATION-ONLY STRATIFIER**. It cannot enter prediction features, target-row construction, model/parameter selection, or causal claims; a later failure analysis must retain missingness strata.

## Nested selection and mapping sensitivity

- Each outer fold 01-06 uses only its outer training period for a 90-day inner validation tail.
- A shared six-hour embargo is applied to inner and outer boundaries for all 1h/3h/6h horizons.
- Selection is limited to the three existing configurations; ties use MAE, then RMSE, then declared parameter order.
- The selected configuration is refit on the complete outer training period and evaluated once on untouched outer validation.
- Mapping sensitivity excludes frozen high-uncertainty stations without reassignment, keeps identical PM2.5 rows/NaNs, performs no additional tuning, and reports Central and North separately. Zero Central availability is evidence, not a software failure.

## Final-holdout policy

PM2.5-only Scenario B remains eligible for eventual final-holdout evaluation. Weather-enhanced development models remain ineligible until a separate checksummed 2025-2026 weather acquisition and QC gate passes.

## Output hashes

```json
{
  "data/interim/weather/phase3b1_station_hour_lineage.csv": "c6bebdc03e2401ad22a96f6ae2faaf9d8591cfdc50862bb81cdb676ba13be6df",
  "data/processed/weather/phase3b1_modelling_rows.csv": "9d12e529f3d3bf2e433dd57f51475bdc72ea1142e535dd391da319040c1d718f",
  "data/processed/weather/phase3b1_pm25_reference_features.csv": "f5d2c79753d94b3e324040b5ea90cff327d9c50fde94cbbf93892233d8a33381",
  "data/processed/weather/phase3b1_region_hour_weather.csv": "c7434b002d0fb566682c1eeac0b253c3c050da9517d9a8eb9519a65fa572b6bf",
  "reports/tables/phase3b1_actual_coverage_decisions.csv": "eeb9c98f393f3ad1a236673e64eaaae6d4bd6f4a4c5ee0f52953ecdb6fd7d4b1",
  "reports/tables/phase3b1_asof_duplicate_audit.csv": "22f5820e4cf80d4e9422d859000d1b0b47972b4e40851cf081acd5ecd4c34888",
  "reports/tables/phase3b1_feature_group_spec.csv": "cb79df05a4d9460ff73ee45217d53114c4b58adedcba203f97261e5efb70bbfa",
  "reports/tables/phase3b1_hour_boundary_audit.csv": "68ab8996ca9017aea8849dd24f2be39553f6e87139be36d5f14574ea91a47854",
  "reports/tables/phase3b1_issue_time_coverage.csv": "e4bbe31aa2f4ef46a269824ec5439aefacbd8ef9a8d71d9e7b018aa86d5bb734",
  "reports/tables/phase3b1_mapping_sensitivity_design.csv": "63f18f2370483dec02597f6dbb74010259c62ff2a8c78df844278468ed99ce3f",
  "reports/tables/phase3b1_naming_migration.csv": "935c59762e734f0bc7eeb9d5c8e01b42902903aed25a1a01407de0bc9906fa6c",
  "reports/tables/phase3b1_nested_split_design.csv": "3ca6c9dcb650c323e7f1c680030b83a305ae64b214f7de4d20b57b2f807e9f98",
  "reports/tables/phase3b1_pm25_reference_spec.csv": "78ab6d304b16493bc3666482da708f70fd000a09efc9d476cd5942a734dcea6a",
  "reports/tables/phase3b1_rainfall_evaluation_only_decision.csv": "5efa77b0ad6f1d6d80573a8ad54b0e3818c88e32ae5b4e9eb4124915ca62eec9",
  "reports/tables/phase3b1_weather_feature_inventory.csv": "c9d5ec1292a47159c56d397013bf1ea828bc58160496585ff8c3d53dd11c01f3",
  "reports/tables/phase3b1_weather_lineage_audit.csv": "ea9620c54ac3812556391870bc5d42f7ab245d44c07508fee5d0e0975654db49"
}
```
