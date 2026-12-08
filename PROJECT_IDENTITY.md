# Project Identity

This file is authoritative for all new human-facing project titles, summaries,
documentation, user-interface text, report text and repository descriptions.
Historical scientific artefacts retain their frozen identifiers and original
wording where changing them would damage provenance.

## Canonical identity

- **Official English title:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore
- **Official subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features
- **Official Chinese title:** 新加坡区域 PM2.5 短时浓度预测与趋势解释
- **Primary task:** Time-series regression / supervised machine learning
- **Primary prediction target:** Future regional PM2.5 concentration in µg/m³
- **Forecast horizons:** 1 hour, 3 hours and 6 hours
- **Regions:** North, South, East, West and Central
- **Primary model:** Pooled direct XGBoost regression

## Interpretation boundary

- Trend interpretation is derived from continuous PM2.5 forecasts.
- Rising, falling and stable labels are not the primary machine-learning target.
- High-PM2.5 event metrics are a secondary evaluation of regression outputs, not
  a separate classification model.
- Weather supplies supplementary predictive information only where observations
  are demonstrably available at forecast issue time.
- Use **PM2.5-history backbone** for the principal information source.
- Use **weather-enhanced** only for the incremental weather feature group.
- Use **predictive association** and **model-associated feature contribution**;
  do not imply causal effects.

## Explicit non-claims

The project is:

- not full air-quality forecasting;
- not PSI forecasting;
- not AQI forecasting;
- not pollution-source apportionment;
- not causal source identification;
- not an official public-health warning system.

## Naming and provenance rule

Do not reintroduce legacy project titles in new human-facing outputs. Do not
rename or rewrite frozen experiment identifiers, feature-group names, manifests,
hashes, checkpoint keys, configuration IDs, raw official dataset titles or
historical artefact filenames solely for presentation consistency. When a
historical document needs a terminology update, preserve the original and create
a clearly versioned successor.
