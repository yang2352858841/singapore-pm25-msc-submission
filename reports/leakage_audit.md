# Leakage Audit

Status: pass

- Split version: phase2_chronological_v2_horizon_purged
- Checked rows: 259200
- Target after issue for all rows: True
- Target alignment violations: 0
- Features available at issue for all rows: True
- Future feature timestamp violations: 0
- Maximum feature-source minus issue-time difference: 0.0 hours
- Training targets strictly before validation issue times: True
- Prediction issue rows in sealed holdout: 0
- Prediction target rows in sealed holdout: 0
- Rolling median window: 24 hours

## Rules Checked

- Persistence uses same-region PM2.5 at issue_time.
- Previous-day same-hour uses target_time minus 24 hours, which is before issue_time for configured horizons.
- Shifted rolling median uses only observations up to issue_time.
- Final holdout is present in the split manifest but not evaluated in Phase 2.
