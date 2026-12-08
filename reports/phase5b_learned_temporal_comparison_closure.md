# Phase 5B Learned-Temporal Comparison Closure

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Closure date:** 2026-09-17 (Asia/Singapore)  
**Verdict:** `PHASE 5B LEARNED-TEMPORAL COMPARISON CLOSED`

## Matched comparison boundary

This closure compares only the corrected six-fold
`phase2_chronological_v2_horizon_purged` Scenario B development population.
Persistence, `FG0_PM25`, TCN `tcn_01` and GRU `gru_01` use matched target rows,
regions and horizons. No older eight-fold result is included. `FG_WIND` is not
part of this PM2.5-only learned-temporal replacement test because it uses an
additional weather modality. The 648 FG0/persistence outer metric rows in each
neural release match exactly.

No model was fitted or refitted for this closure. The TCN evidence remains
unchanged. The completed GRU ledger/checkpoints/results were validated read-only
after family lock and outer-score release. The final holdout was not accessed.

## Six-fold development comparison

Equal-region macro metrics averaged over six folds and, for the neural models,
three fixed seeds are:

| Horizon | Persistence MAE / RMSE | FG0 MAE / RMSE | TCN MAE / RMSE | GRU MAE / RMSE |
|---:|---:|---:|---:|---:|
| 1 h | 3.972639 / 5.424835 | 3.502104 / 4.659915 | 3.743637 / 4.994892 | 3.777887 / 5.057037 |
| 3 h | 4.793364 / 6.463636 | 3.993549 / 5.269040 | 4.344195 / 5.759804 | 4.454445 / 5.874567 |
| 6 h | 5.399151 / 7.213695 | 4.317478 / 5.672794 | 4.689419 / 6.197937 | 4.832043 / 6.344364 |

MAE comparisons are:

| Horizon | GRU minus FG0 | GRU vs FG0 | TCN minus FG0 | TCN vs FG0 | GRU vs persistence | TCN vs persistence | FG0 vs persistence |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 h | +0.275783 | +7.8748% | +0.241533 | +6.8968% | -4.9023% | -5.7645% | -11.8444% |
| 3 h | +0.460896 | +11.5410% | +0.350646 | +8.7803% | -7.0706% | -9.3706% | -16.6859% |
| 6 h | +0.514566 | +11.9182% | +0.371941 | +8.6148% | -10.5036% | -13.1453% | -20.0341% |

Both neural candidates improve on persistence, but both are worse than FG0 at
all three horizons. TCN is also better than GRU at all three horizons, but TCN
itself fails the predeclared FG0 replacement rule; ranking the two unsuccessful
neural candidates does not create promotion eligibility.

## Threshold adjudication and closed conclusion

GRU fails the frozen rule's required predictive conditions: negative gain at
every horizon, 0/6 seed-mean fold wins at every horizon, 0/3 positive-gain
seeds at every horizon, 0/18 macro fold-seed MAE wins at every horizon, RMSE
degradation above 1% at every horizon, and disallowed systematic degradation
in all five regions. GRU passes only the integrity, paired-row and
reproducibility condition. TCN had already failed the same replacement rule.

Therefore:

- TCN is `COMPLETE` and does not replace FG0;
- GRU is `COMPLETE` and does not replace FG0;
- neither neural candidate is promoted;
- no post-hoc neural tuning, extra epoch, seed, configuration or family is
  authorised;
- Phase 5B is closed; and
- `FG0_PM25` is the final Phase 5B PM2.5-only development candidate/default to
  carry into Strategy Freeze.

This does not pre-empt the complete-strategy decision. `FG_WIND` remains a
separate weather-enhanced development candidate/reference, but the unresolved
2025-2026 weather provenance keeps the weather-enhanced final route blocked.
The PM2.5-only `FG0_PM25` route remains available as the fallback if that
provenance is unresolved at Strategy Freeze.

## Strategy-Freeze handoff

The next scientific governance gate is Strategy Freeze. It must predeclare the
complete model/modality/routing/fallback/uncertainty/deployment strategy before
any one-time Phase 6 evaluation. This closure does not authorise Strategy
Freeze implementation, final-holdout opening, weather acquisition, Vision,
routing or deployment extension.

The final holdout remains **sealed for scientific evaluation with a recorded
byte-level access incident**.

## Current report v0.5.1 successor-update map

`Singapore_PM25_Short_Horizon_Forecasting_Report_v0.5.1_A5.docx` remains
unchanged and must not be overwritten. A future versioned successor should
update these exact locations from the new Tier-1 evidence:

1. running title/subtitle line: replace “TCN Milestone” with the closed
   learned-temporal milestone;
2. opening status table: update “Stable evidence”, “Remaining model
   comparison”, “Gated final stage” and “Current technical gate” rows;
3. opening working-version note: remove the GRU-pending qualification;
4. Abstract: add GRU metrics and the neither-neural-replaces-FG0 conclusion,
   while retaining the qualified holdout wording;
5. Fig. 1 caption: replace “after GRU and Strategy Freeze” with Strategy Freeze
   as the next gate;
6. Section II scope paragraph and RQ6 status row: mark the matched TCN/GRU
   question answered on development folds;
7. Section V-D, “Phase 5B learned temporal comparison”: replace the GRU-pending
   sentence with the completed `gru_01` setup and frozen no-tuning boundary;
8. Section VI-G, “TCN development comparison”: expand/rename it to the closed
   learned-temporal comparison and add the matched persistence/FG0/TCN/GRU
   table plus GRU variability and threshold outcome;
9. Section VII-C evidence-before-final-evaluation table: mark Phase 5B complete
   and make Strategy Freeze the next gate;
10. Section VIII Discussion: add the GRU negative result and the joint
    complexity conclusion;
11. Section IX Limitations and its status table: replace GRU-pending text with
    bounded single-architecture/30-epoch and development-only limitations;
12. Section X Development Status and Next Steps: mark TCN and GRU complete,
    Phase 5B closed, and Strategy Freeze next;
13. Section XI Conclusion: state that neither neural candidate replaces FG0
    and retain final-selection/final-holdout qualification;
14. Appendix A: add GRU plan/run/lock identities, 91-fit/checkpoint/result counts,
    repeat 0.0 and reconciliation tolerances;
15. Appendix B: add a versioned post-v0.5.1 successor milestone without changing
    the existing v0.5.1 or future-final rows; and
16. Appendix C checklist: replace “run GRU and close Phase 5B” with “complete
    Strategy Freeze”, retaining the one-time final-evaluation gate.

No final-dissertation wording should be introduced until Strategy Freeze and
the authorised one-time final evaluation are complete.

## Evidence paths

- `reports/phase5b_gru_development_milestone_summary.md`
- `reports/tables/phase5b_gru_vs_fg0_tcn_persistence.csv`
- `reports/tables/phase5b_gru_development_milestone_manifest.json`
- `reports/phase5b_tcn_development_milestone_summary.md`
- `experiments/deep/phase5b_gru/phase5b_deep_temporal_v1_1_compute_amendment/run_06f0a0b2aa6619352b63/metrics/outer_metric_summary.csv`
- `experiments/deep/phase5b_tcn/phase5b_deep_temporal_v1_1_compute_amendment/run_ceffc178f5554b5bf5b4/metrics/outer_metric_summary.csv`
