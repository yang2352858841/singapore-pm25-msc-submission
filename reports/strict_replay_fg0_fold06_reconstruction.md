# Strict Replay FG0 Fold-06 Model Pack Reconstruction

Project: **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**  
Subtitle: **Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**  
Purpose: **STRICT DEVELOPMENT-FOLD REPLAY**  
Date: 2026-09-05 (SGT)

## Outcome

The three frozen `validation_fold_06` `FG0_PM25` models for the 1-, 3-, and
6-hour horizons were deterministically reconstructed and passed the predeclared
strict equivalence gate. The new UBJ files reproduce every retained historical
validation prediction within absolute tolerance `1e-12`, reproduce all frozen
MAE/RMSE values exactly, and each has the same SHA-256 as the corresponding
historical booster hash recorded before the original bytes were lost.

This is artefact reconstruction only. It performed no tuning, model selection,
weather acquisition, or final-holdout evaluation and did not overwrite a frozen
scientific artefact. Strict FG0 model-loaded replay is now technically
unblocked; the Runnable Vertical Slice and its user-facing CLI remain separate
implementation work.

## Why reconstruction was required

The immutable Phase 3.3B-2 checkpoint database retains the original fold-06
FG0 prediction payloads, metrics, input identities, model metadata, and recorded
booster SHA-256 values, but it does not retain loadable booster bytes. The model
pack was therefore recreated from the frozen training population and training
contract, then tested against the retained predictions as the primary evidence.

The Phase 4 SHAP archives were rejected as substitutes. All 54 serialized SHAP
boosters are 114-feature `FG_WIND` models; the strict replay requirement is the
96-feature `FG0_PM25` contract. The fold-06 SHAP boosters match the frozen
FG_WIND hashes, not the required FG0 hashes. Loading them would change the
information set and would not be strict replay.

## Pre-fit provenance gate

All checks below passed for each horizon before any fit was started.

| Control | Frozen value |
|---|---|
| Fold | `validation_fold_06` |
| Information scenario | Scenario B |
| Model design | pooled regional direct model, one model per horizon |
| Training issue interval | `2017-01-01T00:00:00+08:00` through `2024-09-03T06:00:00+08:00` |
| Outer-validation issue interval | `2024-09-03T13:00:00+08:00` through `2024-12-02T12:00:00+08:00` |
| Shared embargo | 6 hours |
| Training rows | 336,255 per horizon |
| Validation rows | 10,800 per horizon: 2,160 per region |
| Feature group | `FG0_PM25` |
| Ordered feature count | 96 |
| Ordered feature-list SHA-256 | `9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4` |
| Split version | `phase2_chronological_v2_horizon_purged` |
| Parameter-set identifier | `xgb_p03_deeper_regularized` |
| Objective / tree method | `reg:squarederror` / `hist` |
| Missing values | XGBoost native NaN handling |
| Random seed / jobs | `20260713` / `1` |
| Frozen Python / XGBoost | CPython `3.12.13` / XGBoost `3.1.2` |
| Reconstruction Python / XGBoost | CPython `3.12.10` / XGBoost `3.1.2` |
| Base revision | `57f3c796c05b596646956c96de0ed2cf64adbc73` |
| Historical checkpoint database SHA-256 | `3c163ee94587a869b115ad0622fa35988e0cd663c3396b32f87ba12e49b97198` |

Frozen hyperparameters, unchanged for all three horizons:

```text
n_estimators=150
learning_rate=0.08
max_depth=5
min_child_weight=5
subsample=0.85
colsample_bytree=0.8
reg_alpha=0.1
reg_lambda=2.0
```

Horizon-specific population identities were independently recomputed from the
frozen input tables and matched to the input manifest and checkpoint ledger:

| Horizon | Maximum training target time | Matrix checksum | Row checksum | Target checksum | Checkpoint input hash |
|---:|---|---|---|---|---|
| 1h | `2024-09-03T07:00:00+08:00` | `cc00ea1b538fca6365fcc376e48e106836962efb333f60315ad15ef6eb034dc7` | `b7261c1612eaebc9cb860b4c020bdd01fb145527642a310d038145348e2c6348` | `9795bc300d5ad8be24f135c96820d7f47c989510ada3cb69f020231cd6249704` | `a0da9600ef3c6abfc06dd13f0782250ecdafb5dc5eb20356536ec4481fd2eb7a` |
| 3h | `2024-09-03T09:00:00+08:00` | `4994ab5ce18f421ddbb9c7a60075bbc47da8055f836ff883c23badfb3e821075` | `45df260c72a6965ec5b244c4e8f9eb74af81c98047544681b0e8db9b0a1b3202` | `4ad088231c831314298443bf0792bd6ed4d483c7889497d8c5a7228c365378bb` | `d1ce820b6cdf9524ef5bf94b0d46d22ce0e1616085f64d258dd06690a0e029d4` |
| 6h | `2024-09-03T12:00:00+08:00` | `7b02debfc62a25b86f7602441cb936cac2d6f33902e7cba546a4a5b932812410` | `5a35fd6bf236f4af75d2695bb6c0603a2cf49d4860375163e0020bcc63e79bb8` | `a3913b6af384a32341a5b5fc3376334c9288f75013aa31389732739d5307ff30` | `4f2d7bda08cb32e5983b94ce9c8f68aefb4316e09ce3e9ad527e4d98541dd4ee` |

For all horizons, the retained checkpoint validation keys, targets, and row
order exactly matched the reconstructed validation population.

## Prediction equivalence

