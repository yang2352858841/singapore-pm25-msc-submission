# Phase 6A — Pre-Final Strategy Freeze

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features

**Freeze date:** 2026-09-17 (Asia/Singapore)

**Freeze identity:** `phase6a_pre_final_strategy_freeze_v1`

**Final-evaluation protocol identity:** `phase6a_fg0_pm25_final_evaluation_v1`
**Verdict:** `PHASE 6A STRATEGY FREEZE COMPLETE`

## 1. Authority and scope

This is a governance and scientific-decision freeze. It does not execute Phase
6. No model was trained or refitted, no live adapter was implemented, and no
final-holdout value, target, distribution, hash, prediction or score was
inspected.

The final holdout remains **sealed for scientific evaluation with a recorded
byte-level access incident**. The earlier incident was a whole-container
checksum read; the established record does not show semantic inspection or
scientific evaluation. This freeze does not claim zero-byte access.

## 2. Frozen scientific model family

The primary and only final scientific route is:

- model family: pooled direct XGBoost regression;
- feature group: `FG0_PM25`;
- information setting: Scenario B, with newest PM2.5 observation `y(t-1)` for
  a forecast issued at `t`;
- target: regional 1-hour PM2.5 concentration in µg/m³;
- horizons: 1 h, 3 h and 6 h;
- regions: North, South, East, West and Central; and
- one pooled direct regressor per horizon, with region identity and separate
  regional reporting.

TCN `tcn_01` does not replace FG0. GRU `gru_01` does not replace FG0. Both
completed candidates underperform FG0 at every horizon and fail the
predeclared complexity threshold. No additional deep-model family, neural
tuning, extra epoch, seed or configuration is authorised. No post-hoc XGBoost
tuning is authorised after Phase 5B closure.

### Exact frozen FG0 configuration

`FG0_PM25` is the exact 96-predictor Phase 3 Group D cyclical Scenario B
reference. Its ordered feature-list SHA-256 is
`9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4`.
The feature schema remains the one in
`reports/tables/phase3b1_pm25_reference_spec.csv` and
`experiments/manifests/phase3_feature_manifest.json`; it must not be rebuilt
from prose or changed for final evaluation.

The frozen XGBoost parameter set is `xgb_p03_deeper_regularized` from
`configs/phase3_xgboost.json`:

| Parameter | Frozen value |
|---|---:|
| `n_estimators` | 150 |
| `learning_rate` | 0.08 |
| `max_depth` | 5 |
| `min_child_weight` | 5 |
| `subsample` | 0.85 |
| `colsample_bytree` | 0.8 |
| `reg_alpha` | 0.1 |
| `reg_lambda` | 2.0 |
| `objective` | `reg:squarederror` |
| `eval_metric` | `mae` |
| `random_state` / `seed` | 20260713 |
| `tree_method` | `hist` |
| `n_jobs` | 1 |
| missing values | XGBoost native `NaN` routing |

No early stopping or holdout-driven parameter choice is permitted.

### Frozen model-selection procedure

The selected parameter set is not a new choice made by this freeze. The
existing Phase 3.3B-2 procedure compared only
`xgb_p01_balanced`, `xgb_p02_shallow_regularized` and
`xgb_p03_deeper_regularized`. Within each outer fold and horizon it used a
90-day inner-validation tail, at least 730 days of inner training and the
shared six-hour embargo. The ranking rule was lowest inner equal-region macro
MAE, then inner macro RMSE, then declared parameter order. Outer validation was
not used for selection. `xgb_p03_deeper_regularized` was selected in all 18
FG0 fold-by-horizon cells and is now frozen directly; Phase 6 must not rerun a
search or introduce a fourth configuration.

## 3. Frozen modality and weather policy

The primary final scientific route is PM2.5-only `FG0_PM25`. Final evaluation
does not depend on unresolved final-period weather provenance.

