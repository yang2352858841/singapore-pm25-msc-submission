# Phase 5A-P0.1 — Historical Availability / Update-Provenance Resolution

Project: **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**  
Subtitle: **Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**  
Audit date: 2026-09-04 (Asia/Singapore)  
Scope: official-source research and schema audit only; no acquisition, bridge
experiment, model work, frozen-evidence modification, or final-holdout access

## Executive decision

The 2025–2026 official Singapore weather observations cannot currently be
reconstructed with evidence equivalent to the frozen development
issue-time-availability rule.

- **Route A — Authoritative historical archive:** `NOT CURRENTLY AVAILABLE`.
- **Route B — Versioned real-time history:** `NOT AVAILABLE` through the
  supported public interfaces reviewed.
- **Route C — Development-period bridge semantics:** needed only as a proposed,
  separately authorised development experiment; it was not run.
- **Acquisition:** not authorised.
- **Weather-enhanced final evaluation:** remains blocked.
- **Final holdout:** `SEALED`; it was not accessed or scored.

The strongest evidence is the combination of (1) all five current historical
collections still ending at 2024, (2) the documented and live real-time schemas
exposing observation timestamps but no record update/publication/revision
timestamp, and (3) the supported public dataset APIs and Dataset History feature
not providing an old-version or historical-as-of retrieval mechanism.

## 1. Frozen availability semantics traced from repository evidence

This audit does not redefine the timing gate. The frozen development contract
is:

```text
weather hour: Asia/Singapore, left-labelled [H,H+1)
weather_hour_end <= issue_time - 2h
every contributing observation timestamp <= issue_time - 2h
usable nonnegative reading_update_timestamp <= issue_time
```

For an on-the-hour issue, the newest eligible weather-hour label is therefore
`issue_time - 3h`. A missing, malformed, or negative record update timestamp
fails closed. Retrieval time is not a substitute.

The 2017–2024 annual CSV route contains both `update_timestamp` and
`reading_update_timestamp`. The frozen feature path used record-level
`reading_update_timestamp` to reject post-issue revisions and resolve eligible
conflicts. The field is not claimed to be an officially guaranteed public-release
timestamp; it is nevertheless the recorded per-reading provenance used by the
frozen development pipeline. Phase 5A must preserve an equivalent test rather
than silently weaken it.

## 2. Official-source audit

### 2.1 Route A — annual/bulk historical collections

Live collection-metadata requests on 2026-09-04 returned nine children for each
of the five NEA collections. Every collection's latest child remains its 2024
annual dataset:

| Variable | Collection | Published children | Latest child | Route A status |
|---|---:|---:|---|---|
| Air temperature | `2246` | 9 | 2024 | No 2025/2026 archive |
| Relative humidity | `2278` | 9 | 2024 | No 2025/2026 archive |
| Rainfall | `2279` | 9 | 2024 | No 2025/2026 archive |
| Wind speed | `2280` | 9 | 2024 | No 2025/2026 archive |
| Wind direction | `2281` | 9 | 2024 | No 2025/2026 archive |

The official collection pages independently show the same 2016–2024 child
range and state that timestamps are SGT ISO 8601 [1]–[5]. The 2024 annual files
retain the 12-column schema, including `Update Timestamp` and
`Reading Update Timestamp` [6].

NEA/MSS separately publishes historical **daily** records and says those records
are updated by the tenth of the month [7]. That route is not equivalent: it is
daily climate data rather than the required one-/five-minute station
observations, and it does not expose the per-reading provenance needed by
`LATENCY_T_MINUS_2`. NEA also offers extraction/preparation of other climate
data by enquiry, potentially for a fee [8], but the public page does not state
that a 2025/2026 native-cadence archive with record update timestamps is
available.

**Route A verdict: `NOT CURRENTLY AVAILABLE`.** A suitable official archive may
become available later or may be obtainable from NEA, but neither possibility
is established by current public evidence.

### 2.2 Current real-time response schemas

The five official API dataset pages cover the required dates, describe
five-minute publication/update frequency, warn of gaps, and state that data may
be corrected subsequently [9]–[13]. This proves observational coverage and
revision risk; it does not prove historical availability at each forecast issue
time.

The current embedded OpenAPI specification and live point responses were
inspected for every variable. All five live responses had the same provenance-
relevant structure:

