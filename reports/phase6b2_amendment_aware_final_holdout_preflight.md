# Phase 6B2 — Amendment-Aware Final Holdout Preflight Refresh

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features

**Preflight date:** 2026-09-18 (Asia/Singapore)

**Frozen protocol:** `phase6a_fg0_pm25_final_evaluation_v1`

**Scope:** no-holdout-access readiness only

**Verdict:** `PHASE 6B2 FINAL HOLDOUT READY`

## 1. Outcome and authority

Phase 6B1 is authoritative for the supervisor-unavailable contingency. Its
identity is `phase6b1_supervisor_unavailable_contingency_amendment_v1`, and its
byte-level SHA-256 is
`cc95c1f59667694e556dfda87f697f42b98394d0adae1f4bf0915ff0eeec83f7`.
Supervisor acknowledgement is `PREFERRED / DOCUMENTED IF AVAILABLE`; no
supervisor approval is claimed. An explicit controlling university rule, if
later supplied before execution, would still fail closed.

Phase 6A remains the authority for every scientific choice. Its Strategy
Freeze identity is `phase6a_pre_final_strategy_freeze_v1`; the machine-readable
freeze SHA-256 is
`311e1ce54068c8c9b3aaf9149ab9bf9d727d2568459aafaf16b3c89a27da7a0c`.
The final scientific protocol remains
`phase6a_fg0_pm25_final_evaluation_v1` and is unchanged.

The amendment-aware gate is ready for a separate deliberate one-time
scientific authorisation. The dry-run does not itself grant that authorisation.
Scientific final-evaluation count remains **0**.

## 2. Versioned gate reconciliation

Historical Phase 6B evidence and `configs/phase6b_final_evaluation_v1.json`
remain unchanged. Successor `configs/phase6b_final_evaluation_v2.json` changes
only governance and acknowledgement fields:

- it binds the exact Phase 6B1 identity and SHA-256;
- it records the supervisor classification without claiming approval;
- it replaces the obsolete supervisor-confirmation token with a deliberate
  one-time authorisation token; and
- it binds publication-only recovery to the same Strategy Freeze and amendment.

All scientific sections are identical between v1 and v2: protocol, Strategy
Freeze, model, feature contract, population, input rule, metrics, prohibited
routes, publication paths and post-score rules. The historical v1 config retains
SHA-256
`985947e17d19cf7bd9e30bf629e61f501bfa71edd33d647fc81511dfd21c6bc8`.

## 3. New one-time acknowledgement

The required execution acknowledgement is:

`AUTHORISE_ONCE_PHASE6A_FG0_PM25_FINAL_EVALUATION_V1_UNDER_PHASE6B1_SUPERVISOR_UNAVAILABLE_CONTINGENCY_AMENDMENT_V1_AMENDMENT_CC95C1F59667694E556DFDA87F697F42B98394D0ADAE1F4BF0915FF0EEEC83F7_STRATEGY_311E1CE54068C8C9B3AAF9149AB9BF9D727D2568459AAFAF16B3C89A27DA7A0C`

This token references the frozen protocol, the Phase 6B1 amendment identity and
hash, and the Strategy Freeze hash. It requires an explicit deliberate
one-time action and does not state or imply supervisor approval.

The former token containing `SUPERVISOR_FG0_FALLBACK_CONFIRMED` is retired.
Guard tests confirm that it is rejected with both the current v2 config and the
historical v1 config before any modelling input can be opened.

## 4. Scientific execution semantics preserved

The refreshed gate retains exactly:

- pooled direct XGBoost `FG0_PM25` only;
- `xgb_p03_deeper_regularized` and seed `20260713`;
- the exact 96-feature Scenario B contract, ordered feature hash
  `9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4`;
- North, South, East, West and Central;
- horizons 1 h, 3 h and 6 h;
- `phase2_chronological_v2_horizon_purged` and the shared six-hour purge;
- pre-holdout-only fitting through issue time
  `2025-05-31T12:00:00+08:00`, with latest training target
  `2025-05-31T18:00:00+08:00`;
- the frozen metric, persistence, failure/event and result schemas;
- no weather route, TCN, GRU, routing change or deployment refit; and
- no search, early stopping, silent fallback or post-score tuning.