Weather-enhanced `FG_WIND` evidence remains valid development-stage
explanatory and predictive evidence only. It may enter final scientific
evaluation only if a separately documented, issue-time-valid final-period
provenance route is resolved and frozen before any Phase 6 holdout access. That
condition is not currently satisfied. Therefore Phase 6 uses FG0 only, and
unresolved weather provenance does not block final scientific evaluation.

PM2.5-only and weather-enhanced results must remain separately labelled and
must never be combined into one unlabeled performance claim.

## 4. Frozen live/current-input policy

Live operation is separate from final scientific evaluation and remains a
downstream implementation task.

- Prefer an official Singapore current PM2.5 source.
- A third-party fallback is allowed only when necessary and must be labelled
  explicitly as third-party; it must never be presented as official.
- Display the source, exact observation timestamp, issue time, target times and
  age/freshness for every live forecast.
- Do not fabricate unseen observations, forward-fill unknown future hours or
  recursively extend forecasts beyond 1 h, 3 h and 6 h.
- Live/current mode may operate PM2.5-only with FG0.
- Operational fallback, source switching and stale handling cannot alter,
  replace or rescore final scientific results.

No live adapter is implemented or authorised by this freeze.

## 5. Frozen stale-data policy

The preferred project rule is frozen as the implementation target, subject to
the supervisor confirmation recorded in Section 12:

1. A forecast may be produced from the latest valid available PM2.5 history
   only when the required feature inputs pass the existing FG0 availability
   checks.
2. If the latest observation is older than the expected Scenario B cutoff
   `t-1`, the output is `STALE` immediately; it must not be labelled `ONLINE`.
3. The forecast issue anchor is derived from the last valid observation rather
   than advanced through missing unseen hours. Target times remain relative to
   that anchored issue time.
4. Display `STALE` prominently, the exact source timestamp, the age at display
   time and the source.
5. Do not forward-fill, synthesize or infer missing unseen observations. A gap
   that prevents construction of the frozen feature contract fails closed.

The qualitative rule is fixed. A broader product-level age threshold beyond
the exact Scenario B cutoff remains downstream and must not be invented during
implementation.

## 6. Frozen uncertainty policy

The existing empirical residual-band evidence is descriptive. It is not a
formal conformal interval or probabilistic guarantee. Development aggregate
90% coverage is near nominal, but conditional coverage is poor during rapid
rises, high/extreme PM2.5 and some region/fold conditions.

The existing Phase 4B bands were calibrated for the frozen `FG_WIND`
development route. They must not be attached to final FG0 predictions as if
they were FG0-calibrated. No new uncertainty method is introduced in Phase 6A.
For the FG0 route, the final UI/report may communicate frozen development
MAE/RMSE and clearly labelled descriptive error quantiles, plus the explicit
absence of a formal guarantee. Any later FG0-specific forecast interval would
require a separately frozen pre-holdout-only calibration artefact before
holdout access; it cannot be selected or tuned from final scores.

## 7. Frozen caution / risk-cue policy

The project will not build or imply a full warning system. Permitted
communication is limited to:

- derived trend direction or rise cue;
- an elevated-value cue when supported by the continuous forecast;
- a caution label for rapid-rise, stale-input or weak-confidence conditions;
- the wording **caution** or **risk cue**, not official warning or alert; and
- links/direction to official NEA/MOH information for authoritative decisions.

No medical advice, public-health instruction, causal source attribution or
official alert language is permitted. The rare fixed `>55 µg/m³` development
event evidence has weak support and recall and must not be presented as a
validated operational warning model.

## 8. Frozen regional weather policy

- North has no observed local-wind support in the frozen development
  validation evidence.
- Central is materially mapping-sensitive.
- South, East and West have stronger observed-wind support.
- These are development-stage interpretation findings, not routing
  requirements or causal regional effects.
- The final PM2.5-only FG0 route requires no region-specific weather
  substitution.
