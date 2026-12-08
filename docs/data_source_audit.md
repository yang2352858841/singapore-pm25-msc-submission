# Data Source Audit

Last verified: 2026-07-15 (Phase 3.2 historical-weather collections, APIs, schemas, sampled coverage, units and retrieval routes rechecked; historical PM2.5 metadata last rechecked 2026-07-13).

This audit records currently verified sources and the remaining checks required before any connector is finalised. It uses official Singapore sources first and marks unresolved details explicitly.

## Verified Facts

1. data.gov.sg dataset pages identify government agency websites and link the datasets to NEA, the National Environment Agency [2]-[9].
2. The Singapore Open Data Licence permits broad reuse but requires attribution, prohibits implying official endorsement, and disclaims warranties on accuracy, completeness, reliability, continued availability and timeliness [10].
3. The official historical 1-hour PM2.5 dataset is `Historical 1-hr PM2.5`, dataset id `d_6c0d5fc34838b12472475fdb73c0af29`, covering Apr 2014 to May 2026, last updated 2026-06-15, with CSV file `Historical1hrPM2.5.csv` and 106.7K rows [2].
4. The historical PM2.5 page describes the data as historical regional 1-hour PM2.5 measured in ug/m3 and shows five region columns: North, South, East, West and Central [2].
5. The current PM2.5 API dataset is `PM2.5`, dataset id `d_e1058d6974c877257e32048ab128ad83`, with data from Feb 2016 to Jul 2026 and an update-frequency statement of every 15 minutes on the dataset page [3].
6. The real-time API guide documents `GET https://api-open.data.gov.sg/v2/real-time/api/pm25`, optional `date`, optional `paginationToken`, `regionMetadata`, `timestamp`, `updatedTimestamp`, and `readings.pm25_one_hourly` fields. It also says PM2.5 readings are updated hourly from NEA [3].
7. The realtime weather collection id is `1459`; it states that NEA provides APIs for temperature, humidity, precipitation and wind at up to one-minute intervals and that data are station-level [4].
8. Air temperature dataset id `d_66b77726bbae1b33f218db60ff5861f0` covers May 2016 to Jul 2026, updates every 5 minutes, and provides minute-by-minute station-level readings [5].
9. Rainfall dataset id `d_6580738cdd7db79374ed3152159fbd69` covers Dec 2016 to Jul 2026, updates every 5 minutes, and provides station-level precipitation readings [6].
10. Relative humidity dataset id `d_2d3b0c4da128a9a59efca806441e1429` covers Nov 2016 to Jul 2026, updates every 5 minutes, and provides station-level readings [7].
11. Wind direction dataset id `d_534cf203023b51f51f879145ccc56ff9` covers Nov 2016 to Jul 2026, updates every 5 minutes, and states that wind observations refer to mean wind over 10 minutes, available at 1-minute resolution [8].
12. Wind speed dataset id `d_7677738484067741bf3b56ab5d69c7e9` covers Dec 2016 to Jul 2026, updates every 5 minutes, and gives the same 10-minute mean-wind note [9].
13. LTA DataMall Traffic Speed Bands V4 returns current traffic speeds on expressways and arterial roads in speed bands, updates every 5 minutes, and requires an AccountKey in the LTA API guide [18]. No long historical archive suitable for core modelling was verified.
14. On 2026-07-13, the official historical PM2.5 page still reported the same dataset id, agency, Apr 2014-May 2026 coverage, 2026-06-15 update date, 106.7K-row/3 MB CSV, five regional fields, µg/m3 unit and Open Data Licence. No difference from the 2026-07-10 pre-ingestion metadata was found [2], [10].

## Source Register

