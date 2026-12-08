# Phase 2 Adversarial Audit

> Historical audit evidence preserved. Its `REQUIRES RE-EVALUATION` verdict invalidated Phase 2 v1 and required the corrected v2 certification. The current gate is controlled by `reports/phase2_post_correction_certification.md`; this file must not be read as a current-v2 failure verdict after that certification is issued.

Audit date: 2026-07-13 (Asia/Singapore)  
Scope: Phase 2 historical PM2.5 ingestion, repairs, chronological splits, naive baselines, metrics, tests, manifests and reports only.  
Excluded: XGBoost, Phase 3, final-holdout evaluation and any attempt to improve metrics cosmetically.

## Final Verdict

**REQUIRES RE-EVALUATION**

The original `phase2_chronological_v1` manifest did not purge training rows by target time. For every fold, the 3-hour and 6-hour training targets extended beyond the first validation issue time. More seriously, 50 validation prediction rows used targets at or after the declared final-holdout start. Those targets contributed to the original metric tables and the persistence diagnostic plot. The previous claims that the split was leakage-safe and that the final holdout was untouched are therefore invalid.

The audit corrected the split to `phase2_chronological_v2_horizon_purged`, applied a strict six-hour max-horizon embargo at both train/validation and validation/holdout boundaries, regenerated all baseline outputs from the immutable raw snapshot, and ran the corrected pipeline twice. The replacement outputs are deterministic and contain zero issue or target rows from the sealed holdout. This correction does not retroactively make the earlier evaluation valid; the corrected outputs must replace it in all later work. Phase 3 remains blocked.

## Evidence Base and Immutable Input

- Raw snapshot: `data/raw/pm25/20260710T175440+0800/`
- Raw CSV SHA-256: `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`
- Preserved datastore-pages SHA-256: `6fc22d7e5050e91973235ee1d70028940252da08b64be8de15085d144712c984`
- Raw CSV data rows: 106,656; columns: `1hr_pm25`, `north`, `south`, `east`, `west`, `central`
- Raw value nulls: zero in every column.
- Repository search found no occurrence of `94,272` or `94272` in source metadata, code, reports, manifests or configuration.

## 1. Official Source Reconciliation

### 1.1 Endpoints actually used

| Purpose | Exact endpoint | API version/status | Result on 2026-07-13 |
|---|---|---|---|
| Human-readable official dataset record | `https://data.gov.sg/datasets/d_6c0d5fc34838b12472475fdb73c0af29/view` | Current dataset page | 106.7K rows, 3 MB, Apr 2014-May 2026, updated 2026-06-15 |
| Immutable snapshot pagination | `https://data.gov.sg/api/action/datastore_search?resource_id=d_6c0d5fc34838b12472475fdb73c0af29&limit=5000&offset={offset}` | Unversioned `datastore_search`; still documented and advertised by the current page, although `resource_id` is described as a legacy reference | 22 saved responses, 106,656 records |
| Current count recheck | `https://data.gov.sg/api/action/datastore_search?resource_id=d_6c0d5fc34838b12472475fdb73c0af29&limit=1&offset=0` | Unversioned `datastore_search` | `result.total = 106656` |
| Current metadata recheck | `https://api-production.data.gov.sg/v2/public/api/datasets/d_6c0d5fc34838b12472475fdb73c0af29/metadata` | Dataset Metadata API v2 | Coverage through `2026-05-31T23:59:59+08:00`; no row-total field |
| Current row-schema/sample recheck | `https://api-production.data.gov.sg/v2/public/api/datasets/d_6c0d5fc34838b12472475fdb73c0af29/list-rows` | Dataset rows API v2 | Default page of 10 rows plus cursor; no total field |
| Current full-file generation | `https://api-open.data.gov.sg/v1/public/api/datasets/d_6c0d5fc34838b12472475fdb73c0af29/initiate-download` | Dataset Download API v1 | Download initiated successfully |
| Current full-file poll | `https://api-open.data.gov.sg/v1/public/api/datasets/d_6c0d5fc34838b12472475fdb73c0af29/poll-download` | Dataset Download API v1 | `DOWNLOAD_SUCCESS`; generated CSV had 106,656 data rows |

