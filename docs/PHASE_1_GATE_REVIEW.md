# Phase 1 Gate Review

## Go/No-Go Recommendation For Phase 2

Recommendation: CONDITIONAL GO for a narrow Phase 2 PM2.5-only implementation, NO-GO for weather fusion, SHAP, dashboard or final forecasting claims.

### Allowed next Phase 2 steps

1. Create source manifest/config drafts for verified PM2.5 sources.
2. Implement a small, auditable PM2.5 ingestion path.
3. Download and version the historical PM2.5 dataset only as part of the approved ingestion process.
4. Build parsing, timestamp, missingness and leakage-audit checks before modelling.
5. Build chronological split manifests before any model training.
6. Implement persistence, previous-day same-hour and shifted rolling-window baselines before XGBoost.

### Not currently approved

- Weather fusion
- Station-to-region weather mapping
- Traffic data
- ERA5
- Sentinel-5P
- OpenAQ
- XGBoost
- SHAP
- Streamlit
- Cloud deployment
- Final forecasting-performance claims

The official historical PM2.5 source metadata already verified is:

- Dataset: Historical 1-hr PM2.5
- Agency: NEA
- Dataset ID: d_6c0d5fc34838b12472475fdb73c0af29
- Format: CSV
- Approximate size: 3 MB
- Approximate rows: 106.7K
- Coverage: April 2014 to May 2026
- Last updated: 15 June 2026
- Fields: 1hr_pm25, north, south, east, west, central
- Unit: µg/m³
- Licence: Singapore Open Data Licence

Treat these metadata values as previously verified source metadata, but re-check them during ingestion if the downloaded file or official metadata differs.
