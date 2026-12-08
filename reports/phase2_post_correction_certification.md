# Phase 2 Post-Correction Certification

Certification date: 2026-07-13 (Asia/Singapore)  
Scope: corrected Phase 2 PM2.5 ingestion, split, naive-baseline, metric, leakage, reporting and reproducibility artifacts only.  
Excluded: XGBoost, Phase 3 implementation and final-holdout evaluation.

## Final Verdict

**PASS WITH MINOR CORRECTIONS**

The corrected `phase2_chronological_v2_horizon_purged` state passes the scientific certification checks. The minor corrections made during this review were traceability labels only: current predictions/tables/audits/plot now identify v2, the generated completion report explicitly supersedes v1, and earlier v1 completion/readiness text is visibly historical. No split boundary, baseline formula, modelling scope or metric value was changed by those labeling corrections.

Phase 3 is approved to begin, subject to keeping the final holdout sealed and retaining the strict target-time purge for all later model training and selection.

## Evidence and Execution

- Immutable input: `data/raw/pm25/20260710T175440+0800/Historical1hrPM2.5.csv`
- Verified raw SHA-256 before and after all runs: `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`
- Preserved v1 comparison source: Git commit `f79a545acd0c99c0fff64c32af56a97b79416994`, file `reports/tables/baseline_metrics_summary.csv`
- Corrected split: `phase2_chronological_v2_horizon_purged`
- Pipeline command: bundled Python 3.12.13 running `scripts/run_phase2_pm25_pipeline.py --raw-csv data/raw/pm25/20260710T175440+0800/Historical1hrPM2.5.csv`
- The pipeline was executed twice after the final traceability correction. Both executions completed successfully and produced identical checksums for all 12 compared outputs.

The pipeline parses the complete immutable source as required to regenerate the derived dataset, but it does not select, score, summarize or inspect final-holdout PM2.5 values. This certification used holdout timestamps only to test isolation.

## Horizon-Aware Training/Validation Boundaries

Required rule: `max(training target_time) < min(validation issue_time)`.

| Fold | Horizon | max(training target_time) | min(validation issue_time) | Result |
|---|---:|---|---|---|
| 01 | 1h | 2023-06-11T07:00:00+08:00 | 2023-06-11T13:00:00+08:00 | PASS |
| 01 | 3h | 2023-06-11T09:00:00+08:00 | 2023-06-11T13:00:00+08:00 | PASS |
| 01 | 6h | 2023-06-11T12:00:00+08:00 | 2023-06-11T13:00:00+08:00 | PASS |
| 02 | 1h | 2023-09-09T07:00:00+08:00 | 2023-09-09T13:00:00+08:00 | PASS |
| 02 | 3h | 2023-09-09T09:00:00+08:00 | 2023-09-09T13:00:00+08:00 | PASS |
| 02 | 6h | 2023-09-09T12:00:00+08:00 | 2023-09-09T13:00:00+08:00 | PASS |
| 03 | 1h | 2023-12-08T07:00:00+08:00 | 2023-12-08T13:00:00+08:00 | PASS |
| 03 | 3h | 2023-12-08T09:00:00+08:00 | 2023-12-08T13:00:00+08:00 | PASS |
| 03 | 6h | 2023-12-08T12:00:00+08:00 | 2023-12-08T13:00:00+08:00 | PASS |
| 04 | 1h | 2024-03-07T07:00:00+08:00 | 2024-03-07T13:00:00+08:00 | PASS |
| 04 | 3h | 2024-03-07T09:00:00+08:00 | 2024-03-07T13:00:00+08:00 | PASS |
| 04 | 6h | 2024-03-07T12:00:00+08:00 | 2024-03-07T13:00:00+08:00 | PASS |
| 05 | 1h | 2024-06-05T07:00:00+08:00 | 2024-06-05T13:00:00+08:00 | PASS |
| 05 | 3h | 2024-06-05T09:00:00+08:00 | 2024-06-05T13:00:00+08:00 | PASS |
| 05 | 6h | 2024-06-05T12:00:00+08:00 | 2024-06-05T13:00:00+08:00 | PASS |
| 06 | 1h | 2024-09-03T07:00:00+08:00 | 2024-09-03T13:00:00+08:00 | PASS |
| 06 | 3h | 2024-09-03T09:00:00+08:00 | 2024-09-03T13:00:00+08:00 | PASS |
| 06 | 6h | 2024-09-03T12:00:00+08:00 | 2024-09-03T13:00:00+08:00 | PASS |
| 07 | 1h | 2024-12-02T07:00:00+08:00 | 2024-12-02T13:00:00+08:00 | PASS |
| 07 | 3h | 2024-12-02T09:00:00+08:00 | 2024-12-02T13:00:00+08:00 | PASS |
| 07 | 6h | 2024-12-02T12:00:00+08:00 | 2024-12-02T13:00:00+08:00 | PASS |
| 08 | 1h | 2025-03-02T07:00:00+08:00 | 2025-03-02T13:00:00+08:00 | PASS |
| 08 | 3h | 2025-03-02T09:00:00+08:00 | 2025-03-02T13:00:00+08:00 | PASS |
| 08 | 6h | 2025-03-02T12:00:00+08:00 | 2025-03-02T13:00:00+08:00 | PASS |