The tolerance `abs(recreated - historical) <= 1e-12` was declared before
fitting. Retained historical predictions are decimal CSV values, so exact
binary equality was not required. All 32,400 validation rows passed.

| Horizon | Rows | Exactly unequal rows | Rows above tolerance | Maximum absolute difference | Mean absolute difference | Result |
|---:|---:|---:|---:|---:|---:|---|
| 1h | 10,800 | 2,119 | 0 | `7.105427357601002e-15` | `4.343027994848483e-16` | PASS |
| 3h | 10,800 | 2,195 | 0 | `7.105427357601002e-15` | `4.343027994848483e-16` | PASS |
| 6h | 10,800 | 2,341 | 0 | `3.552713678800501e-15` | `4.505038317701191e-16` | PASS |

After persistence, each booster was loaded independently and reproduced its
in-memory reconstruction predictions exactly: zero differing rows and maximum
absolute difference `0.0` for every horizon.

## Metric equivalence

Metrics use the frozen definitions and supports. Every recreated MAE and RMSE
below equals its retained checkpoint value; the maximum absolute metric
difference is `0.0` for every horizon and all 18 metric rows pass tolerance
`1e-12`.

| Horizon | Region | n | MAE | RMSE |
|---:|---|---:|---:|---:|
| 1h | North | 2,160 | 4.416649898334786 | 5.869371660078745 |
| 1h | South | 2,160 | 3.480694786707560 | 4.608016733899611 |
| 1h | East | 2,160 | 3.121613505151537 | 4.188056619648373 |
| 1h | West | 2,160 | 4.073538428765756 | 5.517163321456162 |
| 1h | Central | 2,160 | 3.965794828423747 | 5.324334041332722 |
| 1h | Macro | 10,800 | 3.811658289476677 | 5.101388475283122 |
| 3h | North | 2,160 | 4.934462987272828 | 6.449025302727561 |
| 3h | South | 2,160 | 3.988596913549635 | 5.201243856948403 |
| 3h | East | 2,160 | 3.686235872904460 | 4.918176035916154 |
| 3h | West | 2,160 | 4.868267809903180 | 6.613009066217906 |
| 3h | Central | 2,160 | 5.001752531969989 | 6.542700228596102 |
| 3h | Macro | 10,800 | 4.495863223120018 | 5.944830898081226 |
| 6h | North | 2,160 | 5.191929009225634 | 6.735062159638530 |
| 6h | South | 2,160 | 4.323331551640122 | 5.602115309468089 |
| 6h | East | 2,160 | 3.985896960894267 | 5.254318333623095 |
| 6h | West | 2,160 | 5.455820181634691 | 7.385939187049920 |
| 6h | Central | 2,160 | 5.636145510055401 | 7.357522858755014 |
| 6h | Macro | 10,800 | 4.918624642690022 | 6.466991569706930 |

## Persisted replay model pack

The pack was created only after every provenance, prediction, and metric gate
passed.

| Horizon | Model path | New SHA-256 | Historical recorded booster SHA-256 | Byte-hash match |
|---:|---|---|---|---|
| 1h | `models/strict_replay/fg0_validation_fold_06/fg0_validation_fold_06_h1.ubj` | `38fc044c01346cfaa0bdf29eba89d36ec0b370124e770ba056b28fce74e614f0` | `38fc044c01346cfaa0bdf29eba89d36ec0b370124e770ba056b28fce74e614f0` | yes |
| 3h | `models/strict_replay/fg0_validation_fold_06/fg0_validation_fold_06_h3.ubj` | `e5a489a7c6db337558349c99bac5d58a9521adfdd612a3ceab5fefe5f1534609` | `e5a489a7c6db337558349c99bac5d58a9521adfdd612a3ceab5fefe5f1534609` | yes |
| 6h | `models/strict_replay/fg0_validation_fold_06/fg0_validation_fold_06_h6.ubj` | `9311aae6b138039f96e7828d13847e0f5271c931a9538ff88020db4c4bfa72c8` | `9311aae6b138039f96e7828d13847e0f5271c931a9538ff88020db4c4bfa72c8` | yes |

The complete machine-readable provenance record is
`models/strict_replay/fg0_validation_fold_06/manifest.json`.

The original booster files were not recovered. Rather, the recreated UBJ bytes
hash to the same values recorded for the historical boosters, providing stronger
evidence than prediction tolerance alone while preserving the truthful manifest
flag `original_booster_bytes_recovered = false`.

## Boundaries and limitations

- The reconstruction used only `validation_fold_06` development data. The
  Phase 6 final holdout remained sealed and was not loaded or evaluated.
- No 2025-2026 weather was acquired and no weather feature entered FG0.
- No hyperparameter tuning, model selection, alternative-model comparison, or
  scientific-result modification occurred.
- The reconstruction interpreter is Python 3.12.10 rather than the frozen
  run's Python 3.12.13. The key numerical packages match, including XGBoost
  3.1.2, and the resulting booster SHA-256 values exactly match all three
  historical hashes; this patch-version difference therefore did not prevent
  equivalence on this host.
- These are development-fold replay models, not final production models and
  not official NEA forecasts.
- Streamlit, MQTT, ThingsBoard, TCN/GRU, Vision, and weather acquisition were
  outside this task and were not started.

## Verdict

All mandatory reconstruction gates passed. The dedicated FG0 fold-06 replay
model pack is valid for the next strict historical-replay implementation step.

`FG0 STRICT REPLAY MODEL PACK RECONSTRUCTION PASS`