```text
top level: code, data, errorMsg
data: stations, readings, readingType, readingUnit
station: id, deviceId, name, location
reading: timestamp, data
reading datum: stationId, value
daily pages only: paginationToken when another page exists
```

No reviewed schema exposed any of:

```text
reading_update_timestamp
update_timestamp / updated_at
created_at
publish time
ingestion time
revision time
record version
dataset version attached to a reading
response generation time with historical-availability meaning
```

The official dataset-metadata endpoint does expose dataset-level `createdAt`
and `lastUpdatedAt`. Those fields describe the API dataset resource, not an
individual station reading or the historical time at which a returned value
became visible. They cannot be joined to individual revisions.

A live HTTP response exposed a standard `Date` header and request/tracing IDs,
but no `Last-Modified`, `ETag`, or record-version header. The HTTP `Date` was the
2026 retrieval time. It cannot prove what was returned at an earlier 2025/2026
issue time.

### 2.3 Timestamp classification

| Timestamp/provenance concept | Current source field | Meaning for this gate |
|---|---|---|
| Observation time | `data.readings[].timestamp` | When the weather observation is labelled; necessary but insufficient |
| Record update/publication time | None | Required by the frozen gate; unresolved |
| Dataset-level update time | Dataset metadata `lastUpdatedAt` | Metadata/API-resource update only; not record-level availability |
| Request/retrieval time | HTTP `Date`, local request time, request IDs | Time of retrospective retrieval; forbidden as publication proxy |
| Revision/version identity | None attached to readings | Cannot reconstruct which value was visible as of an issue time |

## 3. Dataset versioning and snapshot capability

The current data.gov.sg developer guide lists supported dataset operations for
row search/listing, current-dataset download, current dataset metadata, and
dataset listing [14]. The download flow initiates and polls an export for the
specified current `datasetId`; it documents filters but no version ID or
historical-as-of parameter [15]. The metadata API returns the current metadata
for a dataset and likewise documents no revision selector [16].

Data.gov.sg introduced **Dataset History** in September 2025. The official
release note describes it as a way to see dataset update/upload timestamps [17].
The current public interface was also inspected: its update-history table
renders sequence number, date, and time from ingestion-history `updatedAt`
values. It provides no old-file selection, download action, snapshot identifier,
row diff, or historical-as-of query. The real-time weather pages do not expose a
record revision history.

Accordingly, the reviewed supported interfaces provide no mechanism to:

- retrieve an older real-time response version;
- query the weather API "as of" a historical issue time;
- list revisions of an individual station reading;
- download an immutable 2025/2026 native-cadence snapshot containing equivalent
  record update provenance; or
- reproduce what a caller would have received at a past forecast issue time.

This is a bounded source-audit conclusion: no **supported public capability was
found as of 2026-09-04**. An undocumented internal capability is not evidence and
cannot pass the scientific gate.

**Route B verdict: `NOT AVAILABLE`.** Current response bodies can be checksummed
now, but that would freeze only the value retrieved now, not its historical
issue-time state.

## 4. Route comparison

| Route | Provenance result | Issue-time reconstruction | Scientific decision |
|---|---|---|---|
| A — authoritative historical archive | Equivalent fields exist only in published 2017–2024 annual files; no 2025/2026 child exists | No | `NOT CURRENTLY AVAILABLE` |
| B — versioned real-time history | Observation time exists; per-record update/version and as-of retrieval do not | No | `NOT AVAILABLE` |
| C — development-period bridge semantics | Both frozen update-aware and degraded observation-only semantics can be computed on 2017–2024 | Development comparison only | `PROPOSED ONLY`; separate authorisation required |

The machine-readable route assessment is in
`reports/tables/phase5a_update_provenance_routes.csv`.

## 5. Proposed Route C bridge study — not executed

Route C cannot repair missing 2025/2026 provenance. Its only legitimate purpose
would be to measure, on the frozen 2017–2024 **development archive**, the impact
of replacing:

```text
record-level update-aware LATENCY_T_MINUS_2
```

with:

```text
observation-time-only strict T_MINUS_2
```

If separately authorised, the study must be frozen before execution and must:

1. use development rows only and retain the sealed holdout exclusion;
2. compare identical issue times, regions, horizons, folds, PM2.5 rows, model
   configurations, seeds, and aggregation rules;
3. measure row-level/native-record eligibility disagreement, station-hour and
   region-hour coverage changes, and every reason for disagreement;
