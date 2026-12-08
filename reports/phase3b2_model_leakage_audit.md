# Phase 3.3B-2 Model-Stage Leakage Audit

**Status: PASS**

- Scenario B cutoff active: True.
- Weather timing: `LATENCY_T_MINUS_2`.
- Outer validation used for inner selection: False.
- Inner and outer embargoes pass: True.
- Weather missingness changed target rows: False.
- Final holdout loaded: False.
- 2025-2026 weather acquired: False.
- Rainfall feature columns: [].

## Weather timestamp checks

| variable | hour_end_after_issue_minus_2_count | native_after_issue_minus_2_count | post_issue_update_count |
| --- | --- | --- | --- |
| air_temperature | 0 | 0 | 0 |
| relative_humidity | 0 | 0 | 0 |
| wind_speed | 0 | 0 | 0 |
| wind_direction | 0 | 0 | 0 |
