# Phase 5A-P0.1 — Official Data Enquiry Draft

Project: **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**  
Status: draft only; **not sent**  
Prepared: 2026-09-04 (Asia/Singapore)

## Recommended official route

Primary submission:
[data.gov.sg support form](https://go.gov.sg/datagov-supportform) or
`feedback@data.gov.sg`.

Recommended copy/parallel climate-data enquiry:
`sales_climo@nea.gov.sg` (NEA/Meteorological Service Singapore; official
climate-data enquiries, telephone `+65 6241 9083`).

## Draft

**Subject:** Historical update provenance for NEA station weather records,
2025–2026

Dear data.gov.sg / NEA data team,

I am conducting an MSc research project on leakage-safe short-horizon regional
PM2.5 forecasting in Singapore. I use the official NEA station weather datasets
for air temperature, relative humidity, rainfall, wind speed, and wind
direction.

The published 2017–2024 annual CSV files include `timestamp`,
`update_timestamp`, and `reading_update_timestamp`. The corresponding real-time
API responses for 2025–2026 expose observation timestamps but do not appear to
include an equivalent record-level update/publication timestamp.

Could you please clarify:

1. Are record-level publication or update timestamps retained for the 2025 and
   2026 station readings, including later corrections?
2. Is there an official way to retrieve revisions or reconstruct the value that
   the API would have returned as of a specified historical date and time?
3. Will annual 2025 and 2026 historical archives be published with fields
   equivalent to `reading_update_timestamp`; if so, is there an expected
   publication schedule?
4. Can data.gov.sg or NEA supply an immutable/versioned historical extract, or
   an as-of version identifier, that preserves per-reading update provenance?
5. What are the intended semantics of `update_timestamp` and
   `reading_update_timestamp` in the existing annual files: data generation,
   ingestion, publication, or correction time?

The requirement is to prove that each weather value was available no later
than a historical forecast issue time. Retrieval time in 2026 cannot be used as
a substitute for the original publication/update time.

Relevant collection IDs are `2246`, `2278`, `2279`, `2280`, and `2281`.
Relevant real-time dataset IDs are
`d_66b77726bbae1b33f218db60ff5861f0`,
`d_2d3b0c4da128a9a59efca806441e1429`,
`d_6580738cdd7db79374ed3152159fbd69`,
`d_7677738484067741bf3b56ab5d69c7e9`, and
`d_534cf203023b51f51f879145ccc56ff9`.

Thank you for any documentation or supported retrieval route you can provide.

Kind regards,

`[Name]`  
MSc Artificial Intelligence student  
`[Institution / contact details]`

## Handling note

Do not send this draft without the user's explicit approval. Save any reply as
dated source evidence and rerun the Phase 5A provenance gate before acquisition.