| Source | Role | Access method | Auth | Time zone and timestamps | Units | Spatial structure | Temporal resolution and coverage | Missingness/revision note | Licence/terms | Forecast-time availability |
|---|---|---|---|---|---|---|---|---|---|---|
| Historical 1-hr PM2.5, data.gov.sg dataset `d_6c0d5fc34838b12472475fdb73c0af29` [2] | Primary training/evaluation target | CSV download and datastore search API | Public; API key recommended for higher limits per data.gov.sg docs [19] | Displayed timestamps such as `1/4/2014 1:00`; timezone must be confirmed as SGT during ingestion | ug/m3 | Five regions: north, south, east, west, central | Hourly; Apr 2014-May 2026; last updated 2026-06-15 | Dataset page shows 0.0% null in displayed columns; text data type requires parsing audit | Singapore Open Data Licence [10] | Historical only; safe for modelling after timestamp alignment |
| Current PM2.5 API `d_e1058d6974c877257e32048ab128ad83` [3] | Optional latest-observation/demo input only | `GET /v2/real-time/api/pm25` | API docs show `x-api-key`; platform overview says testing can be without key [3], [19] | Query date in SGT; sample response has UTC-like `timestamp` and +08:00 `updatedTimestamp` | ug/m3 | National and five regional readings plus region metadata | Dataset page says every 15 minutes; API guide says hourly from NEA | Actual latency and outage behaviour not yet measured | Singapore Open Data Licence [10] | Latest observations only; must not be passed through as project forecast |
| Air Temperature API `d_66b77726bbae1b33f218db60ff5861f0` [5] | Candidate weather feature | Real-time API specs, date queries to be verified | Same data.gov.sg API policy | Must verify timestamp field and SGT interpretation | Not shown in page text; likely degrees C but must verify from API spec before coding | Weather-station level | Minute-by-minute, update every 5 minutes; May 2016-Jul 2026 | Gaps possible; data subject to later correction; local siting can affect readings | Singapore Open Data Licence [10] | Use only observations with source time <= issue_time |
| Rainfall API `d_6580738cdd7db79374ed3152159fbd69` [6] | Candidate weather feature | Real-time API specs, date queries to be verified | Same data.gov.sg API policy | Must verify timestamp field and SGT interpretation | Not shown in page text; must verify before coding | Weather-station level | Updated every 5 minutes; Dec 2016-Jul 2026 | Gaps possible; data subject to correction; local siting can affect readings | Singapore Open Data Licence [10] | Aggregate past-only to hourly sum/max |
| Relative Humidity API `d_2d3b0c4da128a9a59efca806441e1429` [7] | Candidate weather feature | Real-time API specs, date queries to be verified | Same data.gov.sg API policy | Must verify timestamp field and SGT interpretation | Not shown in page text; likely percent but must verify | Weather-station level | Minute-by-minute, update every 5 minutes; Nov 2016-Jul 2026 | Gaps possible; data subject to correction; local siting can affect readings | Singapore Open Data Licence [10] | Use only past/current observations |
| Wind Direction API `d_534cf203023b51f51f879145ccc56ff9` [8] | Candidate dispersion feature | Real-time API specs, date queries to be verified | Same data.gov.sg API policy | Must verify timestamp field and SGT interpretation | Not shown in page text; likely degrees but must verify | Weather-station level | 1-minute resolution, 10-minute mean wind; update every 5 minutes; Nov 2016-Jul 2026 | Gaps possible; data subject to correction; local siting can affect readings | Singapore Open Data Licence [10] | Encode sin/cos after issue-time filtering |
| Wind Speed API `d_7677738484067741bf3b56ab5d69c7e9` [9] | Candidate dispersion feature | Real-time API specs, date queries to be verified | Same data.gov.sg API policy | Must verify timestamp field and SGT interpretation | Not shown in page text; must verify | Weather-station level | 1-minute resolution, 10-minute mean wind; update every 5 minutes; Dec 2016-Jul 2026 | Gaps possible; data subject to correction; local siting can affect readings | Singapore Open Data Licence [10] | Use only observations available by issue time |
| Historical 24-hr PSI `d_b4cf557f8750260d229c49fd768e11ed` [20] | Context only, not core target | CSV download and datastore search API | Public; API key recommended for higher limits | Displayed hourly regional rows; timezone must be confirmed | PSI index | Five regions | Apr 2014-May 2026; last updated 2026-06-15 | Text data type requires parsing audit | Singapore Open Data Licence [10] | Contextual comparison only |
| LTA Traffic Speed Bands V4 [18] | Optional/stretch proxy only | LTA DataMall API | AccountKey required | Timestamp details must be verified if used | Speed bands, km/h min/max | Road links | Current speeds, update every 5 minutes | No official long historical archive verified | LTA DataMall terms, not yet fully audited | Excluded from core because historical alignment is unverified |