The transient signed object-storage URL returned by `poll-download` was streamed in memory and was not recorded because it contains expiring credentials. The current generated CSV had 106,657 lines including its header and SHA-256 `708f12f885b0cb8840c75f7a7ab8b1822251fe7c73723eb369af3ee6b449d689`. Its byte checksum differs from the locally reconstructed CSV because serialization differs; its data-row count agrees exactly.

The official [dataset page](https://data.gov.sg/datasets/d_6c0d5fc34838b12472475fdb73c0af29/view) currently advertises the same `datastore_search` query. The official [datastore-search guide](https://guide.data.gov.sg/developer-guide/dataset-apis/search-and-filter-within-dataset) describes it as a current API and calls `resource_id` a legacy reference. The separate complete-file workflow is documented by the official [Dataset Download API v1 guide](https://guide.data.gov.sg/developer-guide/dataset-apis/download-dataset), while metadata and row listing are documented under [v2 metadata](https://guide.data.gov.sg/developer-guide/dataset-apis/get-dataset-metadata) and [v2 list-rows](https://guide.data.gov.sg/developer-guide/dataset-apis/list-rows-of-dataset).

### 1.2 The 22 preserved pages

Base URL: `https://data.gov.sg/api/action/datastore_search?resource_id=d_6c0d5fc34838b12472475fdb73c0af29&limit=5000&offset=`

| Page | Exact offset suffix | API limit | Records returned | `_id` range | Reported total |
|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 5,000 | 5,000 | 1-5,000 | 106,656 |
| 2 | 5000 | 5,000 | 5,000 | 5,001-10,000 | 106,656 |
| 3 | 10000 | 5,000 | 5,000 | 10,001-15,000 | 106,656 |
| 4 | 15000 | 5,000 | 5,000 | 15,001-20,000 | 106,656 |
| 5 | 20000 | 5,000 | 5,000 | 20,001-25,000 | 106,656 |
| 6 | 25000 | 5,000 | 5,000 | 25,001-30,000 | 106,656 |
| 7 | 30000 | 5,000 | 5,000 | 30,001-35,000 | 106,656 |
| 8 | 35000 | 5,000 | 5,000 | 35,001-40,000 | 106,656 |
| 9 | 40000 | 5,000 | 5,000 | 40,001-45,000 | 106,656 |
| 10 | 45000 | 5,000 | 5,000 | 45,001-50,000 | 106,656 |
| 11 | 50000 | 5,000 | 5,000 | 50,001-55,000 | 106,656 |
| 12 | 55000 | 5,000 | 5,000 | 55,001-60,000 | 106,656 |
| 13 | 60000 | 5,000 | 5,000 | 60,001-65,000 | 106,656 |
| 14 | 65000 | 5,000 | 5,000 | 65,001-70,000 | 106,656 |
| 15 | 70000 | 5,000 | 5,000 | 70,001-75,000 | 106,656 |
| 16 | 75000 | 5,000 | 5,000 | 75,001-80,000 | 106,656 |
| 17 | 80000 | 5,000 | 5,000 | 80,001-85,000 | 106,656 |
| 18 | 85000 | 5,000 | 5,000 | 85,001-90,000 | 106,656 |
| 19 | 90000 | 5,000 | 5,000 | 90,001-95,000 | 106,656 |
| 20 | 95000 | 5,000 | 5,000 | 95,001-100,000 | 106,656 |
| 21 | 100000 | 5,000 | 5,000 | 100,001-105,000 | 106,656 |
| 22 | 105000 | 5,000 | 1,656 | 105,001-106,656 | 106,656 |

Therefore, the 22 pages came from the unversioned `datastore_search` endpoint, not the v1 download API or v2 list-rows API. The exact sum is `21 x 5,000 + 1,656 = 106,656`.

The count is also consistent with the reconstructed hourly grid: 106,656 hourly labels from `2014-04-01 01:00` through `2026-06-01 00:00` inclusive. Three extra duplicate records and three absent source timestamps cancel in the raw record count; they do not make the source clean.

### 1.3 The alleged 94,272 count and authority decision

None of the relevant official endpoints checked currently reports 94,272:

- dataset page: rounded 106.7K;
- `datastore_search`: exact total 106,656;
- v1 generated CSV: exact 106,656 data rows;
- v2 metadata: no row-total field;
- v2 list-rows: paginated rows and cursor, no row-total field.

Consequently, 94,272 is **unreproduced** and must not be cited as a current official count. It may be a stale historical count, but no evidence in the repository or current official responses establishes that origin.

Authority decision: the dataset identity, coverage and update metadata come from the official dataset page/v2 metadata; the canonical complete current payload comes from the v1 dataset-download API. The preserved `datastore_search` snapshot remains the authoritative immutable input for these experiments because it is the exact artifact used and its 106,656 rows agree with the current canonical download. `datastore_search` is an official query interface, not a different scientific source.

## 2. Timestamp Semantics

Verified facts:

- The historical field is text named `1hr_pm25`; the official column legend supplies no timestamp description, timezone or interval-bound convention.
- NEA states that a 1-hour PM2.5 reading is the average measured over the **past hour** and that readings are published hourly ([NEA explanation](https://www.nea.gov.sg/media/news/news/index/new-personal-guide-based-on-1-hr-pm2.5-concentration-readings-to-guide-the-public-during-haze-season); [NEA FAQ](https://www.nea.gov.sg/our-services/pollution-control/air-pollution/faqs)).
- The official v2 metadata reports coverage ending `2026-05-31T23:59:59+08:00`.
- The final source row is labelled `1/6/2026 0:00`; the parser preserves that label as `2026-06-01T00:00:00+08:00`.
- The same metadata reports coverage start `2014-04-01T08:00:00+08:00`, while the first row is labelled `1/4/2014 1:00`. This mismatch prevents treating coverage metadata as a precise row-label definition.

Conclusion: the official material supports “one-hour average over the past hour” but does **not** explicitly say whether the CSV timestamp is hour start, hour end, publication time or another observation label. The most plausible operational interpretation is an SGT **hour-end label**: under that assumption, `2026-06-01 00:00` labels the past-hour interval ending at midnight and therefore belongs to May coverage. This is an assumption, not a verified source definition.

Implementation consequence: Phase 2 retains the label as `source_time_sgt`/`timestamp_sgt` for chronological alignment and makes no stronger semantic claim. Before final scientific reporting, NEA/data.gov.sg should be asked to confirm the interval convention and timezone. No row is shifted merely to force agreement with the monthly coverage statement.

## 3. Previous-Day Same-Hour Baseline

The implementation now records `previous_day_source_time_sgt` explicitly. All 259,200 replacement prediction rows satisfy:

`baseline_source_time = target_time - 24 hours`

Five real North-region examples at each horizon follow.

| Horizon | issue_time | target_time | baseline_source_time | Target | Prediction |
|---:|---|---|---|---:|---:|
| 1h | 2023-06-11 13:00+08:00 | 2023-06-11 14:00+08:00 | 2023-06-10 14:00+08:00 | 1 | 4 |
| 1h | 2023-06-11 14:00+08:00 | 2023-06-11 15:00+08:00 | 2023-06-10 15:00+08:00 | 1 | 2 |
| 1h | 2023-06-11 15:00+08:00 | 2023-06-11 16:00+08:00 | 2023-06-10 16:00+08:00 | 3 | 5 |
| 1h | 2023-06-11 16:00+08:00 | 2023-06-11 17:00+08:00 | 2023-06-10 17:00+08:00 | 9 | 6 |
| 1h | 2023-06-11 17:00+08:00 | 2023-06-11 18:00+08:00 | 2023-06-10 18:00+08:00 | 7 | 6 |
| 3h | 2023-06-11 13:00+08:00 | 2023-06-11 16:00+08:00 | 2023-06-10 16:00+08:00 | 3 | 5 |
| 3h | 2023-06-11 14:00+08:00 | 2023-06-11 17:00+08:00 | 2023-06-10 17:00+08:00 | 9 | 6 |
| 3h | 2023-06-11 15:00+08:00 | 2023-06-11 18:00+08:00 | 2023-06-10 18:00+08:00 | 7 | 6 |
| 3h | 2023-06-11 16:00+08:00 | 2023-06-11 19:00+08:00 | 2023-06-10 19:00+08:00 | 5 | 4 |
| 3h | 2023-06-11 17:00+08:00 | 2023-06-11 20:00+08:00 | 2023-06-10 20:00+08:00 | 6 | 4 |
| 6h | 2023-06-11 13:00+08:00 | 2023-06-11 19:00+08:00 | 2023-06-10 19:00+08:00 | 5 | 4 |
| 6h | 2023-06-11 14:00+08:00 | 2023-06-11 20:00+08:00 | 2023-06-10 20:00+08:00 | 6 | 4 |
| 6h | 2023-06-11 15:00+08:00 | 2023-06-11 21:00+08:00 | 2023-06-10 21:00+08:00 | 7 | 3 |
| 6h | 2023-06-11 16:00+08:00 | 2023-06-11 22:00+08:00 | 2023-06-10 22:00+08:00 | 4 | 5 |
| 6h | 2023-06-11 17:00+08:00 | 2023-06-11 23:00+08:00 | 2023-06-10 23:00+08:00 | 3 | 4 |

The aggregate metrics are nearly identical because this baseline always compares the same error process, `|y(s) - y(s-24h)|`. Changing the forecast horizon shifts the target window by only 2 or 5 hours while preserving the same 17,280 evaluated rows per region; almost the entire multi-fold sample overlaps. Only fold-edge observations differ. For example, North MAE is `4.781539`, `4.781481`, and `4.781481` at 1h, 3h and 6h. This similarity is expected and is not evidence that horizon was ignored.

The hand-calculated synthetic test uses values `1000 + index`, issue index 30, and source index `30 + h - 24` for each of h=1,3,6. It verifies the source time, target value and prediction value exactly.

## 4. Training-Target Availability Leakage

### 4.1 Original result

Original v1 used `train_end = validation_start - 1 hour`. Therefore, in every one of the eight folds:

- h=1: maximum training target equalled validation start (passes the requested non-strict `<=` condition only);
- h=3: maximum training target was 2 hours after validation start (fails);
- h=6: maximum training target was 5 hours after validation start (fails).

This invalidates the original split for model training. Baselines have no fitted training stage, so the arithmetic baseline formulas were not trained on leaked rows; nevertheless, the manifest and its leakage-safe claim were wrong.

### 4.2 Corrected result

V2 uses the stricter rule:

`max(training target_time) < min(validation issue_time)`

The shared split purges six issue rows, using the maximum configured horizon. It is conservative for 1h and 3h.

| Fold | train_end | min validation issue | max h1 train target | max h3 train target | max h6 train target | All strict checks |
|---|---|---|---|---|---|---|
| 01 | 2023-06-11 06:00 | 2023-06-11 13:00 | 07:00 | 09:00 | 12:00 | PASS |
| 02 | 2023-09-09 06:00 | 2023-09-09 13:00 | 07:00 | 09:00 | 12:00 | PASS |
| 03 | 2023-12-08 06:00 | 2023-12-08 13:00 | 07:00 | 09:00 | 12:00 | PASS |
| 04 | 2024-03-07 06:00 | 2024-03-07 13:00 | 07:00 | 09:00 | 12:00 | PASS |
| 05 | 2024-06-05 06:00 | 2024-06-05 13:00 | 07:00 | 09:00 | 12:00 | PASS |
| 06 | 2024-09-03 06:00 | 2024-09-03 13:00 | 07:00 | 09:00 | 12:00 | PASS |
| 07 | 2024-12-02 06:00 | 2024-12-02 13:00 | 07:00 | 09:00 | 12:00 | PASS |
| 08 | 2025-03-02 06:00 | 2025-03-02 13:00 | 07:00 | 09:00 | 12:00 | PASS |

All timestamps in this table are SGT (+08:00). Machine-readable evidence for all 24 fold/horizon checks is in `reports/leakage_audit.json`.

## 5. Feature-Time Leakage

For every replacement prediction row:

- persistence source time = issue time;
- rolling-window end time = issue time;
- previous-day source time = issue time minus 23h, 21h or 18h for h=1,3,6;
- maximum feature source time = issue time.

Results: 259,200 rows checked, zero future-feature violations, and maximum observed `feature_source_time_max - issue_time = 0.0 hours`. The explicit rolling start/end and previous-day source columns are preserved in the prediction artifact. A deliberately injected `issue_time + 1h` source timestamp raises `ValueError` in the unit test.

## 6. Complete Anomaly Audit

| Type / repaired timestamp | Original value(s) | Repaired value | Rule | Affected regions | Feature eligible? | Target eligible? |
|---|---|---|---|---|---|---|
| Conflicting duplicate: 2016-03-07 00:00 | A=`north 11, south 14, east 11, west 9, central 10`; B=`13,18,25,7,19` | All five values `NaN` | Collapse duplicate group to one flagged ambiguous row; no averaging | All five | No | No |
| Missing source timestamp / inserted gap: 2016-03-07 12:00 | No source record | Inserted row, all five values `NaN` | Reindex complete hourly grid without imputation | All five | No | No |
| Malformed timestamp: raw `2016-04-04 010:00:00` | Values=`19,16,15,19,16`; timestamp unparseable | Timestamp=`2016-04-04 00:00`; values unchanged | Infer only because immediate neighbours are exactly two hours apart | Timestamp only; values retained | Yes, flagged | Yes, flagged |
| Conflicting duplicate: 2018-04-24 00:00 | A=`31,14,17,7,22`; B=`31,28,16,19,23` | All five values `NaN` | Collapse duplicate group to one flagged ambiguous row; no averaging | All five | No | No |
| Missing source timestamp / inserted gap: 2018-04-25 00:00 | No source record | Inserted row, all five values `NaN` | Reindex complete hourly grid without imputation | All five | No | No |
| Conflicting duplicate: 2018-08-16 02:00 | A=`21,34,20,11,22`; B=`22,31,22,15,27` | All five values `NaN` | Collapse duplicate group to one flagged ambiguous row; no averaging | All five | No | No |
| Missing source timestamp / inserted gap: 2018-08-16 03:00 | No source record | Inserted row, all five values `NaN` | Reindex complete hourly grid without imputation | All five | No | No |

Separation of null origins:

| Null origin | Timestamp rows | Null cells per region | Total regional null cells |
|---|---:|---:|---:|
| Nulls present in raw source values | 0 | 0 | 0 |
| Conflict repair for duplicate timestamps | 3 | 3 | 15 |
| Gap rows inserted for absent timestamps | 3 | 3 | 15 |
| Total processed nulls | 6 | 6 | 30 |

The malformed row creates no null values. The processed table contains no remaining duplicate timestamp because conflicts are represented, not silently selected.

## 7. Missing-Data Behaviour

- `_common_evaluation_rows` drops rows unless the target and all three baseline predictions are non-null. The replacement prediction artifact contains zero nulls in target or baseline columns, so the reported `n` is the actual common comparison sample.
- No imputation or zero fill is performed. All 30 regional cells created by conflict/gap handling are `NaN`; flagged-row zero count is zero.
- Persistence and previous-day predictions remain missing when their exact source is missing.
- The 24-hour rolling median uses `min_periods=24`. An inserted/source-null hour makes the rolling prediction unavailable through the next 23 issue times; it becomes valid only after 24 consecutive observed hours. Therefore, the rolling calculation does not bridge gaps while pretending continuity.
- Added tests prove target exclusion, common feature handling, no false zero, and the documented rolling-gap rule.

## 8. Holdout Isolation

The exact sealed **issue-time** interval is:

- start: `2025-05-31T19:00:00+08:00`
- end: `2026-05-31T18:00:00+08:00`

For h=6, its last issue can target `2026-06-01T00:00:00+08:00`; this target availability is why the holdout end precedes the raw-data maximum by six hours.

### 8.1 Original breach

Original validation issue rows stopped at `2025-05-31 18:00`, but their target rows crossed the holdout start:

| Horizon | Target rows at/after holdout start per region | Total across five regions |
|---:|---:|---:|
| 1h | 1 | 5 |
| 3h | 3 | 15 |
| 6h | 6 | 30 |
| Total | 10 | 50 |

Those 50 observations entered the original metric tables. The persistence plot is generated from the same summary metrics, so it was also affected. The holdout was therefore not mechanically sealed in the original outputs.

### 8.2 Replacement isolation evidence

V2 ends the final validation issue window at `2025-05-31 12:00`; its latest 6h target is `2025-05-31 18:00`, strictly before holdout start.

| Potential use | Mechanical result in replacement artifacts |
|---|---|
| Training | No fitted model exists in Phase 2. V2 train boundaries pass all 24 strict target-time checks. |
| Validation | Only `validation_fold_01` through `_08`; issue range `2023-06-11 13:00` to `2025-05-31 12:00`. |
| Hyperparameter selection | No hyperparameter-search code, model config or search result exists. |
| Feature selection | Fixed, preconfigured baseline formulas only; no selection routine or selection report exists. |
| Metric reports | Zero prediction issue rows and zero prediction target rows at/after holdout start. |
| Diagnostic plots | Persistence SVG regenerated from corrected summary; zero corrected metric rows use holdout targets. No diagnostic model plot exists. |

The processed table legitimately contains the complete raw history, including the sealed period. Isolation concerns analytical use, not deletion from immutable/processed storage.

## 9. Test Quality

| Test | Status | Behaviour tested | Expected failure condition |
|---|---|---|---|
| `test_processed_tables_can_be_regenerated_without_truncating_outputs` | Existing | Wide/long outputs regenerate byte-identically and leave no temp file | Bytes change/truncate or temp file remains |
| `test_rolling_median_does_not_use_future_target_values` | Existing | A future value mutation cannot alter the prior rolling prediction | Earlier rolling value changes |
| `test_inserted_gap_stays_missing_and_breaks_rolling_window` | Added | Gap becomes NaN, never zero; rolling needs 24 new valid hours | Zero inserted or rolling becomes valid across gap |
| `test_missing_targets_and_features_are_excluded_from_common_metrics_rows` | Added | Common metric sample contains no target/prediction null | Missing target/predictor survives filtering |
| `test_baseline_features_are_available_at_issue_time` | Existing | Max feature time is no later than issue; target is later | Any feature after issue or target not later |
| `test_injected_future_feature_timestamp_is_rejected` | Existing | Deliberate future provenance fails closed | No `ValueError` for issue+1h feature |
| `test_chronological_split_integrity` | Existing, strengthened | Chronology, strict target purge and strict holdout embargo | Any boundary/target overlaps next stage |
| `test_split_integrity_rejects_training_target_at_validation_boundary` | Added | Training target exactly at validation issue is rejected under strict rule | Invalid manifest is accepted |
| `test_direct_horizon_target_alignment` | Existing | Direct h=3 target and previous-day value indices | Incorrect target/source index |
| `test_previous_day_same_hour_uses_target_time_minus_24_hours` | Added | Hand-calculated h=1,3,6 source times and values | Any identity/value mismatch |
| `test_negative_values_remain_blocking_when_missing_values_also_exist` | Existing | Negative values cannot be downgraded by coexisting missingness | Status is not `fail` |
| `test_timestamp_ordering_and_timezone_validation` | Existing | Ordered SGT hourly table passes timestamp checks | Wrong status/order/duplicate result |

Execution: `python -m unittest discover -s tests -v` -> 12 tests passed.

## 10. Reproducibility

The corrected pipeline was run twice from the immutable raw CSV with:

`python scripts/run_phase2_pm25_pipeline.py --raw-csv data/raw/pm25/20260710T175440+0800/Historical1hrPM2.5.csv`

| Deterministic output | Run 1 / Run 2 SHA-256 | Identical |
|---|---|---|
| Processed wide CSV | `6cf0f596fbffc6b667ff931d0733228d9b03d383eb2ef02de0559b5277c8000e` | Yes |
| Processed long CSV | `e7e4f713d2cd07ddab74fd2c4af5206d08e3470563417df5e20951a146170b28` | Yes |
| V2 split manifest | `093f659436657de193b532e5ffbf0518333c03443dfc10cddfbac62269f541c6` | Yes |
| Validation predictions | `a22ab2ed7715903d2293c31c84ea09db8bffb949050a9258e4155707c653741a` | Yes |
| Metrics by split | `5bd3eb7bee6b6ae672570e32d7240ef89a4b9debfdde56b078bc0be515ce56cf` | Yes |
| Metrics summary | `e4fc82ef99113c731e24a592f97e890c3fe9c80547945ca43ff9e16c265a2e27` | Yes |
| Leakage audit JSON | `2bb01c4247b4aceee566ce4565d89dc9f9f557fa14e6c752a67642cf17637ad6` | Yes |
| Data-quality JSON | `0a36c2a1e385d1dd28fa24564b4dca431a78fee730c76038fee7a9f84c677702` | Yes |
| Missingness SVG | `f14f09d89a1176871614a79668b26b90ac5337a013fc778b69639e4e6ad4dc01` | Yes |
| Persistence SVG | `c81767ce9be2d986f388ce0909e6099e286d6fb4130becc26b33224d4913e814` | Yes |
| Pipeline summary report | `19dfcbf6dc07261a9aa0bbbf51f22822d98c03ac7717daedb5e5a5f3dc20ea4a` | Yes |
| Copied source manifest | `38fe6880054dbe7f4faf2d0834df25708fa7ab4ff2ddd3ac3b1f71dfa2682790` | Yes |

The v1 signed download URL and live API responses legitimately contain request/retrieval timing and expiring credentials and are not deterministic analytical outputs. The immutable raw snapshot manifest contains its fixed 2026-07-10 retrieval timestamp; because the same snapshot is reused, derived outputs remain deterministic. V1 split generation timestamps were removed from V2 because a run timestamp is not part of the analytical split definition and prevented checksum equality.

## Corrections Made by This Audit

1. Replaced the v1 split with strict max-horizon target-time purges at train/validation and validation/holdout boundaries.
2. Made split-manifest generation deterministic.
3. Added explicit previous-day and rolling-window source-time provenance columns.
4. Extended the leakage audit with 24 training-target checks, feature-time difference and holdout issue/target counts.
5. Added only four missing tests: hand-calculated previous-day alignment, boundary rejection, gap/rolling behaviour, and missing-row metric exclusion.
6. Regenerated baseline outputs from the unchanged raw snapshot. Metrics were recomputed from corrected windows; no value was edited to improve appearance.

## Gate Consequence

Do not begin Phase 3. Treat the original v1 split, original baseline tables, original persistence plot, original leakage-pass claim and original Phase 2 completion claim as superseded. Use only the v2 manifest and regenerated artifacts after this audit has been reviewed.