- Any mixed `FG_WIND`/`FG0_PM25` deployment routing is optional and
  exploratory, not a graduation requirement and not part of final scientific
  evaluation.

## 9. Frozen one-time final-holdout protocol

Protocol `phase6a_fg0_pm25_final_evaluation_v1` is **frozen but not executed**.
Phase 6 still requires separate explicit authorisation and a holdout-safe
preflight.

### Scientific model fit

- Fit exactly three FG0 pooled direct XGBoost regressors, one for each of
  1 h, 3 h and 6 h, using the frozen feature order and
  `xgb_p03_deeper_regularized` configuration above.
- Use only pre-holdout information. The training issue-time range is
  `2014-04-01T01:00:00+08:00` through
  `2025-05-31T12:00:00+08:00`, the shared max-horizon-purged cutoff. The latest
  permitted training target is `2025-05-31T18:00:00+08:00`, strictly before
  the final-holdout issue-time start.
- Preserve `phase2_chronological_v2_horizon_purged`, the shared six-hour purge,
  Scenario B, direct targets, missing-target exclusion, native missing-feature
  routing and the 96-feature order/hash.
- Perform no parameter search, early stopping, feature selection, routing
  change or uncertainty-method selection.

### Final population

- Final-holdout issue times:
  `2025-05-31T19:00:00+08:00` through
  `2026-05-31T18:00:00+08:00`.
- Horizons: 1 h, 3 h and 6 h.
- Regions: North, South, East, West and Central.
- Evaluate FG0 and matched Scenario B persistence `y(t-1)` on identical valid
  target rows. Preserve row counts and exclusions explicitly.

### Frozen metrics and summaries

Primary metrics are MAE and RMSE. Report, for each horizon:

1. each of the five regions, with support `n`;
2. equal-region macro MAE and macro RMSE, defined as the arithmetic mean of the
   five regional metrics; and
3. the matched persistence results and MAE skill
   `1 - MAE_FG0 / MAE_persistence` using the same rows.

Secondary descriptive summaries permitted without affecting selection are
mean residual bias, median absolute error, 90th and 95th percentile absolute
error and month-level MAE/RMSE with support. No single pooled aggregate may
replace the regional and equal-region macro tables.

### Frozen failure and event summaries

The following may be reported descriptively, with support counts and no model
or threshold change:

- fixed event `target_pm25_ugm3 > 55`, using support, confusion matrix,
  precision, recall, F1 and average precision / PR-AUC from continuous
  predicted PM2.5; threshold optimisation is prohibited;
- pre-holdout-training-relative concentration strata using q50, q75, q90 and
  q95 thresholds computed separately by horizon before holdout scoring;
- ramp magnitude using pre-holdout absolute-change q50/q90 thresholds, where
  signed change is target minus latest available `y(t-1)`; `RAPID_CHANGE` is
  above q90 and direction uses the frozen ±0.5 µg/m³ stable tolerance;
- rapid-rise and rapid-fall MAE/RMSE/bias with support;
- the largest absolute-error cases, reported as failure examples without
  using them to alter the model; and
- month-level drift summaries.

Weather-conditioned, rainfall-conditioned or regional weather-routing slices
are not part of the primary final protocol because the selected route is
PM2.5-only and final-period weather provenance is unresolved.

### Score-release lock

Before any target or score is released, freeze and record the code/config,
feature list/hash, parameter set, training boundary, prediction row keys,
matched persistence definition, metrics and report template. After score
release:

- do not tune or refit in response to the result;
- do not change the model family, modality, thresholds, routing or exclusions;
- do not choose a different summary because it is more favourable; and
- report negative or region-specific results honestly.

The first complete scored run is the scientific final evaluation. A technical
failure before score release may be recovered only through a documented,
identity-preserving procedure that does not expose or use scores.

## 10. Scientific model versus later deployment refit

The **scientific evaluation model** is fitted only from pre-holdout
information under the frozen protocol and supplies the immutable final
scientific claims.

