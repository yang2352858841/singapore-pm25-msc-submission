# Phase 3.2 Weather Data Gate Review

## Overall verdict: CONDITIONAL GO

All five variables are **CONDITIONALLY APPROVED** for a restricted, pre-modelling bulk-ingestion and quality-control subphase. Weather-enhanced model training is not approved yet.

| variable | decision | approved_date_range | approved_information_cutoff | restrictions |
|---|---|---|---|---|
| air_temperature | CONDITIONALLY APPROVED | 2017-01-01T00:00:00+08:00 to 2024-12-31T23:00:00+08:00 | W2 observations through t-2; W1 sensitivity only after latency audit | No weather model training until bulk checksum, full station history, complete missingness/gap audit and deterministic mapping review pass |
| relative_humidity | CONDITIONALLY APPROVED | 2017-01-01T00:00:00+08:00 to 2024-12-31T23:00:00+08:00 | W2 observations through t-2; W1 sensitivity only after latency audit | No weather model training until bulk checksum, full station history, complete missingness/gap audit and deterministic mapping review pass |
| rainfall | CONDITIONALLY APPROVED | 2017-01-01T00:00:00+08:00 to 2024-12-31T23:00:00+08:00 | W2 observations through t-2; W1 sensitivity only after latency audit | No weather model training until bulk checksum, full station history, complete missingness/gap audit and deterministic mapping review pass |
| wind_speed | CONDITIONALLY APPROVED | 2017-01-01T00:00:00+08:00 to 2024-12-31T23:00:00+08:00 | W2 observations through t-2; W1 sensitivity only after latency audit | No weather model training until bulk checksum, full station history, complete missingness/gap audit and deterministic mapping review pass |
| wind_direction | CONDITIONALLY APPROVED | 2017-01-01T00:00:00+08:00 to 2024-12-31T23:00:00+08:00 | W2 observations through t-2; W1 sensitivity only after latency audit | No weather model training until bulk checksum, full station history, complete missingness/gap audit and deterministic mapping review pass |

## Gate conditions

- Download and checksum the approved annual files.
- Complete archive-scale missingness, duplicates, long gaps, station lifecycle and latency audits.
- Freeze/review station mappings and uncertainty.
- Preserve Scenario B and use W2 until a stronger availability rule is evidenced.
- Do not train, tune, explain or evaluate weather models before the repeated gate passes.

## Phase 3.3 decision

**Approved only for data ingestion and QC preparation; not approved for weather feature generation or model training.**
