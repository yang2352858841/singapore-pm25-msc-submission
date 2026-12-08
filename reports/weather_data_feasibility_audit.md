# Phase 3.2 Historical Weather Data Feasibility Audit

## 1. Executive conclusion

**Overall verdict: CONDITIONAL GO.** Official NEA/data.gov.sg historical sources exist for all five candidate variables, with station identifiers, coordinates, SGT timestamps, values and units. The annual bulk collections end in 2024, exact publication latency and timestamp interval semantics are not documented, and a complete archive-scale missingness/long-gap scan has not yet been run. Weather-enhanced model training is therefore not approved by this gate. Only a checksum-preserving bulk ingestion and QC subphase is approved next.

The exact common annual-archive intersection is `2016-12-08T12:00:00+08:00` to `2024-12-31T23:00:00+08:00` (72.22% of PM2.5 development hours). The cleaner recommended candidate period is `2017-01-01T00:00:00+08:00` to `2024-12-31T23:00:00+08:00` (71.64%; 6 of 8 existing validation folds fully supported). Across 45 annual files, official metadata/count queries enumerate 285,808,679 station-reading records and approximately 48.69 GiB.

## 2. Official sources reviewed

Verified official sources include NEA/data.gov.sg historical collections for [air temperature](https://data.gov.sg/collections/2246/view), [relative humidity](https://data.gov.sg/collections/2278/view), [rainfall](https://data.gov.sg/collections/2279/view), [wind speed](https://data.gov.sg/collections/2280/view) and [wind direction](https://data.gov.sg/collections/2281/view); the five matching real-time dataset/API pages; the official [collection API](https://guide.data.gov.sg/developer-guide/collection-apis), [datastore search API](https://guide.data.gov.sg/developer-guide/dataset-apis/search-and-filter-within-dataset), [download API](https://guide.data.gov.sg/developer-guide/dataset-apis/download-dataset), [rate limits](https://guide.data.gov.sg/developer-guide/api-overview/api-rate-limits), [Open Data Licence](https://data.gov.sg/open-data-licence), and NEA's [five-region town/area guide](https://www.nea.gov.sg/our-services/pollution-control/air-pollution/faqs).

## 3. Dataset and API inventory

| variable | route | dataset_or_collection_id | data_format | historical_coverage | record_count | data_size_bytes |
|---|---|---|---|---|---|---|
| air_temperature | annual_historical_csv | 2246 | CSV | 2016-04-15T19:13:59+08:00 to 2024-12-31T23:59:00+08:00 | 66003046 | 11594155285 |
| air_temperature | real_time_api_with_historical_date_filter | d_66b77726bbae1b33f218db60ff5861f0 | JSON | Point queries verified at 9/9 sampled dates through 2025-05-31 | NOT ENUMERATED FOR REAL-TIME API | NOT ENUMERATED FOR REAL-TIME API |
| relative_humidity | annual_historical_csv | 2278 | CSV | 2016-05-17T14:58:59+08:00 to 2024-12-31T23:59:00+08:00 | 61543826 | 10404168686 |
| relative_humidity | real_time_api_with_historical_date_filter | d_2d3b0c4da128a9a59efca806441e1429 | JSON | Point queries verified at 9/9 sampled dates through 2025-05-31 | NOT ENUMERATED FOR REAL-TIME API | NOT ENUMERATED FOR REAL-TIME API |
| rainfall | annual_historical_csv | 2279 | CSV | 2016-12-02T21:49:59+08:00 to 2024-12-31T23:55:00+08:00 | 48544256 | 9213036907 |
| rainfall | real_time_api_with_historical_date_filter | d_6580738cdd7db79374ed3152159fbd69 | JSON | Point queries verified at 9/9 sampled dates through 2025-05-31 | NOT ENUMERATED FOR REAL-TIME API | NOT ENUMERATED FOR REAL-TIME API |
| wind_speed | annual_historical_csv | 2280 | CSV | 2016-12-08T11:03:59+08:00 to 2024-12-31T23:59:00+08:00 | 54799076 | 10431199052 |
| wind_speed | real_time_api_with_historical_date_filter | d_7677738484067741bf3b56ab5d69c7e9 | JSON | Point queries verified at 9/9 sampled dates through 2025-05-31 | NOT ENUMERATED FOR REAL-TIME API | NOT ENUMERATED FOR REAL-TIME API |
| wind_direction | annual_historical_csv | 2281 | CSV | 2016-12-01T23:43:59+08:00 to 2024-12-31T23:59:00+08:00 | 54918475 | 10640707509 |
| wind_direction | real_time_api_with_historical_date_filter | d_534cf203023b51f51f879145ccc56ff9 | JSON | Point queries verified at 9/9 sampled dates through 2025-05-31 | NOT ENUMERATED FOR REAL-TIME API | NOT ENUMERATED FOR REAL-TIME API |

## 4. Variable definitions and units

| variable | measurement_definition | unit | temporal_sampling_interval_minutes | aggregation_interval | sampled_station_count_min | sampled_station_count_max |
|---|---|---|---|---|---|---|
| air_temperature | DBT 1M F | deg C | 1 | 1-minute reading | 12 | 18 |
| relative_humidity | RH 1M F | percentage | 1 | 1-minute reading | 11 | 16 |
| rainfall | TB1 Rainfall 5 Minute Total F | mm | 5 | 5-minute total | 49 | 75 |
| wind_speed | Wind Speed AVG(S)10M M1M | knots | 1 | 10-minute mean published at 1-minute resolution | 12 | 19 |
| wind_direction | Wind Dir AVG (S) 10M M1M | degrees | 1 | 10-minute mean published at 1-minute resolution | 12 | 19 |

Temperature is `DBT 1M F` in degrees Celsius; relative humidity is `RH 1M F` in percent; rainfall is a `TB1 Rainfall 5 Minute Total F` in millimetres; wind speed is a 10-minute mean published at 1-minute resolution in knots; wind direction is the corresponding 10-minute mean in degrees. These are publicly released station-level observations, not claimed raw sensor signals.

## 5. Historical coverage

| variable | historical_start | historical_bulk_end | latest_verified_point_query | annual_record_count | annual_data_size_gib |
|---|---|---|---|---|---|
| air_temperature | 2016-04-15T19:13:59+08:00 | 2024-12-31T23:59:00+08:00 | 2025-05-31T18:00:00+08:00 | 6.6003e+07 | 10.7979 |
| relative_humidity | 2016-05-17T14:58:59+08:00 | 2024-12-31T23:59:00+08:00 | 2025-05-31T18:00:00+08:00 | 6.15438e+07 | 9.68964 |
| rainfall | 2016-12-02T21:49:59+08:00 | 2024-12-31T23:55:00+08:00 | 2025-05-31T18:00:00+08:00 | 4.85443e+07 | 8.58031 |
| wind_speed | 2016-12-08T11:03:59+08:00 | 2024-12-31T23:59:00+08:00 | 2025-05-31T18:00:00+08:00 | 5.47991e+07 | 9.71481 |
| wind_direction | 2016-12-01T23:43:59+08:00 | 2024-12-31T23:59:00+08:00 | 2025-05-31T18:00:00+08:00 | 5.49185e+07 | 9.90993 |

## 6. PM2.5 overlap

| comparison | variable | overlap_start | overlap_end | rows_retained | rows_lost | percentage_retained | fully_supported_existing_rolling_folds |
|---|---|---|---|---|---|---|---|
| full_pm25_development_history | pm25 | 2014-04-01T01:00:00+08:00 | 2025-05-31T18:00:00+08:00 | 97890 | 0 | 100 | 8 |
| pm25_intersection_with_individual_weather_variable | air_temperature | 2016-04-15T20:00:00+08:00 | 2024-12-31T23:00:00+08:00 | 76372 | 21518 | 78.0182 | 6 |
| pm25_intersection_with_individual_weather_variable | relative_humidity | 2016-05-17T15:00:00+08:00 | 2024-12-31T23:00:00+08:00 | 75609 | 22281 | 77.2387 | 6 |
| pm25_intersection_with_individual_weather_variable | rainfall | 2016-12-02T22:00:00+08:00 | 2024-12-31T23:00:00+08:00 | 70826 | 27064 | 72.3526 | 6 |
| pm25_intersection_with_individual_weather_variable | wind_speed | 2016-12-08T12:00:00+08:00 | 2024-12-31T23:00:00+08:00 | 70692 | 27198 | 72.2158 | 6 |
| pm25_intersection_with_individual_weather_variable | wind_direction | 2016-12-02T00:00:00+08:00 | 2024-12-31T23:00:00+08:00 | 70848 | 27042 | 72.3751 | 6 |
| pm25_intersection_with_all_five_weather_variables | all_weather_variables | 2016-12-08T12:00:00+08:00 | 2024-12-31T23:00:00+08:00 | 70692 | 27198 | 72.2158 | 6 |
| recommended_clean_common_weather_period | recommended_all_weather_variables | 2017-01-01T00:00:00+08:00 | 2024-12-31T23:00:00+08:00 | 70128 | 27762 | 71.6396 | 6 |

No fold was redesigned. Folds 1-6 are fully inside the bulk common period. Fold 7 crosses the 2024/2025 archive boundary and fold 8 lies in 2025; they require a separately checksummed, rate-limit-aware real-time API backfill or a future official 2025 bulk release.

## 7. Timestamp semantics

| variable | route | time_fields | observation_timestamp_meaning | aggregation_label | timezone |
|---|---|---|---|---|---|
| air_temperature | annual_historical_csv | date; timestamp; update_timestamp; reading_update_timestamp | TIMESTAMP SEMANTICS NOT DOCUMENTED | 1-minute reading | Asia/Singapore (+08:00) |
| air_temperature | real_time_api | readings.timestamp; HTTP Date response header | TIMESTAMP SEMANTICS NOT DOCUMENTED | 1-minute reading | SGT query convention; response timestamps include +08:00 |
| relative_humidity | annual_historical_csv | date; timestamp; update_timestamp; reading_update_timestamp | TIMESTAMP SEMANTICS NOT DOCUMENTED | 1-minute reading | Asia/Singapore (+08:00) |
| relative_humidity | real_time_api | readings.timestamp; HTTP Date response header | TIMESTAMP SEMANTICS NOT DOCUMENTED | 1-minute reading | SGT query convention; response timestamps include +08:00 |
| rainfall | annual_historical_csv | date; timestamp; update_timestamp; reading_update_timestamp | TIMESTAMP SEMANTICS NOT DOCUMENTED | 5-minute total | Asia/Singapore (+08:00) |
| rainfall | real_time_api | readings.timestamp; HTTP Date response header | TIMESTAMP SEMANTICS NOT DOCUMENTED | 5-minute total | SGT query convention; response timestamps include +08:00 |
| wind_speed | annual_historical_csv | date; timestamp; update_timestamp; reading_update_timestamp | TIMESTAMP SEMANTICS NOT DOCUMENTED | 10-minute mean published at 1-minute resolution | Asia/Singapore (+08:00) |
| wind_speed | real_time_api | readings.timestamp; HTTP Date response header | TIMESTAMP SEMANTICS NOT DOCUMENTED | 10-minute mean published at 1-minute resolution | SGT query convention; response timestamps include +08:00 |
| wind_direction | annual_historical_csv | date; timestamp; update_timestamp; reading_update_timestamp | TIMESTAMP SEMANTICS NOT DOCUMENTED | 10-minute mean published at 1-minute resolution | Asia/Singapore (+08:00) |
| wind_direction | real_time_api | readings.timestamp; HTTP Date response header | TIMESTAMP SEMANTICS NOT DOCUMENTED | 10-minute mean published at 1-minute resolution | SGT query convention; response timestamps include +08:00 |

**TIMESTAMP SEMANTICS NOT DOCUMENTED.** Official pages document SGT/ISO 8601 and measurement labels, but do not state whether `timestamp` is interval start, interval end or an instant for every variable. Field names alone are not treated as proof.

## 8. Publication-latency evidence

| variable | publication_delay_evidence | hour_boundary_guarantee | historical_update_latency_sample_median_minutes | historical_update_latency_sample_max_minutes | sample_limit |
|---|---|---|---|---|---|
| air_temperature | WEATHER PUBLICATION LATENCY NOT DOCUMENTED | NOT DOCUMENTED | 9.5 | 28605.4 | ONE FIRST ROW PER ANNUAL DATASET; NOT A GUARANTEE |
| relative_humidity | WEATHER PUBLICATION LATENCY NOT DOCUMENTED | NOT DOCUMENTED | 9.35 | 21474.6 | ONE FIRST ROW PER ANNUAL DATASET; NOT A GUARANTEE |
| rainfall | WEATHER PUBLICATION LATENCY NOT DOCUMENTED | NOT DOCUMENTED | 9.81667 | 10091.5 | ONE FIRST ROW PER ANNUAL DATASET; NOT A GUARANTEE |
| wind_speed | WEATHER PUBLICATION LATENCY NOT DOCUMENTED | NOT DOCUMENTED | 9.43333 | 4846.13 | ONE FIRST ROW PER ANNUAL DATASET; NOT A GUARANTEE |
| wind_direction | WEATHER PUBLICATION LATENCY NOT DOCUMENTED | NOT DOCUMENTED | 9.26667 | 9665.95 | ONE FIRST ROW PER ANNUAL DATASET; NOT A GUARANTEE |

**WEATHER PUBLICATION LATENCY NOT DOCUMENTED.** The dataset pages say the APIs update every five minutes and readings are automatically published as generated, but they do not guarantee an observation-to-publication delay or availability exactly at an hourly boundary. The archived update fields allow an empirical audit, but the current values above are only one first row per annual dataset and are not a guarantee.

## 9. Scenario B compatibility

Scenario B for PM2.5 remains unchanged. Weather Scenario W2 (weather observations through `t-2`) is the conservative primary candidate. W1 (`t-1`) may be retained only as a pre-registered sensitivity after the full distribution of `reading_update_timestamp - timestamp` has been audited. A record-level rule must additionally reject any reading whose recorded update time is after issue time.

## 10. Station metadata

The sparse point samples identified 88 distinct station IDs. Coordinates were present for every sampled station; elevation was not available in the reviewed sources.

| station_id | station_name | variables_observed | latitude | longitude | coordinate_versions_sampled | name_versions_sampled |
|---|---|---|---|---|---|---|
| S06 | Paya Lebar | air_temperature;rainfall;relative_humidity;wind_direction;wind_speed | 1.3524 | 103.901 | 1 | 2 |
| S07 | Lornie Road | rainfall | 1.3415 | 103.833 | 1 | 1 |
| S08 | Upper Thomson Road | rainfall | 1.3701 | 103.827 | 1 | 1 |
| S100 | Woodlands Road | air_temperature;rainfall;relative_humidity;wind_direction;wind_speed | 1.4172 | 103.749 | 1 | 1 |
| S101 | Corporation Road | rainfall | 1.35053 | 103.713 | 1 | 1 |
| S102 | Semakau Landfill | air_temperature;rainfall;relative_humidity;wind_direction;wind_speed | 1.189 | 103.768 | 1 | 1 |
| S104 | Woodlands Avenue 9 | air_temperature;rainfall;relative_humidity;wind_direction;wind_speed | 1.44387 | 103.785 | 1 | 1 |
| S105 | Admiralty Road West | rainfall | 1.45817 | 103.795 | 1 | 1 |
| S106 | Pulau Ubin | air_temperature;rainfall;relative_humidity;wind_direction;wind_speed | 1.4168 | 103.967 | 1 | 1 |
| S107 | East Coast Parkway | air_temperature;rainfall;relative_humidity;wind_direction;wind_speed | 1.3135 | 103.963 | 1 | 1 |
| S108 | Marina Gardens Drive | air_temperature;rainfall;relative_humidity;wind_direction;wind_speed | 1.2799 | 103.87 | 1 | 1 |
| S109 | Ang Mo Kio Avenue 5 | air_temperature;rainfall;relative_humidity;wind_direction;wind_speed | 1.3764 | 103.849 | 1 | 1 |
| S11 | Choa Chu Kang Road | rainfall | 1.3746 | 103.694 | 1 | 1 |
| S110 | Serangoon North Avenue 4 | rainfall | 1.36061 | 103.87 | 1 | 1 |
| S111 | Scotts Road | air_temperature;rainfall;relative_humidity;wind_direction;wind_speed | 1.31055 | 103.837 | 1 | 1 |
| S112 | Lim Chu Kang Road | rainfall | 1.43854 | 103.701 | 1 | 1 |
| S113 | Marine Parade Road | rainfall | 1.30648 | 103.91 | 2 | 1 |
| S114 | Choa Chu Kang Avenue 4 | rainfall | 1.38 | 103.73 | 1 | 1 |
| S115 | Tuas South Avenue 3 | air_temperature;rainfall;relative_humidity;wind_direction;wind_speed | 1.29377 | 103.618 | 1 | 1 |
| S116 | West Coast Highway | air_temperature;rainfall;relative_humidity;wind_direction;wind_speed | 1.281 | 103.754 | 1 | 1 |

## 11. Station-history changes

Station membership varies across sampled dates and variables. 1 repeated station IDs had multiple sampled coordinate pairs, while 25 of 88 IDs had more than one sampled name string. These are sparse-sample findings, not proof of historical stability. The annual archives must be scanned before modelling to establish complete first/last readings, coordinate conflicts, name changes, identifier changes and long station outages.

## 12. Station-to-region mapping

No official weather-station-to-air-quality-region membership table or official air-quality-region polygon was found. The deterministic fallback maps each latest verified station coordinate to the nearest of the five official PM2.5 label coordinates returned by the data.gov.sg PM2.5 API. NEA's town/area list is used only for manual consistency review, not to override coordinates based on visual judgement.

| station_id | station_name | assigned_region | distance_to_region_reference_km | distance_margin_km | boundary_uncertainty |
|---|---|---|---|---|---|
| S06 | Paya Lebar | east | 4.40328 | 4.58452 | False |
| S07 | Lornie Road | central | 2.30762 | 2.98036 | True |
| S08 | Upper Thomson Road | central | 1.62263 | 3.76508 | False |
| S100 | Woodlands Road | north | 7.94299 | 0.625339 | True |
| S101 | Corporation Road | west | 1.67153 | 10.2028 | False |
| S102 | Semakau Landfill | south | 13.2149 | 6.37704 | False |
| S104 | Woodlands Avenue 9 | north | 4.80268 | 5.55909 | False |
| S105 | Admiralty Road West | north | 5.24317 | 6.30018 | False |
| S106 | Pulau Ubin | east | 7.27385 | 9.10074 | False |
| S107 | East Coast Parkway | east | 5.48001 | 10.482 | False |
| S108 | Marina Gardens Drive | south | 5.8669 | 4.4012 | False |
| S109 | Ang Mo Kio Avenue 5 | central | 3.876 | 1.77769 | True |
| S11 | Choa Chu Kang Road | west | 2.03818 | 12.1212 | False |
| S110 | Serangoon North Avenue 4 | central | 5.53672 | 2.2865 | True |
| S111 | Scotts Road | south | 2.4554 | 3.06232 | False |
| S112 | Lim Chu Kang Road | west | 9.0291 | 4.3602 | False |
| S113 | Marine Parade Road | east | 6.54394 | 3.57451 | False |
| S114 | Choa Chu Kang Avenue 4 | west | 4.17908 | 6.13776 | False |
| S115 | Tuas South Avenue 3 | west | 11.4981 | 10.911 | False |
| S116 | West Coast Highway | south | 7.52103 | 2.87662 | True |
| S117 | Banyan Road | west | 11.5089 | 4.78064 | False |
| S118 | Handy Road | south | 2.92788 | 4.13896 | False |
| S119 | Nicoll Highway | south | 5.21228 | 2.91339 | True |
| S120 | Holland Road | south | 1.44825 | 3.96151 | False |
| S121 | Old Choa Chu Kang Road | west | 3.03391 | 7.94782 | False |

## 13. Mapping uncertainty

29 of 88 sampled stations trigger a frozen uncertainty rule (nearest distance over 25 km or first-to-second centroid margin under 3 km). These rows require review before regional aggregation.

| station_id | station_name | assigned_region | distance_to_region_reference_km | distance_margin_km | notes |
|---|---|---|---|---|---|
| S07 | Lornie Road | central | 2.30762 | 2.98036 | nearest_second_centroid_margin_below_threshold |
| S100 | Woodlands Road | north | 7.94299 | 0.625339 | nearest_second_centroid_margin_below_threshold |
| S109 | Ang Mo Kio Avenue 5 | central | 3.876 | 1.77769 | nearest_second_centroid_margin_below_threshold |
| S110 | Serangoon North Avenue 4 | central | 5.53672 | 2.2865 | nearest_second_centroid_margin_below_threshold |
| S116 | West Coast Highway | south | 7.52103 | 2.87662 | nearest_second_centroid_margin_below_threshold |
| S119 | Nicoll Highway | south | 5.21228 | 2.91339 | nearest_second_centroid_margin_below_threshold |
| S123 | Towner Road | south | 5.06192 | 0.729752 | nearest_second_centroid_margin_below_threshold |
| S201 | Clementi Park | south | 6.61095 | 0.39083 | nearest_second_centroid_margin_below_threshold |
| S202 | S202 | south | 7.08301 | 1.24658 | nearest_second_centroid_margin_below_threshold |
| S204 | S204 | north | 7.17126 | 0.871104 | nearest_second_centroid_margin_below_threshold |
| S213 | Coronation Walk | south | 3.35911 | 0.493309 | nearest_second_centroid_margin_below_threshold |
| S214 | Tanjong Rhu | south | 7.00054 | 2.0683 | nearest_second_centroid_margin_below_threshold |
| S215 | Geylang East Central | east | 6.55093 | 1.79037 | nearest_second_centroid_margin_below_threshold |
| S218 | Bukit Batok Street 34 | west | 5.69285 | 2.06205 | nearest_second_centroid_margin_below_threshold |
| S219 | Yio Chu Kang Road | central | 6.75925 | 0.742429 | nearest_second_centroid_margin_below_threshold |
| S221 | Hougang Avenue 1 | east | 5.46059 | 2.41886 | nearest_second_centroid_margin_below_threshold |
| S230 | West Coast Road | south | 6.20999 | 2.53528 | nearest_second_centroid_margin_below_threshold |
| S35 | Old Toh Tuck Road | west | 6.75226 | 0.905584 | nearest_second_centroid_margin_below_threshold |
| S36 | Upper Serangoon Road | central | 5.50843 | 1.41717 | nearest_second_centroid_margin_below_threshold |
| S40 | Mandai Lake Road | north | 3.70158 | 2.52545 | nearest_second_centroid_margin_below_threshold |
| S43 | Kim Chuan Road | east | 6.11859 | 1.66411 | nearest_second_centroid_margin_below_threshold |
| S50 | Clementi Road | central | 5.4752 | 0.908957 | nearest_second_centroid_margin_below_threshold |
| S55 | Buangkok Green | east | 6.67972 | 1.22048 | nearest_second_centroid_margin_below_threshold |
| S64 | Bukit Panjang Road | central | 7.1973 | 0.0615464 | nearest_second_centroid_margin_below_threshold |
| S66 | Kranji Way | north | 9.58382 | 0.321114 | nearest_second_centroid_margin_below_threshold |
| S78 | Poole Road | east | 7.83451 | 0.119024 | nearest_second_centroid_margin_below_threshold |
| S88 | Toa Payoh North | central | 3.53282 | 2.54526 | nearest_second_centroid_margin_below_threshold |
| S90 | Bukit Timah Road | south | 2.585 | 1.66939 | nearest_second_centroid_margin_below_threshold |
| S900 | Seletar Aerospace View | north | 5.5017 | 2.74499 | nearest_second_centroid_margin_below_threshold |

## 14. Regional aggregation candidates

| variable | aggregation_rule | minimum_station_count | missingness_behaviour | selection_status |
|---|---|---|---|---|
| air_temperature | regional_station_mean | 2 | return missing when fewer than two stations | CANDIDATE_NOT_MODEL_SELECTED |
| air_temperature | regional_station_median | 2 | return missing when fewer than two stations | CANDIDATE_NOT_MODEL_SELECTED |
| relative_humidity | regional_station_mean | 2 | return missing when fewer than two stations | CANDIDATE_NOT_MODEL_SELECTED |
| relative_humidity | regional_station_median | 2 | return missing when fewer than two stations | CANDIDATE_NOT_MODEL_SELECTED |
| rainfall | mean_of_station_hourly_sums | 2 | preserve observed zero separately from missing | CANDIDATE_NOT_MODEL_SELECTED |
| rainfall | median_of_station_hourly_sums | 2 | preserve observed zero separately from missing | CANDIDATE_NOT_MODEL_SELECTED |
| rainfall | maximum_station_hourly_sum | 1 | missing only when no valid station | CANDIDATE_NOT_MODEL_SELECTED |
| rainfall | recent_rain_indicator | 1 | missing when no valid station; never coerce missing to zero | CANDIDATE_NOT_MODEL_SELECTED |
| rainfall | sum_across_stations | 2 | not approved | REJECTED |
| wind_speed | regional_station_mean | 2 | return missing when fewer than two stations | CANDIDATE_NOT_MODEL_SELECTED |
| wind_speed | regional_station_median | 2 | return missing when fewer than two stations | CANDIDATE_NOT_MODEL_SELECTED |
| wind_direction | circular_sine_cosine_resultant | 2 | exclude calm/missing direction pairs; return resultant magnitude and coverage count | CANDIDATE_NOT_MODEL_SELECTED |

No aggregation was selected from model performance. Ordinary arithmetic averaging of wind-direction degrees is prohibited; use sine/cosine circular components and resultant magnitude.

## 15. Missingness

| variable | expected_observations | missing_count | missing_percentage |
|---|---|---|---|
| air_temperature | 135 | 0 | 0 |
| rainfall | 562 | 0 | 0 |
| relative_humidity | 126 | 0 | 0 |
| wind_direction | 125 | 0 | 0 |
| wind_speed | 125 | 0 | 0 |

This is sparse point-sample evidence only. Source nulls, omitted station records, missing timestamps, inserted regularisation rows and insufficient-station aggregates remain separate categories. Observed zero rainfall remains distinct from missing rainfall.

## 16. Long gaps

Long-gap counts and durations are **not established** by sparse point samples. A streaming scan of the checksummed annual CSV files is a blocking condition before any weather-enhanced training. The annual dataset pages themselves warn that records may be missing.

## 17. Invalid or conflicting data

Sample checks reject non-numeric/non-finite readings, humidity outside 0-100%, negative rainfall or wind speed, and direction outside 0-360 degrees. Extreme but physically possible temperature, rain and wind are not automatically labelled invalid. Coordinate and name version changes are flagged rather than silently reconciled.

## 18. Retrieval reproducibility

Every request endpoint/parameter set, retrieval timestamp, response-header file, body/header checksum, byte count, sampled record count and sampled schema is indexed in `reports/tables/weather_sample_response_inventory.csv`; every completed or excluded audit file is checksummed in `reports/tables/weather_audit_file_inventory.csv`. The immutable bodies and headers are preserved under `data\audit\weather_samples\20260715T181500+0800`. The annual bulk files were not downloaded during this initial gate because their combined size is approximately 48.69 GiB. The public API limits documented by data.gov.sg materially affect a 2025 backfill.

## 19. Licence

All reviewed sources are published under the Singapore Open Data Licence. The audit retains official URLs and does not use Kaggle, GitHub mirrors or commercial weather sites as authoritative data.

## 20. Variable-level decisions

| variable | decision | approved_date_range | approved_information_cutoff | approved_aggregation_rule |
|---|---|---|---|---|
| air_temperature | CONDITIONALLY APPROVED | 2017-01-01T00:00:00+08:00 to 2024-12-31T23:00:00+08:00 | W2 observations through t-2; W1 sensitivity only after latency audit | regional_station_median (primary candidate) |
| relative_humidity | CONDITIONALLY APPROVED | 2017-01-01T00:00:00+08:00 to 2024-12-31T23:00:00+08:00 | W2 observations through t-2; W1 sensitivity only after latency audit | regional_station_median (primary candidate) |
| rainfall | CONDITIONALLY APPROVED | 2017-01-01T00:00:00+08:00 to 2024-12-31T23:00:00+08:00 | W2 observations through t-2; W1 sensitivity only after latency audit | mean/max of per-station hourly sums plus recent-rain indicator |
| wind_speed | CONDITIONALLY APPROVED | 2017-01-01T00:00:00+08:00 to 2024-12-31T23:00:00+08:00 | W2 observations through t-2; W1 sensitivity only after latency audit | regional_station_median in knots |
| wind_direction | CONDITIONALLY APPROVED | 2017-01-01T00:00:00+08:00 to 2024-12-31T23:00:00+08:00 | W2 observations through t-2; W1 sensitivity only after latency audit | circular sine/cosine mean plus resultant magnitude |

## 21. Recommended common modelling period

Use `2017-01-01T00:00:00+08:00` to `2024-12-31T23:00:00+08:00` as the clean candidate common modelling period. The exact source intersection begins at `2016-12-08T12:00:00+08:00`, but the partial 2016 year is excluded from the recommended candidate window to keep annual acquisition and comparison boundaries reproducible. This is a coverage decision, not a performance-selected window. Do not silently discard earlier PM2.5 history; compare PM2.5-only and weather-eligible rows transparently.

## 22. Expected effect on rolling folds

Exactly 6 existing rolling folds are fully supported by the common annual archive. No fold is redesigned here. Folds 7-8 remain conditional on a reproducible 2025 acquisition route.

## 23. RQ1 and RQ3 feasibility

| research_question | current_testability | evidence | limitation | recommended_wording |
|---|---|---|---|---|
| RQ1 | PARTIALLY TESTABLE | All five official weather variables overlap six complete existing validation folds in the bulk 2017-2024 period | Folds extending into 2025 lack annual bulk archives; no weather model has been run | Does a leakage-safe multi-source feature set improve 1-, 3- and 6-hour regional PM2.5 forecasts over persistence during the verified common weather period? |
| RQ3 | PARTIALLY TESTABLE | Meteorological groups can be ablated against PM2.5 history on the restricted common period | Interpretation is predictive association only; coverage, latency and mapping conditions apply | During the verified common period, do approved meteorological observations add measurable predictive value beyond own- and cross-region PM2.5 history? |

The questions are not answered by this task. They remain partially testable under the restricted verified period.

## 24. Risks

Primary risks are 2016-2024-only bulk coverage, multi-gigabyte ingestion, undocumented exact latency and interval semantics, revision without a revision ledger, station churn, centroid-mapping uncertainty, and incomplete archive-scale missingness evidence.

## 25. Scope and schedule impact

Estimated Phase 3.3 preparation is 4-7 working days: 1-2 days for resumable bulk acquisition/checksums, 1-2 days for streaming hourly aggregation and full QC, one day for mapping review, and 1-2 days for leakage tests and fold-compatible feature tables. Storage should budget roughly twice the source size during transformation (about 80-100 GiB transient, reducible with streaming and compressed derived outputs). This remains feasible inside an 11-week project only if all five variables share one ingestion framework and no proxy/deep-learning scope is added.

## 26. Recommended Phase 3.3 plan

1. Download only the 2017-2024 approved annual files with immutable checksums and resumable retrieval.
2. Stream them into audit-only hourly station summaries while retaining timestamps and update timestamps.
3. Produce complete station lifecycle, duplicate, missingness, gap, unit and latency tables.
4. Freeze and review the centroid mapping plus uncertainty rows.
5. Re-run this gate; only then may a weather feature table or model be built.
6. Treat 2025 API backfill as a separately versioned decision after measuring call volume, rate limits and reproducibility.

## 27. Non-causal interpretation boundary

Any later weather feature effect is a model-associated predictive association. It is not emissions mass, a pollution-source share or causal source apportionment.

## Verified facts

The official sources, identifiers, units, sampled schemas, station coordinates, annual sizes/counts, SGT format and common overlap above are evidence-backed.

## Evidence-backed recommendations

Use the restricted common period, W2 information cutoff, record-level update-time filtering, deterministic centroid mapping with uncertainty flags, and circular wind aggregation.

## Assumptions

Nearest official label centroid is a fallback approximation to region membership. W2 is a conservative engineering assumption, not an official latency statement.

## Unresolved questions

Full missingness/long-gap distributions, complete station lifecycle, 2025 bulk reproducibility, interval boundary semantics and guaranteed publication latency remain unresolved.

## Implementation consequences

Do not train weather models. Proceed only with immutable bulk acquisition and full QC, then rerun the gate.

## Decision table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Conditional weather-data route | Five official collections/APIs and restricted overlap | Current-only API forwarding | Missingness/latency/mapping uncertainty | Bulk QC required before modelling |
| W2 primary cutoff | Five-minute publication statement but no guaranteed latency | Assume zero latency or choose by validation score | Conservative loss of recency | Weather features no newer than t-2 |
| Nearest-centroid fallback | Official coordinates; no official polygon/membership table found | Visual/manual assignment | Boundary ambiguity | Freeze mapping and review flagged rows |
| No model training now | Gate requirements not fully met | Proceed on sparse samples | Leakage and selection bias | Stop after gate verdict |

Immutable PM2.5 raw checksum verified without reading values: `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.