4. report `FG_WIND` versus `FG0_PM25` development MAE differences, RMSE,
   persistence skill, and fold stability under both semantics;
5. report region-specific results, especially North's two-station failure and
   Central's frozen mapping-exclusion sensitivity;
6. report rapid-rise and high-PM2.5 subsets with support counts; and
7. determine whether any frozen candidate, regional limitation, fallback, or
   future routing conclusion would change.

Pass/fail tolerances and the consequence of a disagreement must be preregistered
in a separate authorisation. This P0.1 audit does not assume the bridge will
pass, does not run it, and does not make observation-only 2025/2026 weather
eligible for final evaluation.

## 6. Official enquiry route

Official documentation is insufficient for the four unresolved questions.
Recommended contacts are:

- data.gov.sg support form: [Contact the data.gov.sg team](https://go.gov.sg/datagov-supportform);
- dataset contact: `feedback@data.gov.sg`, shown on each official weather API
  dataset page [9]–[13]; and
- NEA/MSS climate-data enquiry: `sales_climo@nea.gov.sg`, telephone
  `+65 6241 9083` [8].

A concise enquiry has been drafted at
`reports/phase5a_official_data_enquiry_draft.md`. It was not sent.

## 7. Resolved and remaining blockers

### Resolved; do not reopen without new evidence

- **Python environment — RESOLVED:** Python 3.12.10; project `.venv` present;
  dependencies installed; `pip check` passed.
- **Weather archive portability — RESOLVED:** frozen manifest unchanged; 40/40
  files resolved; 40/40 sizes matched; archive hashes were not recomputed; the
  recorded full suite passed 203 tests.

### Remaining

1. **Update provenance:** unresolved. Neither Route A nor Route B currently
   preserves the frozen record-level issue-time test.
2. **Storage:** still below the predeclared safe start floor. Read-only status on
   2026-09-04 was 63.99 GiB free on D:, below the 70 GiB minimum and 75 GiB
   recommended floor. The prior 15–20 GiB peak estimate is unchanged because no
   new acquisition route was found.

The route-specific request ledger, checksum container, normaliser, QC scan, and
new manifest are future acquisition controls rather than work authorised by
P0.1. They should be designed only after a scientifically eligible route is
known.

## 8. Decision logic and authorisation

Route A does not currently provide equivalent 2025/2026 authoritative
provenance. Route B does not provide reproducible historical-as-of semantics.
The required `ELSE` branch therefore applies:

```text
Phase 5A weather-enhanced final evaluation remains blocked.
Route C may be proposed for development only under separate authorisation.
```

The development value previously observed for `FG_WIND` does not weaken this
gate. Bulk weather acquisition is not authorised by this audit.

## 9. Scope-protection confirmation

- No 2025–2026 weather archive was downloaded.
- No Route C bridge experiment was run.
- No raw or frozen 2017–2024 weather data was modified.
- No frozen manifest, model, configuration, or scientific result was modified.
- No model was trained, refitted, selected, or scored.
- Phase V0 and Phase 5B were not started.
- The final holdout remained sealed and was not accessed or scored.

## 10. Required P0.1 handoff

1. **Route A verdict:** `NOT CURRENTLY AVAILABLE`.
2. **Route B verdict:** `NOT AVAILABLE`.
3. **Route C bridge needed:** yes, only as an optional separately authorised
   development study if official enquiry does not resolve A or B.
4. **Strongest official evidence:** all five official annual collections end at
   2024; every live real-time schema lacks a record-update field; supported
   public APIs expose no historical-as-of retrieval.
5. **Remaining uncertainty:** whether NEA retains equivalent record-level
   provenance internally, whether revisions are retained, and whether/when
   2025/2026 annual archives will be published.
6. **Acquisition authorised:** no.
7. **Official enquiry recommended:** yes; draft saved, not sent.
8. **Remaining Phase 5A blockers:** update provenance and storage floor.
9. **Final-holdout status:** `SEALED`; not accessed or scored.
10. **Recommended commit title:**
    `docs: record unresolved Phase 5A update provenance gate`.

## Verified facts

The collection child counts/coverage, current API schemas, dataset-metadata
fields, HTTP-header inspection, supported public API catalogue, Dataset History
description, and official contact routes were verified on 2026-09-04.

## Evidence-backed recommendations

Send the saved enquiry through the official support route. Recheck Route A when
an annual archive appears or NEA responds. Do not implement acquisition until a
route preserves equivalent provenance and the storage gate passes.

## Assumptions

The absence conclusion is limited to supported public capabilities and the
official pages/interfaces reviewed. No undocumented internal system is assumed.

## Unresolved questions

Whether NEA retains reading-level publication/revision timestamps for 2025/2026,
whether old response states are archived internally, whether an as-of extract
can be supplied, and the publication schedule for 2025/2026 annual archives.

## Implementation consequences

No 2025/2026 weather-enhanced final-evaluation feature table can be built under
the frozen availability rule. `FG0_PM25` remains the valid non-weather fallback;
this report does not select a final strategy.

## Decision table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Keep update provenance unresolved | Annual collections end in 2024; real-time responses lack record updates | Infer availability from observation or retrieval time | Retrospective revision leakage | Weather-enhanced final evaluation stays blocked |
| Reject Route B | Public APIs and history UI expose no as-of content retrieval | Treat dataset update dates as reading versions | Dataset-level metadata cannot identify row state | Current API backfill is ineligible |
| Permit only a proposed Route C study | Both semantics are known in the frozen development archive | Assume degraded semantics are harmless | Model/routing conclusions may change | Separate preregistration and authorisation required |
| Recommend official enquiry | Public documentation cannot answer retention/snapshot questions | Infer an undocumented capability | Unsupported scientific claim | Seek written first-party clarification before reopening gate |

## Official references

1. data.gov.sg, [Historical Air Temperature across Singapore](https://data.gov.sg/collections/2246/view), accessed 2026-09-04.
2. data.gov.sg, [Historical Relative Humidity across Singapore](https://data.gov.sg/collections/2278/view), accessed 2026-09-04.
3. data.gov.sg, [Historical Rainfall across Singapore](https://data.gov.sg/collections/2279/view), accessed 2026-09-04.
4. data.gov.sg, [Historical Wind Speed across Singapore](https://data.gov.sg/collections/2280/view), accessed 2026-09-04.
5. data.gov.sg, [Historical Wind Direction across Singapore](https://data.gov.sg/collections/2281/view), accessed 2026-09-04.
6. data.gov.sg, [Historical Air Temperature across Singapore (2024)](https://data.gov.sg/datasets/d_910c81fce47f38574015b3882ac59254/view), accessed 2026-09-04.
7. Meteorological Service Singapore, [Historical Daily Records](https://www.weather.gov.sg/climate-historical-daily/), accessed 2026-09-04.
8. National Environment Agency, [Singapore's Climate Information & Data](https://www.nea.gov.sg/corporate-functions/weather/overview/singapore%27s-climate-information-data), accessed 2026-09-04.
9. data.gov.sg, [Air Temperature across Singapore](https://data.gov.sg/datasets/d_66b77726bbae1b33f218db60ff5861f0/view), accessed 2026-09-04.
10. data.gov.sg, [Relative Humidity across Singapore](https://data.gov.sg/datasets/d_2d3b0c4da128a9a59efca806441e1429/view), accessed 2026-09-04.
11. data.gov.sg, [Rainfall across Singapore](https://data.gov.sg/datasets/d_6580738cdd7db79374ed3152159fbd69/view), accessed 2026-09-04.
12. data.gov.sg, [Wind Speed across Singapore](https://data.gov.sg/datasets/d_7677738484067741bf3b56ab5d69c7e9/view), accessed 2026-09-04.
13. data.gov.sg, [Wind Direction across Singapore](https://data.gov.sg/datasets/d_534cf203023b51f51f879145ccc56ff9/view), accessed 2026-09-04.
14. data.gov.sg Developer Guide, [Dataset APIs](https://guide.data.gov.sg/developer-guide/dataset-apis), accessed 2026-09-04.
15. data.gov.sg Developer Guide, [Download dataset](https://guide.data.gov.sg/developer-guide/dataset-apis/download-dataset), accessed 2026-09-04.
16. data.gov.sg Developer Guide, [Get dataset metadata](https://guide.data.gov.sg/developer-guide/dataset-apis/get-dataset-metadata), accessed 2026-09-04.
17. data.gov.sg, [Release notes: September 2025](https://guide.data.gov.sg/whats-new/release-notes-september-2025), accessed 2026-09-04.
18. data.gov.sg, [Contact the data.gov.sg team](https://go.gov.sg/datagov-supportform), accessed 2026-09-04.

PHASE 5A UPDATE PROVENANCE UNRESOLVED
