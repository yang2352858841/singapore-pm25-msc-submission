# Phase 3 Gate Review

Review date: 2026-07-13 (Asia/Singapore)  
Scope: leakage-safe PM2.5-only direct XGBoost development on corrected Phase 2 v2 rolling folds.  
Excluded: final-holdout evaluation, weather, traffic, external proxies, SHAP, Streamlit and production claims.

## Final Verdict

**PASS**

Phase 3 meets the scientific and engineering gate. The selected pooled models are deterministic, the feature table is deterministic, all model selection uses only the corrected v2 rolling folds, all material tests pass, and the final holdout remains sealed. XGBoost does not beat persistence at 1h; this negative result is consistent across all five regions and all eight macro folds and is reported without qualification. At 3h and 6h, selected group D provides consistent positive validation skill across all regions and macro folds.

## Gate Evidence

| Criterion | Evidence | Result |
|---|---|---|
| Corrected Phase 2 dependency | Active input version is `phase2_chronological_v2_horizon_purged`; v1/comparison paths are rejected by code and test | PASS |
| Immutable source | Raw SHA-256 remained `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69` | PASS |
| Direct target alignment | Automated checks for 1h/3h/6h; `target_time = issue_time + horizon` | PASS |
| Shift-before-roll | Synthetic hand calculation and manifest rule `shift(1)` before complete-window rolling | PASS |
| Feature timing | Own/cross lag rules use `issue_time - lag`; no validation active-feature missingness | PASS |
| Six-hour embargo | All 24 fold/horizon strict inequalities pass | PASS |
| Holdout isolation | Loader requested 97,890 rows ending `2025-05-31T18:00+08:00`; no training, validation, metric or diagnostic target entered the holdout | PASS |
| Deterministic features | Two full feature hashes identical | PASS |
| Reproducible models | Repeated actual selected-model fits: maximum prediction difference 0.0 for all horizons | PASS |
| Baseline fidelity | 360/360 corrected-v2 fold rows preserved with exact numeric strings | PASS |
| Automated quality | pytest 22/22; unittest 22/22; Ruff, compilation, pip check and artifact smoke checks passed | PASS |

## Architecture and Feature Groups

Primary architecture: one pooled five-region XGBoost model per direct horizon, with fixed one-hot region identity.

| Group | Selected model-input features | Active per pooled row | Definition |
|---|---:|---:|---|
| A | 14 | 14 | 5 region indicators + 9 own-region lags |
| B | 44 | 44 | A + 30 shifted own-region rolling statistics |
| C | 51 | 51 | B + 7 selected cyclical calendar features |
| D | 96 | 87 | C + 45 source-named cross-region lags; 9 own-source columns deliberately masked per row |

Raw calendar group C/D alternatives contained 48/93 model-input columns and were evaluated before cyclical encoding was selected.

## Selected Parameters

All horizons selected `xgb_p03_deeper_regularized`:

- `n_estimators=150`
- `max_depth=5`
- `learning_rate=0.08`
- `min_child_weight=5`
- `subsample=0.85`
- `colsample_bytree=0.8`
- `reg_alpha=0.1`
- `reg_lambda=2.0`
- `objective=reg:squarederror`
- `tree_method=hist`, `n_jobs=1`, seed `20260713`

The other tested configurations were `xgb_p01_balanced` (200 trees, depth 4, learning rate 0.05) and `xgb_p02_shallow_regularized` (300 trees, depth 3, learning rate 0.05). All three were evaluated on all eight folds at every horizon; the search was not expanded.

## Validation Result Summary

Selected group-D macro means across the five regions:

| Horizon | MAE mean | MAE SD | MAE min-max | RMSE mean | RMSE SD | MAE skill vs persistence |
|---:|---:|---:|---:|---:|---:|---:|
| 1h | 3.4929 | 0.4108 | 2.9520-4.2354 | 4.6477 | 0.5706 | -0.1533 |
| 3h | 4.0193 | 0.5210 | 3.2757-4.8845 | 5.3059 | 0.7185 | 0.0910 |
| 6h | 4.3384 | 0.5946 | 3.4375-5.2976 | 5.6916 | 0.8100 | 0.1652 |

Macro mean comparison:

| Horizon | Persistence MAE/RMSE | Previous-day MAE/RMSE | Rolling median MAE/RMSE | XGBoost MAE/RMSE |
|---:|---:|---:|---:|---:|
| 1h | 3.0203 / 4.1393 | 5.6554 / 7.6672 | 4.1678 / 5.6525 | 3.4929 / 4.6477 |
| 3h | 4.4116 / 5.9891 | 5.6557 / 7.6673 | 4.3800 / 5.9037 | 4.0193 / 5.3059 |
| 6h | 5.1861 / 6.9565 | 5.6558 / 7.6674 | 4.5731 / 6.1410 | 4.3384 / 5.6916 |

Interpretation: persistence remains preferred at 1h. Selected XGBoost is best of the evaluated methods on macro MAE/RMSE at 3h and 6h. These are development-validation findings, not final performance claims.

The approved feature rules start own/cross lags at `issue_time - 1h`, and shifted rolling windows also end one hour before issue time. Persistence alone uses the issue-time observation. This is an important limitation and likely contributes to the 1h result; adding a lag-0/current-observation model feature would require a new pre-registered validation experiment rather than a post-hoc Phase 3 change.

## Ablation and Stability

Macro MAE for A/B/C/D respectively:

- 1h: 3.6049 / 3.5905 / 3.5655 / 3.4929
- 3h: 4.1928 / 4.1109 / 4.0765 / 4.0193
- 6h: 4.5570 / 4.4098 / 4.3684 / 4.3384

Each incremental group improved macro MAE, but cross-region incremental benefit was modest and is predictive association only. Cyclical encoding beat raw by small margins (0.0090, 0.0037 and 0.0085 MAE at 1h/3h/6h under the fixed calendar screen configuration).

The 1h model had negative macro skill in all eight folds and negative mean skill in all five regions. The 3h and 6h models had positive macro skill in all eight folds and positive mean skill in all five regions. Fold variability remains material; the highest region-level standard deviations occur primarily in East and Central at longer horizons. No claim of absence of overfitting is made: the same development folds were used for model selection and performance characterization, and no training-error gap was a selection criterion.

## Missing Data Treatment

Missing PM2.5 is never changed to zero. Missing targets are excluded. Feature NaNs are retained for XGBoost native missing routing. Shifted rolling windows require complete history and therefore do not silently bridge the six conservatively missing regional hours.

Per region, 7/9/12 targets were excluded for 1h/3h/6h respectively (six audited missing targets plus the unavailable end-of-development targets). Group D had 707 eligible rows per region with at least one incomplete active feature; all corrected validation-fold rows had complete active features and non-missing targets. Quality flags for duplicate conflicts, inserted gaps and the inferred timestamp remain in the analytical audit trail.

## Phase 4 Recommendation

Phase 4 SHAP work is **approved but not started**.

- Prioritize scientific interpretation of the selected 3h and 6h models, where consistent validation skill exists.
- A 1h SHAP analysis may be included only as transparent failure analysis of an XGBoost model that underperforms persistence; it must not be presented as explanation of a superior forecast.
- Continue using association/model-contribution language and retain the correlated-feature non-causality warning.
- Do not open the final holdout and do not change the selected Phase 3 protocol based on future holdout results.
