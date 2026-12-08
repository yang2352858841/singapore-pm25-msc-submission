# Repeated Phase 3.3A Weather Data Gate Review

Updated: 2026-07-20T15:51:18+08:00

## Overall verdict

**CONDITIONAL GO FOR SELECTED WEATHER FEATURES**

This gate authorises only leakage-safe Phase 3.3B development feature engineering and the frozen six-fold common-period experiment. It does not authorise model execution in this task, final-holdout access, SHAP or Streamlit work.

## 1. Preconditions and safety invariants

- 40/40 approved 2017-2024 archives are present; every path, delivered byte size, SHA-256, schema, readability, variable, year and official datastore record count passed independent revalidation.
- Official counts reconcile to 274,052,576 delivered records.
- Raw weather archives are Git-ignored and untracked; no partial file remains.
- Corrected `phase2_chronological_v2_horizon_purged` and Phase 3.1 primary Scenario B remain active.
- Immutable PM2.5 SHA-256 remains `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.
- The final PM2.5 holdout remains sealed and unevaluated. No holdout value was loaded by this review.

## 2. Archive integrity and catalogue-size discrepancy

Every delivered CSV is smaller than catalogue `datasetSize`, with delivered/catalogue ratios from 0.863011 to 0.876365. The ratios are systematic and variable-specific, while all exact official record counts, schemas, readability checks and SHA-256 controls pass. This is consistent with the catalogue field describing a different or stale serialized representation, but official documentation does not establish which explanation is correct. Therefore `datasetSize` is retained as discrepancy evidence and is unsuitable as a byte-level acceptance criterion; no unsupported explanation is asserted.

## 3. Native-cadence completeness versus region-hour availability

`weather_region_hour_coverage.csv` separates station-year/month/hour-of-day native-cadence expected/observed/missing counts from regional hourly availability. Station-year gap runs and longest gaps remain exact archive-scale diagnostics from Phase 3.3A; no total minute-level missing count is used alone for the gate.

Minimum all-station regional coverage across the five regions:

| variable | at least 1 station | at least 2 stations | at least 3 stations |
|---|---:|---:|---:|
| air_temperature | 97.3819% | 74.7619% | 0.0000% |
| relative_humidity | 95.2658% | 69.5072% | 0.0000% |
| rainfall | 94.8965% | 94.8722% | 94.7852% |
| wind_speed | 96.1670% | 72.8639% | 0.0000% |
| wind_direction | 96.6547% | 73.3487% | 0.0000% |

The primary candidate requires at least two valid stations for a regional value. Coverage rows also include every year, month and hour-of-day plus a high-uncertainty-station exclusion sensitivity.

## 4. Invalid relative humidity

- Invalid definition: numeric humidity below 0%, above 100%, or non-finite.
- Audited invalid records: 70,380; below 0: 0; above 100: 70,380; non-finite: 0.
- Values are finite tenths from 100.1 to 101.0, limited to 2017-2018 but spread across 16 stations and multiple regions. They are not a single conventional sentinel code.
- Rule: preserve immutable raw values; set analytical value to missing; retain `invalid_humidity_flag`; never clip.
- Post-rule coverage is the relative-humidity coverage reported above and is used for its gate decision.

## 5. Conflicting duplicates

All 186 extra duplicate rows were recovered with variable, station, observation timestamp, competing values, competing reading/dataset update timestamps, source file and year. Resolution status: `{'resolved_latest_usable_update': 171}`. A unique value at the latest usable nonnegative `reading_update_timestamp` wins. If no usable update exists, or the latest timestamp still conflicts, the analytical value is missing and a conflict flag is preserved. Candidate sorting and grouped maximum selection are independent of archive row order; physical first-row retention is prohibited.

## 6. Negative update delays

All 4,082 negative recorded delays are explicitly excluded from ordinary latency estimates and primary features. Both timestamps carry explicit +08:00 offsets and parse consistently, so the evidence does not support a timezone-conversion error. Dominant exact delays are -1s: 272, -4s: 260, -2s: 240, -10s: 239, -3s: 227, -12s: 221, -5s: 202, -6s: 193. The archive alone cannot distinguish field semantics, source-clock/metadata anomalies or migration effects; classification therefore remains `source_metadata_or_field_semantics_anomaly_not_resolved`.

The anomalies are all small (-1 to -43 seconds), concentrated in 2022-2023, shared across temperature, humidity and both wind variables, and absent from rainfall. This rules out an eight-hour timezone shift and does not resemble a general parsing failure. It supports a shared source timestamp-ordering/metadata-semantics anomaly, but the archive does not document the precise cause.

**WEATHER PUBLICATION LATENCY NOT DOCUMENTED.** W2 remains the most defensible primary assumption. A record is eligible only when `observation_time <= issue_time - 2 hours` and its usable nonnegative `reading_update_timestamp <= issue_time`. Missing, malformed or negative update timestamps fail closed and create an availability flag; no publication time is invented.

## 7. Station lifecycle and metadata

All 91 station IDs retain explicit first/last observation evidence and variable membership. Station ID is the identity key; 26 name-version sets are preserved as aliases rather than separate stations. S113's two rainfall coordinates are retained with source-observed effective ranges; row-level historical coordinates are used rather than applying the latest coordinate retrospectively. The coordinate shift does not change its nearest-centroid region, but historical effective-date/row-level handling remains necessary for provenance. Overlapping coordinate ranges are flagged, not silently collapsed.

## 8. Mapping review and sensitivity

Every `manual_review=true` row now has explicit machine-readable reason codes. The 30 boundary-uncertainty stations and coordinate-version station are excluded in the high-uncertainty sensitivity. Nearest-centroid assignment remains a reproducible approximation, not an official membership map, and mapping must never be modified from model results. Full results are in `weather_mapping_reason_codes.csv` and `weather_mapping_coverage_sensitivity.csv`.

## 9. Frozen hourly rules

The engineering convention is Asia/Singapore, `timestamp.floor('h')`, left label, and interval `[H,H+1)`. Exact source interval semantics remain undocumented, so a later ceiling/right-label sensitivity is predeclared and must not be selected from forecast performance. Regional minimum is two stations; insufficient hours are missing with station-count and missingness flags. Rainfall sums within a station only, zero is distinct from missing, and regional sums across stations are prohibited. Wind direction uses paired sine/cosine circular aggregation and resultant magnitude, never arithmetic degrees. The complete variable rules are frozen in `weather_hourly_aggregation_spec.csv`.

## 10. Variable decisions

| variable | decision | all-station coverage gate | exclusion sensitivity gate |
|---|---|---:|---:|
| air_temperature | CONDITIONALLY APPROVED FOR FEATURE ENGINEERING | False | False |
| relative_humidity | CONDITIONALLY APPROVED FOR FEATURE ENGINEERING | False | False |
| rainfall | REJECTED | False | False |
| wind_speed | CONDITIONALLY APPROVED FOR FEATURE ENGINEERING | False | False |
| wind_direction | CONDITIONALLY APPROVED FOR FEATURE ENGINEERING | False | False |

The four conditionally approved variables meet the 95% one-station floor in every region but do not meet the stricter 80% two-station floor in every region. They are authorised only with the frozen two-station minimum: affected region-hours remain missing and retain station-count/missingness flags. Rainfall is rejected because it falls below even the 95% one-station floor under the exact-12-reading complete-hour rule.

## 11. Fair Phase 3.3B design

The approved development comparison is restricted to 2017-01-01 through 2024-12-31 and corrected validation folds 1-6. Every weather group and the newly rerun PM2.5-only reference must use identical Scenario B issue times, targets, regions, horizons, target exclusions, W2 controls, seed, architecture and the same three predeclared XGBoost configurations. Weather missingness is retained as data and flags; it cannot change target rows. No direct comparison to the prior eight-fold Phase 3.1 summary is valid.

The rainfall-only group is retained in the design table as a predeclared but **not authorised** candidate because rainfall failed this gate. The executable all-approved group contains temperature, humidity, wind speed and wind direction only. No model was run here.

## 12. 2025-2026 boundary

The five official historical collections still expose only annual 2016-2024 datasets: [temperature](https://data.gov.sg/collections/2246/view), [humidity](https://data.gov.sg/collections/2278/view), [rainfall](https://data.gov.sg/collections/2279/view), [wind speed](https://data.gov.sg/collections/2280/view), and [wind direction](https://data.gov.sg/collections/2281/view) (accessed 2026-07-20). Current official realtime datasets expose 2025-2026 coverage and historical date filters, but a native-cadence backfill is high-volume (estimated about 125,904 paginated requests for 2025-01-01 through 2026-05-31). The official [rate-limit documentation](https://guide.data.gov.sg/developer-guide/api-overview/api-rate-limits) gives 6/12/30 realtime calls per 10 seconds without/dev/prod keys. A separately checksummed, resumable, rate-limit-aware acquisition is required. Final weather-model holdout evaluation remains blocked; this review created only a route plan and did not construct or request the holdout weather dataset.

## Verified facts

Archive checksums/counts, anomaly counts, lifecycle records, region-hour coverage and official collection/API availability are verified evidence.

## Evidence-backed recommendations

Proceed only with variables approved above, the frozen hourly rules, W2 fail-closed timing and the exact common six-fold design.

## Assumptions

W2 and the left-labelled hourly boundary are conservative engineering conventions. Nearest-centroid mapping is an approximation.

## Unresolved questions

Official publication latency, interval semantics, catalogue `datasetSize` semantics, causal explanations for negative update delays and a reproducible final-holdout weather route remain unresolved.

## Implementation consequences

Phase 3.3B may be started only as a separate task. Do not automatically train models or access the final holdout.

## Decision table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| CONDITIONAL GO FOR SELECTED WEATHER FEATURES | Checksummed archives, deterministic cleaning/conflict rules and region-hour coverage | Decide from total missing minutes or source existence alone | Mapping/timing assumptions remain | Restricted 2017-2024 six-fold feature engineering only |
| Keep W2 fail closed | Negative-delay audit and undocumented guaranteed latency | Treat negative/missing updates as fast availability | Loss of recent records | Actual record and update cutoffs are testable |
| Freeze left-labelled hours | Deterministic convention before modelling | Select interval boundary from model score | Official semantics unresolved | Later non-performance sensitivity only |
| Block final weather holdout | Bulk archives end in 2024 | Ad hoc current API forwarding | Revision/rate-limit/reproducibility risk | Separate acquisition gate required |
