# Phase 3.3A Weather Archive QC Report

Updated: 2026-07-17T16:47:31+08:00

## Scope and verdict

- Checksummed files scanned: 40/40
- Archive-scale QC complete: True
- Repeated weather gate ready for review: True
- Weather modelling/features/SHAP/Streamlit/final-holdout evaluation: not performed
- Primary timing assumption: W2, observations through t-2, additionally requiring `reading_update_timestamp <= issue_time`.
- **WEATHER PUBLICATION LATENCY NOT DOCUMENTED.** W2 is a conservative project assumption, not an official latency rule.

## Streaming QC findings

- Station-variable-year rows: 1090
- Source nulls: 0
- Missing records inferred from native cadence gaps: 33307495
- Missing timestamps: 0
- Duplicate rows: 186
- Conflicting duplicates: 186
- Invalid values: 70380
- Out-of-order source rows: 21376; duplicate and gap counts use order-independent bounded cadence arrays.
- Update-latency distribution coverage: 274052576/274052576 records; 4082 records have negative `reading_update_timestamp - timestamp` and remain flagged rather than corrected.
- Invalid values are confined to relative humidity (70380); the other four variables have zero values outside the frozen validity rules.
- Total detected gap runs: 3399633; longest observed endpoint-to-endpoint gap: 322684 minutes. These are source-cadence diagnostics, not aggregation gaps.
- Aggregation gaps and insufficient-station coverage remain zero/not-applicable because no hourly regional features were generated.
- Observed zero rainfall remains valid and is not counted as missing.

## Station lifecycle and mapping review

- Distinct station IDs: 91
- Stations with multiple coordinate versions: 1
- Stations with multiple name versions: 26
- Boundary-uncertainty stations under the frozen rule: 30
- Additional metadata/manual-review stations: 27
- Every review row and exact reason is recorded in `reports/tables/weather_mapping_review.csv`.
- Assignments are deterministic nearest-centroid approximations and were not changed from model performance.

### Boundary-uncertainty review

All 29 stations flagged by the Phase 3.2 sparse sample remain boundary-uncertain under the same frozen distance/margin rule: `S07, S100, S109, S110, S116, S119, S123, S201, S202, S204, S213, S214, S215, S218, S219, S221, S230, S35, S36, S40, S43, S50, S55, S64, S66, S78, S88, S90, S900`. The full archives add `S103`, producing 30 archive-scale boundary flags. No sampled flag disappeared and no assignment was changed from model performance.

### Additional manual-review flags

- Multiple coordinate versions: `S113` only. Its rainfall coordinate changes from `(1.30655, 103.91074)` through 2017-04-25 11:24:59 SGT to `(1.30648, 103.91040)` from 2017-04-25 11:20:00 SGT onward; the brief overlap is retained as source evidence.
- Multiple station-name versions: `S06, S201, S203, S207, S208, S209, S210, S211, S212, S213, S214, S215, S216, S217, S218, S219, S220, S221, S222, S223, S224, S226, S227, S228, S229, S230`.
- Eight name-version flags also overlap boundary uncertainty: `S201, S213, S214, S215, S218, S219, S221, S230`. The remaining 19 additional-review stations are metadata-only flags.
- Exact current names, coordinate versions, effective ranges and reasons for every flagged station are preserved in `reports/tables/weather_station_metadata_conflicts.csv` and `reports/tables/weather_mapping_review.csv`.

### Lifecycle and variable membership

The full archives contain 91 station IDs. Per-year membership ranges are 16-21 stations for air temperature, 16-22 for relative humidity, 54-80 for rainfall, and 15-21 for both wind variables. First/last observation times, all variable memberships, activation evidence and archive-end/last-observation status are recorded in `reports/tables/weather_station_lifecycle.csv`; the per-variable/year station membership is recoverable from `reports/tables/weather_archive_missingness.csv`.

## Missingness category boundary

`source_null`, `missing_record`, `missing_timestamp`, `aggregation_gap`, and `insufficient_station_coverage` remain separate columns. No missing value is converted to zero.