## Evidence-Backed Recommendations

1. Freeze Historical 1-hr PM2.5 as the core target source.
2. Build the first model-development dataset from PM2.5 alone before adding station-level weather.
3. Treat the current PM2.5 API as optional demo/latest observation only.
4. Do not include traffic in Phase 2 or Phase 3 unless a legally usable, timestamped archive is verified.
5. Do not hardcode units for weather variables until the API specs/response samples are inspected.
6. Store licence attribution in README, docs and later dashboard.

## Assumptions

1. data.gov.sg historical tabular datasets use Singapore local reporting time unless API metadata proves otherwise.
2. Weather APIs can be queried historically across their stated coverage periods, but connector implementation must verify date queries and pagination.
3. Automated weather instrument gaps are expected and should be represented through missingness flags, not silently discarded.

## Unresolved Questions

1. PM2.5 current API update cadence conflict: 15-minute dataset page versus hourly API guide.
2. Weather API response schemas, exact units and station metadata need API-spec verification.
3. Historical weather query limits and rate limits need a dry-run connector audit.
4. Historical PM2.5 revision policy beyond "last updated" is not described on the dataset page.
5. Region boundaries are given as town-centre/area lists in NEA FAQ, not as machine-readable polygons; mapping weather stations to regions remains a methodological choice.

## Implementation Consequences

1. Put dataset ids, endpoints and units in `configs/data_sources.yaml` only after connector-level verification.
2. Keep immutable raw snapshots under `data/raw/` and record checksums.
3. Create a `source_time` and `retrieved_at` field for every observation.
4. Add a source freshness field to forecast outputs.
5. Add station coverage counts and missingness flags to weather feature groups.

## Decision Table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Use `Historical 1-hr PM2.5` as core target. | Official dataset coverage, regions and unit verified [2]. | Current API as target source. | Historical dataset only updated periodically. | Download/version historical CSV for model development. |
| Use current PM2.5 API only for latest observations. | API exists and returns current/date-filtered readings [3]. | API-forwarded forecast. | Cadence discrepancy and possible outage. | Dashboard later separates official observation from project forecast. |
| Treat weather as Phase 3 feature group. | Station-level coverage exists but gaps/corrections are documented [4]-[9]. | Weather-first modelling. | Mapping and missingness could dominate effort. | Build PM2.5-only backbone first. |
| Exclude LTA traffic from core. | LTA guide says current speeds, 5-minute update and AccountKey [18]. | Traffic as mandatory predictor. | No verified long aligned archive. | Keep traffic as optional stretch only. |
| Attribute all official data under Singapore Open Data Licence. | Licence requires acknowledgement and no official-status implication [10]. | Omit attribution until final report. | Licence non-compliance. | Add attribution to docs/README/dashboard later. |

## 2026-07-15 Phase 3.2 historical-weather verification addendum

### Verified facts