Result: **24/24 strict checks passed**. The shared six-row maximum-horizon purge is conservative at 1h and 3h; at 6h it leaves the latest training target one hour before validation begins.

## Final-Holdout Isolation

The exact sealed issue-time interval is:

- start: `2025-05-31T19:00:00+08:00`
- end: `2026-05-31T18:00:00+08:00`

| Isolation check | Independent result |
|---|---:|
| Validation issue times at or after holdout start | 0 |
| Validation target times at or after holdout start | 0 |
| Training target times at or after holdout start, across all fold/horizon/region combinations | 0 |
| Baseline metric input rows using holdout observations | 0 |
| Model metric rows using holdout observations | 0; no fitted model or model-metric artifact exists in Phase 2 |

The regenerated validation artifact contains 259,200 rows. Its issue-time range is `2023-06-11T13:00:00+08:00` through `2025-05-31T12:00:00+08:00`; its latest target is `2025-05-31T18:00:00+08:00`, strictly before the holdout start. The 360 fold-level metric rows and 45 summary rows were independently recomputed from this artifact. Summary keys matched exactly; the largest numerical recomputation difference was `8.8817841970012523e-16`, attributable to floating-point operation order.

## Corrected Baseline Metrics

All units are PM2.5 concentration in `ug/m3`; each summary result uses `n = 17,280` common validation rows per horizon/region. Full precision is in `reports/tables/baseline_metrics_summary.csv`.

| Horizon | Region | Persistence MAE / RMSE | Previous-day MAE / RMSE | Rolling-median MAE / RMSE |
|---:|---|---:|---:|---:|
| 1h | central | 3.0624 / 4.1734 | 6.4500 / 8.8225 | 4.9210 / 6.6463 |
| 1h | east | 3.3144 / 4.5694 | 6.2556 / 8.6898 | 4.5545 / 6.2875 |
| 1h | north | 2.8245 / 3.9852 | 4.7815 / 6.7469 | 3.5742 / 5.0156 |
| 1h | south | 3.3233 / 4.5394 | 5.2847 / 7.2302 | 3.7999 / 5.2031 |
| 1h | west | 2.5770 / 3.6662 | 5.5053 / 7.6887 | 3.9895 / 5.6475 |
| 3h | central | 4.9268 / 6.6888 | 6.4503 / 8.8226 | 5.2023 / 6.9774 |
| 3h | east | 4.7337 / 6.4513 | 6.2555 / 8.6897 | 4.7907 / 6.5910 |
| 3h | north | 3.9876 / 5.6105 | 4.7815 / 6.7469 | 3.7243 / 5.1996 |
| 3h | south | 4.3595 / 5.9152 | 5.2855 / 7.2307 | 3.9628 / 5.4157 |
| 3h | west | 4.0502 / 5.7150 | 5.5057 / 7.6890 | 4.2200 / 5.9197 |
| 6h | central | 6.1850 / 8.2488 | 6.4505 / 8.8226 | 5.4511 / 7.2853 |
| 6h | east | 5.5034 / 7.4537 | 6.2552 / 8.6896 | 5.0312 / 6.9151 |
| 6h | north | 4.5789 / 6.3724 | 4.7815 / 6.7469 | 3.8446 / 5.3501 |
| 6h | south | 4.7899 / 6.4382 | 5.2858 / 7.2309 | 4.1204 / 5.6301 |
| 6h | west | 4.8735 / 6.8618 | 5.5063 / 7.6894 | 4.4183 / 6.1717 |

## V1 Versus V2

`reports/tables/phase2_v1_vs_v2_metrics.csv` contains all 45 horizon/region/baseline rows from the original v1 summary and their corrected v2 counterparts, with both MAE and RMSE. Absolute difference is `abs(v2 - v1)`; percentage difference is the signed relative change `(v2 - v1) / v1 * 100`, so a negative percentage means the corrected value is lower.

- Largest absolute MAE change, and largest percentage change across either metric: 1h South shifted rolling median, `3.8015625` to `3.7998842592592594`; absolute change `0.001678240740740744 ug/m3`, signed change `-0.044146077849324956%`.
- Largest absolute RMSE change: 1h South persistence, `4.5409785411418886` to `4.539353386405014`; absolute change `0.0016251547368746344 ug/m3`, signed change `-0.035788646040726894%`.
- No best-baseline identity changed in any of the 15 horizon/region comparisons.

