# Phase 5B GRU Development Milestone Summary

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Milestone date:** 2026-09-17 (Asia/Singapore)  
**Status:** GRU development evaluation complete; Phase 5B learned-temporal comparison closed

## Scientific objective and frozen scope

The predeclared GRU baseline tests whether a learned recurrent representation
improves direct 1 h, 3 h and 6 h five-region PM2.5 forecasts over the frozen
engineered-feature XGBoost `FG0_PM25` reference. It uses the same Scenario B
issue-time boundary, 168-hour PM2.5-only sequence ending at `t-1`, target rows,
six horizon-purged outer folds and seeds as the completed TCN baseline. No TCN
or GRU fit was run or rerun during this closure task, and no checkpoint was
modified.

The evaluated candidate is GRU `gru_01`: one stateless, unidirectional,
single-layer width-64 PyTorch GRU with 17,089 trainable parameters and the
predeclared prediction head. The plan is
`5fba4f14a6716c1f53260bc78379e19e215fd4a7c35f93f48e1156df26ab79d6` in
run `run_06f0a0b2aa6619352b63` under
`phase5b_deep_temporal_v1_1_compute_amendment`.

## Completion, identities and integrity

All 91 authorised fits are complete: 18 epoch-selection fits, 18 full-inner
refits, 54 outer refits and one fixed repeat, with 0 pending, running,
interrupted or failed. The maximum authorised schedule was 2,730 fit-epochs.

Read-only reconciliation established:

- 91 unique plan IDs, ledger IDs and checkpoint directories match exactly;
- all 91 checkpoint manifests match their plan/configuration/data/runtime
  identities and their ledger canonical hashes;
- all 273 declared checkpoint member files match declared size and SHA-256;
- 364 total checkpoint files are present, including 91 manifests, with no
  partial or failure residue;
- the family lock contains the same 91 ordered checkpoint hashes and is bound
  to lock hash
  `f7a7e3d27fbf5b25f14114b56d90a26858c5e4a87edaf5900766dd8f4155ea71`;
- outer scores were released only after the family lock; `plan_mutated=false`
  and `continuation_changed_by_outer_scores=false`;
- all 54 outer cell identities match the 54 planned/ledger outer refits, and
  every cell prediction/metric checksum matches its evaluation manifest;
- the released 583,200 prediction rows and 972 metric rows equal the union of
  the 54 cells exactly, with zero duplicate prediction keys;
- all 648 matched FG0/persistence outer metric rows in the GRU release equal
  the corresponding TCN-release reference rows exactly;
- the 54-row summary recomputes from the authoritative metric table within
  `1.78e-15` maximum absolute difference; metrics recomputed from serialized
  predictions differ by at most `2.38e-08` because the authoritative metrics
  were calculated before prediction CSV float serialization; and
- the fixed 10,800-row repeat passed at tolerance `1e-6` with maximum absolute
  prediction difference `0.0` and was not used for outer selection.

The released aggregate SHA-256 identities are:

| Artefact | SHA-256 |
|---|---|
| `outer_predictions.csv` | `02a23f6839ef050ba8ba107714a2e7c5f4608b0240a2a0d4e05fe31c1976eee4` |
| `outer_metrics.csv` | `fcba6a2ea4e9154778fb06541fc0331c63c937650646852f000a338b51c483b7` |
| `outer_metric_summary.csv` | `e4c71566059e582d0af333dae436e9321d40cb44eee2f4d94a8ce72bc9cf3738` |

## Authoritative macro results

Equal-region macro metrics below are averaged equally over six outer folds and
three seeds. Macro RMSE is the mean of regional RMSE values, not pooled-row
RMSE.

| Horizon | GRU MAE | GRU RMSE | FG0 MAE | FG0 RMSE | Persistence MAE | Persistence RMSE |
|---:|---:|---:|---:|---:|---:|---:|
| 1 h | 3.7778868596 | 5.0570372632 | 3.5021036884 | 4.6599147771 | 3.9726388889 | 5.4248348186 |
| 3 h | 4.4544450569 | 5.8745669840 | 3.9935488040 | 5.2690404006 | 4.7933641975 | 6.4636362539 |
| 6 h | 4.8320434243 | 6.3443636046 | 4.3174776605 | 5.6727942674 | 5.3991512346 | 7.2136949248 |

GRU improves MAE over persistence by 4.9023%, 7.0706% and 10.5036% at 1 h,
3 h and 6 h. It is nevertheless worse than `FG0_PM25` by absolute MAE
0.2757831712, 0.4608962529 and 0.5145657638 µg/m³, or 7.8748%, 11.5410% and
11.9182%. Its RMSE is also worse than FG0 by 8.5221%, 11.4922% and 11.8384%.

## Fold, seed and regional variability

