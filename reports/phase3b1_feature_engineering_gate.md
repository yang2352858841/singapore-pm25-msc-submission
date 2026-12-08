# Phase 3.3B-1 Feature Engineering Gate

## Final verdict

**CONDITIONAL READY FOR PHASE 3.3B-2 MODELLING**

## Gate controls

1. W2 naming ambiguity removed in all new executable artefacts: PASS.
2. FG0_PM25 frozen and reproducible: PASS.
3. Hour-end timing and off-by-one example: PASS.
4. Issue-time as-of duplicate resolution: PASS.
5. Actual issue-time coverage calculated: PASS.
6. Variables reclassified under frozen 80%/60% thresholds: PASS.
7. FG_FLAGS_ONLY frozen without weather values: PASS.
8. Nested rolling-selection design frozen: PASS.
9. Identical PM2.5 issue/target rows across executable groups: PASS by shared row manifest; weather rows are left-joined only.
10. Feature outputs reproducible: PASS; both exhaustive raw-archive builds produced byte-identical hashes for all four canonical local outputs.
11. Raw archives ignored and untracked: PASS.
12. Final holdout sealed: PASS.
13. Material tests and quality checks: PASS.

## Two-build reproducibility

| Canonical local output | Run 1 SHA-256 | Run 2 identical |
|---|---|---|
| `data/processed/weather/phase3b1_region_hour_weather.csv` | `c7434b002d0fb566682c1eeac0b253c3c050da9517d9a8eb9519a65fa572b6bf` | Yes |
| `data/processed/weather/phase3b1_modelling_rows.csv` | `9d12e529f3d3bf2e433dd57f51475bdc72ea1142e535dd391da319040c1d718f` | Yes |
| `data/interim/weather/phase3b1_station_hour_lineage.csv` | `c6bebdc03e2401ad22a96f6ae2faaf9d8591cfdc50862bb81cdb676ba13be6df` | Yes |
| `data/processed/weather/phase3b1_pm25_reference_features.csv` | `f5d2c79753d94b3e324040b5ea90cff327d9c50fde94cbbf93892233d8a33381` | Yes |

Run 1 completed the full raw calculation and wrote all four canonical outputs; a reporting-only mixed-dtype timestamp summary then failed. The timestamp summary was corrected without changing the feature calculation. Run 2 completed end to end, and every canonical feature output remained byte-identical to run 1.

## Quality checks

- `python -m pytest -q`: 108 passed.
- `python -m unittest discover -s tests -v`: 108 passed.
- `python -m ruff check src scripts tests`: passed.
- `python -m compileall -q src scripts tests`: passed.
- `python -m pip check`: passed; no broken requirements.
- `git diff --check`: passed.
- Raw weather Git ignore/untracked check: passed.
- Immutable PM2.5 SHA-256: unchanged at `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.
- Final holdout: sealed and unevaluated.

No model training, baseline/model comparison, SHAP, Streamlit, or 2025-2026 weather acquisition was performed.

## Phase 3.3B-2 decision

Development-only model comparison is approved subject to the exact feature-group eligibility table and nested design. Final-holdout weather-model evaluation is not approved.
