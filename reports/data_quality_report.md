# PM2.5 Data Quality Report

Status: warning

## Source

- Source name: Historical 1-hr PM2.5
- Dataset ID: d_6c0d5fc34838b12472475fdb73c0af29
- Official source URL: https://data.gov.sg/datasets/d_6c0d5fc34838b12472475fdb73c0af29/view
- Licence: Singapore Open Data Licence
- Unit: ug/m3
- Parsed timezone: Asia/Singapore

## Coverage

- Rows: 106656
- Start: 2014-04-01T01:00:00+08:00
- End: 2026-06-01T00:00:00+08:00
- Expected complete hourly rows in parsed range: 106656
- Spatial coverage: north, south, east, west, central

## Timestamp Checks

- Monotonic increasing: True
- Duplicate timestamps: 0
- Duplicate rows: 0
- Non-hourly intervals: 0
- Unexpected missing hourly timestamps: 0
- Timestamp parse corrections: 1

## Source Quality Flags

- ambiguous_duplicate_timestamp: 3
- missing_source_timestamp: 3
- ok: 106649
- timestamp_parse_corrected: 1

## Missing, Negative and Invalid Values

| Region | Missing/non-numeric | Negative | Invalid total | Min | Max |
|---|---:|---:|---:|---:|---:|
| north | 6 | 0 | 6 | 1.0 | 284.0 |
| south | 6 | 0 | 6 | 1.0 | 353.0 |
| east | 6 | 0 | 6 | 1.0 | 339.0 |
| west | 6 | 0 | 6 | 1.0 | 471.0 |
| central | 6 | 0 | 6 | 1.0 | 267.0 |

## Issues

- Found missing or non-numeric PM2.5 values
- Inferred 1 unparseable timestamp(s) from neighboring hourly rows
- Represented 3 conflicting duplicate source timestamp(s) as missing values
- Inserted 3 missing source timestamp row(s) with missing values

## Timestamp Parse Corrections

| Raw timestamp | Parsed timestamp | Note |
|---|---|---|
| 2016-04-04 010:00:00 | 2016-04-04T00:00:00+08:00 | inferred_from_neighboring_hourly_sequence |