Seed-mean GRU macro MAE across the six folds was:

| Horizon | Fold 01 | Fold 02 | Fold 03 | Fold 04 | Fold 05 | Fold 06 | Population SD | FG0 fold wins |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 h | 3.566733 | 4.552404 | 2.992498 | 3.761727 | 3.704840 | 4.089118 | 0.476753 | 0/6 |
| 3 h | 4.131694 | 5.577794 | 3.323851 | 4.426475 | 4.285014 | 4.981842 | 0.701422 | 0/6 |
| 6 h | 4.441140 | 6.085244 | 3.595907 | 4.720712 | 4.769079 | 5.380179 | 0.771164 | 0/6 |

Six-fold mean GRU macro MAE by seed was:

| Horizon | Seed 20260713 | Seed 20260714 | Seed 20260715 | Population SD | Positive-gain seeds vs FG0 |
|---:|---:|---:|---:|---:|---:|
| 1 h | 3.758124 | 3.787018 | 3.788519 | 0.013988 | 0/3 |
| 3 h | 4.407957 | 4.463944 | 4.491434 | 0.034735 | 0/3 |
| 6 h | 4.852757 | 4.793551 | 4.849823 | 0.027245 | 0/3 |

Regional GRU MAE/RMSE was:

| Horizon | North | South | East | West | Central |
|---:|---:|---:|---:|---:|---:|
| 1 h | 3.164939 / 4.301559 | 3.545265 / 4.662477 | 4.236615 / 5.638143 | 3.500294 / 4.774579 | 4.442320 / 5.908429 |
| 3 h | 3.598648 / 4.738825 | 4.170555 / 5.358154 | 5.043948 / 6.661952 | 4.137547 / 5.554951 | 5.321528 / 7.058952 |
| 6 h | 3.866439 / 4.985660 | 4.499750 / 5.790017 | 5.542879 / 7.294730 | 4.398372 / 5.897509 | 5.852777 / 7.753902 |

No horizon-region aggregate beats FG0 (0/5 regions at each horizon). Under the
predeclared seed-mean 18 fold/horizon-cell rule, every region has positive mean
MAE delta and more losses than wins: Central 0/18 wins, East 0/18, North 1/18,
South 3/18 and West 0/18. All five therefore trigger the rule's disallowed
systematic-degradation condition.

## Predeclared promotion rule

The frozen rule required all five conditions, not a favourable subset:

1. At least 1% MAE gain over FG0 at every horizon: **FAIL**. GRU gain is
   -7.8748%, -11.5410% and -11.9182%.
2. At least four of six seed-mean fold wins at every horizon: **FAIL**, 0/6 at
   every horizon.
3. At least two of three positive-gain seeds at every horizon: **FAIL**, 0/3 at
   every horizon.
4. No disallowed regional degradation and no horizon RMSE degradation greater
   than 1%: **FAIL**. All five regions trigger the regional condition and RMSE
   degradation is 8.5221%, 11.4922% and 11.8384%.
5. Complete paired rows, leakage/provenance, finite outputs and same-host
   reproducibility: **PASS**.

Integrity cannot compensate for failure of the predictive conditions. GRU does
not meet the replacement threshold.

## Frozen interpretation

GRU development evaluation is complete. It improves over persistence but is
worse than `FG0_PM25` at every horizon and does not replace it. No further GRU
or TCN tuning, epochs, configurations, seeds or neural families are authorised.
Together with the completed negative TCN comparison, this closes Phase 5B.
`FG0_PM25` is the selected Phase 5B PM2.5-only development candidate/default
for Strategy Freeze.

This is development-fold evidence only. It is not final-holdout evidence,
deployment approval or a claim that GRUs generally underperform XGBoost. If
weather provenance remains unresolved, the PM2.5-only route remains the
available fallback for the frozen complete strategy.

## Holdout status and primary evidence

The final holdout remains **sealed for scientific evaluation with a recorded
byte-level access incident**. This closure task did not read, hash, score or
otherwise access it.

Primary evidence:

- `reports/tables/phase5b_gru_development_milestone_manifest.json`
- `reports/tables/phase5b_gru_vs_fg0_tcn_persistence.csv`
- `reports/phase5b_learned_temporal_comparison_closure.md`
- `experiments/deep/phase5b_gru/phase5b_deep_temporal_v1_1_compute_amendment/run_06f0a0b2aa6619352b63/locks/gru_family.lock.json`
- `experiments/deep/phase5b_gru/phase5b_deep_temporal_v1_1_compute_amendment/run_06f0a0b2aa6619352b63/locks/gru_outer_score_release.json`
- `experiments/deep/phase5b_gru/phase5b_deep_temporal_v1_1_compute_amendment/run_06f0a0b2aa6619352b63/metrics/outer_metric_summary.csv`