- NEA/data.gov.sg exposes official annual CSV collections for air temperature (`2246`), relative humidity (`2278`), rainfall (`2279`), wind speed (`2280`) and wind direction (`2281`). Each reviewed collection contains nine annual child datasets covering part of 2016 through 2024.
- Datastore count responses across the 45 annual datasets enumerate 285,808,679 station-reading records and collection metadata reports approximately 48.69 GiB in total. The archives were not downloaded during the gate.
- The matching real-time APIs accept historical date/date-time queries. Exact point queries were verified at nine pre-holdout dates from 2017 through `2025-05-31T18:00:00+08:00`; a daily query returns paginated results.
- Verified measurement labels and units are: `DBT 1M F` in `deg C`, `RH 1M F` in `percentage`, `TB1 Rainfall 5 Minute Total F` in `mm`, `Wind Speed AVG(S)10M M1M` in `knots`, and `Wind Dir AVG (S) 10M M1M` in `degrees`.
- Annual records expose station identifiers, names, coordinates, values and `timestamp`, `update_timestamp` and `reading_update_timestamp` fields. Every coordinate in the sparse multi-year sample falls within the frozen Singapore plausibility bounds.
- Official pages state five-minute API updates and possible later correction, but do not guarantee observation-to-publication delay or availability at an exact hour boundary. **WEATHER PUBLICATION LATENCY NOT DOCUMENTED.**
- Official pages document SGT/ISO 8601 and measurement intervals, but do not establish whether every timestamp is an interval start, interval end or instantaneous observation. **TIMESTAMP SEMANTICS NOT DOCUMENTED.**
- No official weather-station-to-air-quality-region membership table or machine-readable air-quality-region polygon was found. The reproducible fallback uses the nearest of the five official PM2.5 label coordinates; 29 of 88 sampled stations meet a frozen boundary-uncertainty rule.
- The exact all-variable archive intersection is `2016-12-08T12:00:00+08:00` through `2024-12-31T23:00:00+08:00`. The clean candidate modelling period is 2017-2024 and fully contains six of the eight existing rolling folds.

Official source pages: [air temperature](https://data.gov.sg/collections/2246/view), [relative humidity](https://data.gov.sg/collections/2278/view), [rainfall](https://data.gov.sg/collections/2279/view), [wind speed](https://data.gov.sg/collections/2280/view), [wind direction](https://data.gov.sg/collections/2281/view), [collection API](https://guide.data.gov.sg/developer-guide/collection-apis), [dataset download API](https://guide.data.gov.sg/developer-guide/dataset-apis/download-dataset), [API rate limits](https://guide.data.gov.sg/developer-guide/api-overview/api-rate-limits), and [Singapore Open Data Licence](https://data.gov.sg/open-data-licence).

### Evidence-backed recommendations

- Assign `CONDITIONAL GO` to all five variables for immutable bulk acquisition and full quality-control preparation only.
- Use Weather Scenario W2 (observations through `t-2`) as the primary conservative candidate while publication latency remains undocumented. Keep W1 (`t-1`) as a pre-registered sensitivity only after archive-scale latency analysis.
- Use the clean 2017-2024 common period for the next acquisition/QC gate. Do not redesign folds or select dates by forecast performance.
- Freeze the deterministic nearest-centroid mapping and review all uncertainty flags before regional aggregation. Do not override assignments after viewing model performance.

### Assumptions and unresolved questions

- W2 is a conservative engineering assumption, not an official latency statement.
- Nearest-centroid assignment approximates membership and is not an official region boundary.
- Complete missingness, long gaps, duplicates, station activation/retirement, coordinate history, name changes and record-level publication-latency distributions remain unresolved until the annual archives are checksummed and scanned.
- Reproducible 2025 backfill remains unresolved; folds 7-8 are not supported by the current annual archive route.

### Implementation consequences

- Phase 3.3 is approved only for checksummed 2017-2024 acquisition, streaming QC, station-history audit, mapping review and a repeated gate.
- Weather feature generation and weather-enhanced model training are not approved yet.
- RQ1 and RQ3 remain partially testable over the verified restricted common period; neither is answered by this source gate.

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Conditional route for all five variables | Official annual collections, exact schemas/units, coordinates and six supported folds | Treat real-time responses as a fabricated bulk archive | Full missingness and 2025 coverage unresolved | Bulk QC gate must pass before modelling |
| W2 primary weather cutoff | Five-minute publication statement but no guaranteed delay | Assume zero latency or choose cutoff by validation score | Conservative loss of recency | Weather inputs no newer than `t-2` |
| Nearest-centroid fallback | Official station coordinates and PM2.5 label coordinates; no official polygon found | Manual visual assignment | 29 sampled stations are boundary-uncertain | Freeze and review mapping before aggregation |