A **deployment/demo refit** may occur only after final evaluation and under a
separate authorisation. It may use all then-available historical data, but it
must receive a new model/version identity and be labelled `DEPLOYMENT REFIT —
NOT THE SCIENTIFIC EVALUATION MODEL`. It must never retroactively replace,
rescore or improve the final scientific claims.

No deployment refit is performed by Phase 6A.

## 11. Versioned report-successor plan

Do not overwrite
`Singapore_PM25_Short_Horizon_Forecasting_Report_v0.5.1_A5.docx`. Prepare the
next versioned successor, likely v0.6, from Tier-0 governance and Tier-1
evidence. It should:

1. add completed GRU setup, integrity, metrics and limitations;
2. mark Phase 5B closed and state that neither TCN nor GRU replaces FG0;
3. identify FG0 as the frozen PM2.5-only final scientific route;
4. add the modality, weather, stale/live, uncertainty, risk-cue, regional and
   deployment-refit policies from this freeze;
5. describe protocol `phase6a_fg0_pm25_final_evaluation_v1` as frozen but not
   executed; and
6. contain no final-holdout result, metric or conclusion until the separately
   authorised Phase 6 evaluation is complete.

## 12. Remaining supervisor-confirmation items

1. Confirm PM2.5-only FG0 as the final fallback when weather provenance remains
   unresolved.
2. Confirm the stale-live-input rule, especially producing an explicitly stale
   anchored forecast instead of suppressing all output.
3. Confirm the desired depth of the lightweight caution/risk cue.
4. Confirm whether optional edge/hardware work should continue after the final
   scientific evaluation.

Optional hardware and Vision are not blockers for Phase 6.

## 13. Evidence and implementation consequences

Primary evidence:

- `reports/phase5b_learned_temporal_comparison_closure.md`
- `reports/phase5b_gru_development_milestone_summary.md`
- `reports/phase5b_tcn_development_milestone_summary.md`
- `configs/phase3b2_weather_model_comparison.json`
- `configs/phase3_xgboost.json`
- `reports/tables/phase3b2_selected_parameters.csv`
- `reports/tables/phase3b1_pm25_reference_spec.csv`
- `experiments/manifests/phase2_chronological_splits.json`
- `reports/phase4b_failure_and_uncertainty.md`
- `reports/phase4bc_credibility_and_alignment_patch.md`
- `reports/final_holdout_byte_access_incident_2026-09-05.md`

Implementation consequences:

- Phase 5B is closed.
- Strategy Freeze is complete.
- Phase 6 is frozen and prepared but not executed or authorised by this task.
- Live/current adapter work remains downstream.
- No new neural, Vision, regional-weather-routing or hardware work is required
  for the final scientific evaluation.

## Decision table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Use FG0 PM2.5-only as the final route | FG0 beats both completed neural candidates at every horizon; weather provenance unresolved | Post-hoc neural expansion or weather dependency | Simpler route may omit small development weather gain | Three frozen pooled direct FG0 models only |
| Freeze p03 without a new search | p03 selected in every FG0 fold/horizon cell | Search or retune before/after holdout | Selection optimism remains development-stage | Fixed exact parameters and seed |
| Keep uncertainty descriptive | Near-nominal aggregate but poor conditional coverage; existing bands are FG_WIND-specific | Claim guaranteed or transfer FG_WIND bands to FG0 | Less visually complete uncertainty display | Show error context and limitation, no false interval |
| Permit stale anchored output subject to confirmation | Operational continuity without fabricated unseen hours | Forward-fill or present stale as current | Users may misread old target times | Prominent STALE/source/time/age labelling |
| Separate later deployment refit | Scientific claims require pre-holdout fit | Retrain then rewrite final result | Retroactive evaluation contamination | New identity and deployment-only label |

**PHASE 6A STRATEGY FREEZE COMPLETE**
