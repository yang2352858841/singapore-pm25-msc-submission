# Phase 6B1 Supervisor Unavailable Contingency Governance Amendment

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features

**Amendment date:** 2026-09-18 (Asia/Singapore)

**Amendment identity:** `phase6b1_supervisor_unavailable_contingency_amendment_v1`

**Applies to:** the supervisor-acknowledgement classification recorded in Phase
6A and Phase 6B; it does not change protocol
`phase6a_fg0_pm25_final_evaluation_v1`

**Status:** `FROZEN BEFORE FINAL SCORE RELEASE`

## 1. Purpose and present circumstance

The supervisor is currently unavailable to provide a timely acknowledgement
during the present project window. No verified reason for the unavailability
or return date is recorded in the supplied proposal or current governance, so
this amendment does not speculate. Contact will continue to be attempted, and
any later feedback will be documented accurately without being represented as
retrospective approval.

The unavailable acknowledgement is a project-governance circumstance, not a
scientific property of leakage-safe final evaluation. This amendment prevents
that circumstance from creating an indefinite block where the supplied
academic and methodological evidence does not require one.

## 2. Proposal evidence reviewed

The repository-registered proposal evidence set was reviewed without editing:

- `paper/Singapore_PM25_Short_Horizon_Project_Proposal.docx`, the current
  proposal narrative, especially the proposal-at-a-glance table on page 1,
  Objectives on page 4, Research Methodology and Leakage Controls on pages 5-6,
  Work Plan on page 9 and Deliverables on page 10;
- `Singapore_PM25_Short_Horizon_Project_Proposal_v3.1_A5.docx`, the preserved
  identity-aligned successor to the final-reviewed proposal; and
- `project_materials/新加坡区域PM2.5预测项目方案_最终核查修订版.docx`, the preserved
  final-reviewed predecessor.

No reviewed proposal text states that supervisor approval is required before
final-holdout execution. No reviewed proposal text states that supervisor
approval is required before using a PM2.5-only final route. References to the
supervisor describe a discussion version or supervisor brief; they do not
create an approval condition. The only explicit approval language found in the
preserved proposal concerns ethics for a later user study, not model-route or
final-holdout approval.

The proposal contains an apparent sequencing tension that must be read in
context. Its page-1 summary and older work-plan language place 2025-2026 weather
QC before final science. The detailed controlling methodology on pages 5-6,
however, makes the gate specific to **weather-enhanced final evaluation** and
forbids silent post-hoc processing merely to preserve a weather-enhanced
holdout result. Current Tier-0 governance subsequently resolves the strategy:
the final scientific route is PM2.5-only `FG0_PM25`, and unresolved weather
provenance does not block that route.

No supplied university rule or assessment instruction imposes a supervisor-
approval condition for this execution. If an explicit controlling university
rule is later supplied, it overrides this contingency and must be applied
prospectively before execution.

## 3. Proposal logic retained

The following proposal logic remains unchanged:

1. `FG0_PM25` is the defined PM2.5-only forecasting backbone. It contains the
   exact frozen 96-predictor Scenario B contract and does not require weather.
2. Weather is tested for incremental value beyond that backbone. `FG_WIND`
   remains valid development-stage evidence of a small supplementary gain; it
   is not the indispensable definition of the core forecasting task.
3. A weather-enhanced final evaluation requires valid final-period weather
   acquisition, issue-time provenance and QC before holdout access.
4. Final-period weather provenance remains unresolved. That prevents only the
   weather-enhanced route.
5. The proposal explicitly rejects post-hoc weather processing introduced
   merely to preserve a weather-enhanced final result.
6. PM2.5-only final evaluation preserves the core research task: five-region
   continuous PM2.5 concentration forecasting at 1 h, 3 h and 6 h under
   leakage-safe Scenario B timing and matched persistence evaluation.

## 4. Revised gate classification

The earlier record that supervisor confirmation of the PM2.5-only FG0 fallback
"must precede final scientific evaluation" is superseded for current gate
classification as follows:

| Item | Revised classification | Consequence |
|---|---|---|
| Supervisor acknowledgement of the PM2.5-only FG0 route | `PREFERRED / DOCUMENTED IF AVAILABLE` | Continue contact attempts and record later feedback; absence alone is not a methodological or execution blocker unless an explicit university rule requires it |
| Separate explicit one-time Phase 6B execution authorisation | `REQUIRED` | This amendment does not execute or automatically authorise the final run |
| Stale-live-input policy | `OPERATIONAL / DOWNSTREAM` | Remains outside final scientific scoring |
| Lightweight caution/risk-cue depth | `OPERATIONAL / DOWNSTREAM` | Remains outside final scientific scoring |
| Edge/hardware continuation | `OPTIONAL / NON-BLOCKING` | Not required for final scientific evaluation |
| Vision | `OPTIONAL / INACTIVE / NON-BLOCKING` | Not required for final scientific evaluation |
| Weather-enhanced final route | `PROVENANCE-BLOCKED` | Does not block the frozen PM2.5-only route |

This reclassification does not claim that the supervisor approved any route.
It records that no approval requirement exists in the supplied proposal or
current academic evidence and that unavailable acknowledgement is therefore
not a scientific validity condition.

## 5. Scientific protocol preserved unchanged

Protocol `phase6a_fg0_pm25_final_evaluation_v1` remains unchanged in every
scientific respect:

- pooled direct XGBoost `FG0_PM25` only;
- exact 96 ordered Scenario B predictors and frozen feature hash;
- `xgb_p03_deeper_regularized`, seed 20260713 and exactly three horizon models;
- corrected horizon-purged chronology and shared six-hour purge;
- fixed pre-holdout training and final-holdout boundaries;
- matched Scenario B persistence on identical valid rows;
- fixed metrics, macro definition, failure/event summaries and score-release
  lock; and
- no weather, TCN, GRU, Vision, routing, deployment refit, search, early
  stopping or silent fallback inside scientific evaluation.

No model, feature, threshold, metric, route or frozen scientific result is
changed by this amendment.

## 6. Holdout and score-release boundary

No final-holdout result has been viewed. This task performs no model training,
refit, prediction, scoring, target inspection, distribution inspection or
holdout-container hash. The final holdout remains **sealed for scientific evaluation with a recorded byte-level access incident**. This amendment makes no
zero-byte-access claim.

This amendment is frozen before final score release. Once the one-time final
scientific score is released, later supervisor feedback will be documented as
feedback received after the freeze. It may inform interpretation, operational
presentation or future work, but it will not retroactively alter, replace,
retune, rescore or suppress the already released scientific result.

## 7. Execution consequence and technical acknowledgement

After this amendment is committed, the unavailable supervisor acknowledgement
is no longer a governance blocker. Phase 6B may proceed only after a separate
explicit one-time execution authorisation and a fresh no-holdout-access
preflight confirming the exact frozen protocol and one-time output state.

The historical Phase 6B acknowledgement token contains the words
`SUPERVISOR_FG0_FALLBACK_CONFIRMED`. It must not be used because no such
confirmation is claimed. Before execution, the technical guard must be updated
through an amendment-aware, identity-preserving successor acknowledgement and
re-preflighted without holdout access. That narrow guard reconciliation does
not reopen model selection or change the scientific protocol.

## 8. Authority and audit trail

This document is a versioned successor for one governance classification only.
It does not rewrite or invalidate:

- `reports/phase6a_pre_final_strategy_freeze.md`;
- `reports/tables/phase6a_strategy_freeze.json`;
- `reports/phase6b_final_holdout_execution_preflight.md`; or
- `reports/tables/phase6b_final_holdout_preflight.json`.

Those files remain accurate historical records of the classifications and
technical state at their recorded dates. This amendment controls the current
supervisor-unavailable contingency. Phase 6A continues to control every frozen
scientific choice, and Phase 6B continues to control the fail-closed runner
design except for the superseded supervisor-confirmation gate and its obsolete
acknowledgement wording.

## Decision table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Reclassify supervisor acknowledgement as preferred, not blocking | No proposal or supplied university rule requires approval; FG0 is already frozen and scientifically eligible | Indefinite block from unavailable acknowledgement | A later explicit university rule may require a renewed stop | Continue contact; fail closed only if such a rule is supplied |
| Preserve FG0 as the final route | Proposal and Phase 6A define the PM2.5-history backbone; weather provenance is unresolved | Post-hoc weather repair or route substitution | Small development weather gain is omitted from final route | Execute only the unchanged FG0 protocol |
| Keep operational items downstream | They do not change historical model, population or metrics | Make stale/risk/hardware/Vision scientific blockers | Operational presentation remains incomplete | Resolve separately without delaying scientific scoring |
| Freeze the amendment before score release | Prevents later feedback or scores from changing the decision | Retroactive route or gate change | Later feedback may disagree | Document feedback prospectively without altering released scores |

**PHASE 6B1 CONTINGENCY AMENDMENT READY**