The defects materially changed the **validity** of the earlier scientific evidence: v1 could not support leakage-safe or sealed-holdout claims. They did **not** materially change the corrected numerical baseline conclusions. Persistence remains best for all regions at 1h; at 3h, the shifted rolling median is best for North and South while persistence remains best for Central, East and West; at 6h, the shifted rolling median is best for all five regions. Previous-day same-hour is never the best baseline. The earlier v1 result values must still not be cited because their provenance was invalid.

## Supersession and Regeneration Audit

No historical audit evidence was deleted. The complete v1 metric table remains recoverable from Git commit `f79a545acd0c99c0fff64c32af56a97b79416994`, the original defects remain documented in `reports/phase2_adversarial_audit.md`, and all v1/v2 summary values are preserved in the comparison CSV.

| Surface | Certification result |
|---|---|
| Root README | Explicitly says v1 metrics, tables, plot and completion/leakage claims are superseded; points to this certification. |
| `PROGRESS.md` | Original v1 completion section is marked `SUPERSEDED`; its incorrect holdout/readiness claims are annotated; the certification session is recorded. |
| `DECISIONS.md` | Preserves the v1 invalidation decision and records acceptance of v2 after certification. |
| Completion report | Regenerated from code with the current v2 split identifier and an explicit v1 supersession warning. |
| Leakage reports | Regenerated and identify `phase2_chronological_v2_horizon_purged`; machine-readable checks report zero holdout issue/target rows. |
| Current result tables | Regenerated after the embargo fix; every row in both current tables includes the v2 `split_version`. |
| Persistence figure | Regenerated after the embargo fix; its title includes the v2 split identifier. |
| Documentation | The adversarial audit has a historical-evidence banner; no v1 metric/plot/completion claim is presented as a current result. |

The final corrected table/plot checksums differ from their v1 Git versions, and their modification times were refreshed by the certification reruns. Their contents were regenerated from the v2 summary rather than manually edited.

## Reproducibility Checksums

| Output | Run 1 SHA-256 | Run 2 identical |
|---|---|---|
| Processed wide CSV | `6cf0f596fbffc6b667ff931d0733228d9b03d383eb2ef02de0559b5277c8000e` | Yes |
| Processed long CSV | `e7e4f713d2cd07ddab74fd2c4af5206d08e3470563417df5e20951a146170b28` | Yes |
| V2 split manifest | `093f659436657de193b532e5ffbf0518333c03443dfc10cddfbac62269f541c6` | Yes |
| Validation predictions | `cb92bf8ca9b48d388c898701bd3c5da05da60f0322b034c97a8d5cbba2178640` | Yes |
| Metrics by split | `c2a72bbf5dbe03340d9d60556eef5703a68da60f209187ca60a9a150161f332d` | Yes |
| Metrics summary | `f6335644c3cf340936f439fb85e67c83d1cef968d6b75d1429119a25acc5d796` | Yes |
| Leakage audit JSON | `34a871f8d9e4f5c94768800d06a59b2bee1bc309de5ee7a7c49b96b49e417aee` | Yes |
| Data-quality JSON | `0a36c2a1e385d1dd28fa24564b4dca431a78fee730c76038fee7a9f84c677702` | Yes |
| Missingness SVG | `f14f09d89a1176871614a79668b26b90ac5337a013fc778b69639e4e6ad4dc01` | Yes |
| Corrected persistence SVG | `c91d68b4ff145e51bdbaf5b018bceaca923522c1a8f3111e468a69ffd7eb72ce` | Yes |
| Generated completion report | `1735689dfb46d21c3576fbf3c8132606a8b167e13367ec2278365535ad5d41b8` | Yes |
| Copied source manifest | `38fe6880054dbe7f4faf2d0834df25708fa7ab4ff2ddd3ac3b1f71dfa2682790` | Yes |

## Quality Checks

- Unit tests: `python -m unittest discover -s tests -v` -> **12/12 passed** in 0.068 seconds on the final run.
- Python compilation: `python -m compileall -q src scripts tests` -> **passed**.
- Ruff: unavailable in the bundled runtime (`No module named ruff`); recorded as a tooling limitation only and not treated as a scientific failure.
- `git diff --check` -> **passed**; only Windows line-ending conversion warnings were emitted.

## Remaining Limitations

- The sealed final holdout remains unevaluated, so these are validation-baseline results, not final forecasting-performance results.
- Phase 2 remains baseline-only by this task's scope; no conclusion about XGBoost performance is made.
- The repository still lacks a locked dependency/project environment, and Ruff is not installed.
- The source contains six region-wide missing hourly rows created by conservative conflict/gap handling, and timestamp interval semantics remain an explicit source-documentation assumption.
- Later Phase 3/feature work must preserve preprocessing-within-fold discipline and the same strict target-time isolation; this certification does not pre-certify future features or models.

## Phase 3 Gate

**Approved.** Phase 3 may begin using only the corrected v2 artifacts and split policy. The sealed final holdout must remain unopened and unavailable to feature selection, hyperparameter selection, diagnostics and interim performance claims.