## 5. Fresh no-access dry-run

The fresh dry-run passed:

- Strategy Freeze identity and SHA-256;
- Phase 6B1 amendment identity, status and SHA-256;
- successor acknowledgement and retirement classification;
- protocol, p03 configuration, seed, feature order/hash, split and population;
- clean release, staging and execution-lock state;
- absence of an existing final-score release;
- Python and required package reporting;
- disk and RAM observation/readiness; and
- zero scientific final evaluations.

The captured environment reported 81,109,061,632 free disk bytes against the
10,737,418,240-byte floor and 13,870,915,584 available physical-memory bytes
against the 4,294,967,296-byte floor. The recorded successor identities are:

- config SHA-256:
  `a938cfb0600c18bbfc16a9252dcfa940dbc041d29db9971fa008863a2ef0add9`;
- runner SHA-256:
  `8dca5277c110cf5b9a0203ad81bfcbdd79557cafad987f020032b3de64e8a93e`;
- execution-engine SHA-256:
  `6e0f8c7bed66b054d0dae9b99ace999809f52860f56de86ad32ec64c6144d76f`.

The machine-readable record is
`reports/tables/phase6b2_final_holdout_preflight.json`.

## 6. Holdout boundary

The dry-run checked only whether the recorded input path exists. It did not open
or hash the PM2.5 container, load or inspect a final-holdout row or target, fit
or refit a model, generate a prediction, or compute a score. Counts are:

- input opened: false;
- input container hashed: false;
- final-holdout rows loaded: 0;
- final-holdout targets inspected: 0;
- final-holdout rows scored: 0; and
- scientific final-evaluation count: 0.

The final holdout remains **sealed for scientific evaluation with a recorded
byte-level access incident**. This preflight makes no zero-byte-access claim.

## 7. Exact PowerShell commands

### A. Fresh no-holdout-access dry-run

```powershell
$env:PYTHONPATH=(Resolve-Path 'src').Path
& .\.venv\Scripts\python.exe scripts\run_phase6b_final_evaluation.py --dry-run
```

### B. One-time final scientific execution

Run only after a separate deliberate scientific authorisation:

```powershell
$env:PYTHONPATH=(Resolve-Path 'src').Path
& .\.venv\Scripts\python.exe scripts\run_phase6b_final_evaluation.py --execute --acknowledge 'AUTHORISE_ONCE_PHASE6A_FG0_PM25_FINAL_EVALUATION_V1_UNDER_PHASE6B1_SUPERVISOR_UNAVAILABLE_CONTINGENCY_AMENDMENT_V1_AMENDMENT_CC95C1F59667694E556DFDA87F697F42B98394D0ADAE1F4BF0915FF0EEEC83F7_STRATEGY_311E1CE54068C8C9B3AAF9149AB9BF9D727D2568459AAFAF16B3C89A27DA7A0C'
```

### C. Publication-only recovery

Use only after an already completed scored staging directory exists and atomic
publication alone failed:

```powershell
$env:PYTHONPATH=(Resolve-Path 'src').Path
& .\.venv\Scripts\python.exe scripts\run_phase6b_final_evaluation.py --recover-publication --acknowledge-recovery 'RECOVER_PUBLICATION_ONLY_PHASE6A_FG0_PM25_FINAL_EVALUATION_V1_UNDER_PHASE6B1_SUPERVISOR_UNAVAILABLE_CONTINGENCY_AMENDMENT_V1_AMENDMENT_CC95C1F59667694E556DFDA87F697F42B98394D0ADAE1F4BF0915FF0EEEC83F7_STRATEGY_311E1CE54068C8C9B3AAF9149AB9BF9D727D2568459AAFAF16B3C89A27DA7A0C'
```

Commands B and C were not executed.

## 8. Readiness decision

There are no remaining preflight or governance blockers under the supplied
evidence. Supervisor acknowledgement remains preferred and contact should
continue, but its present absence is not a blocker unless a controlling
university rule is supplied before execution. Stale-live-input policy and
risk-cue depth remain operational; hardware and Vision remain optional.

One-time execution is now safe to authorise through a separate deliberate
decision using the exact token above. This report and dry-run do not themselves
grant that authorisation.

**PHASE 6B2 FINAL HOLDOUT READY**
