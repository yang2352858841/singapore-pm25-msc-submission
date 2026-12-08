# Phase 5B-P0 — Deep Temporal Forecasting Experimental Protocol Freeze

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**

**Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**
**新加坡区域 PM2.5 短时浓度预测与趋势解释**

Protocol: `phase5b_deep_temporal_v1`; frozen 2026-09-05, Asia/Singapore. Research design only. The accompanying JSON is a declarative specification, not an executable training configuration. No model has been trained by this task.

## 1. Question, scope and authority

Under the same issue-time information boundary and corrected chronological validation design, do learned temporal representations from TCN or GRU improve direct 1h, 3h and 6h regional PM2.5 concentration forecasts over matched persistence and XGBoost `FG0_PM25`?

TCN is the priority candidate; GRU is the second, compact baseline. The primary task remains continuous regression in µg/m³. Weather, Vision, Transformer, GNN, routing, Raspberry Pi optimisation, conversion, deployment extensions and final evaluation are excluded. `FG_WIND` may appear only as separately labelled, existing supplementary weather evidence; its extra modality cannot establish a fair PM2.5-only architecture advantage. Phase 5A provenance is not a prerequisite for this PM2.5-only development protocol.

Authority was read in the prescribed order: `AGENTS.md`, identity, master state, Architecture v2.1, authority matrix, register, decisions, limitations, progress and deployment scope. Later phase reports refine the older master-state snapshot. D1 is complete after its real-broker closure; strict replay and Streamlit exist. D3A is `EDGE INFERENCE FEASIBILITY CONDITIONAL`, based on a Windows host, not measured SBC deployment. No deployment work is extended here.

Final holdout: **sealed for scientific evaluation with a recorded byte-level access incident**. The latest adjudication records `SCIENTIFIC FINAL-HOLDOUT BLINDNESS PRESERVED`; Phase 6 is `NOT STARTED / NOT AUTHORISED`. This task made no new holdout access. Do not hash, copy, fully load or scan any holdout-bearing container. Earlier absolute zero-access wording is not repeated as current fact.

## 2. Verified project evidence and comparison population

The corrected `phase2_chronological_v2_horizon_purged` certification establishes strict target-time separation and a shared six-hour embargo. The original Phase 3 persistence comparison used `y(t)` asymmetrically; Phase 3.1 Scenario B corrects persistence to `y(t-1)`. Its eight-fold values are historical context, not this protocol's denominators.

Primary population: the six existing `validation_fold_01`–`validation_fold_06` folds in `experiments/manifests/phase3b1_nested_split_manifest.json`, with the 2017–2024 common-period training restriction. This reuses the already nested Phase 3.3B-2 FG0 reference without another XGBoost search or refit. Folds 07–08 and the 2014–2016 training-target population are outside this freeze. Six-fold evidence cannot answer an eight-fold or final-period claim.

All times below are SGT and inclusive. Every outer training start is `2017-01-01 00:00`; all five regions and every horizon use the listed counts after the frozen missing-target exclusions.

| Fold | Outer training end | Outer validation start | Outer validation end | Training rows per horizon | Validation rows per horizon |
|---|---|---|---|---:|---:|
| 01 | 2023-06-11 06:00 | 2023-06-11 13:00 | 2023-09-09 12:00 | 282255 | 10800 |
| 02 | 2023-09-09 06:00 | 2023-09-09 13:00 | 2023-12-08 12:00 | 293055 | 10800 |
| 03 | 2023-12-08 06:00 | 2023-12-08 13:00 | 2024-03-07 12:00 | 303855 | 10800 |
| 04 | 2024-03-07 06:00 | 2024-03-07 13:00 | 2024-06-05 12:00 | 314655 | 10800 |
| 05 | 2024-06-05 06:00 | 2024-06-05 13:00 | 2024-09-03 12:00 | 325455 | 10800 |
| 06 | 2024-09-03 06:00 | 2024-09-03 13:00 | 2024-12-02 12:00 | 336255 | 10800 |

Thus outer evaluation requires 64,800 rows per horizon and 194,400 fold/horizon/region rows per model and seed. Seeds are repeated fits on the same observations, not additional independent evidence.

Machine-readable evidence checked: `phase3b2_model_lineage.csv` (primary/outer/FG0), `phase3b2_baseline_metrics.csv` (summary/persistence/macro), and `phase3b2_summary_metrics.csv` (FG0/macro):

| Horizon | Matched persistence MAE | Frozen FG0 MAE | Frozen FG0 RMSE | Mean fold-level FG0 persistence skill |
|---|---:|---:|---:|---:|
| 1h | 3.972639 | 3.502104 | 4.659915 | 0.119674 |
| 3h | 4.793364 | 3.993549 | 5.269040 | 0.168416 |
| 6h | 5.399151 | 4.317478 | 5.672794 | 0.201785 |

These are frozen development results, not new training results. Mean fold skill is not generally the ratio of summary MAEs.

Code inspected: `features/pm25_features.py` (shifted lags/rolls, calendar, one-hot regions, direct targets), `evaluation/splits.py` (six-hour purge), `evaluation/information_set.py` (Scenario B), and `evaluation/phase3b2_weather_comparison.py` (row joins, inner/outer slicing, deterministic selection, fit lineage and metrics), all under `src/pm25_forecasting/`.

## 3. Frozen input representation and information fairness

For pooled example `(t,r,h)`, supply `X_t` of shape `[168,10]`, ordered oldest to newest, plus 12 static values. The first five channels are hourly PM2.5 in fixed order `[north,south,east,west,central]`; the next five are observed-value masks (1 observed, 0 missing). Every observed input timestamp is in `[t-168h,t-1h]`. `y(t)`, `y(t+1)`, `y(t+3)` and `y(t+6)` are never predictors for that issued forecast. Targets are attached separately by exact timestamp join: `target_time=t+h`, `target=y_r(t+h)`.

Joint cross-region history is shared across target regions. Static values are five fixed one-hot target-region indicators and the exact seven FG0 issue-time calendar fields: hour sine/cosine (period 24), weekday sine/cosine (Monday=0, period 7), weekend indicator, and month sine/cosine (`month-1`, period 12). No fitted embeddings, future weather, holiday additions, target-time calendar additions, station data or quality flags carrying later target information enter the network. Calendar and region features require no fitted scaling.

The 96 FG0 columns comprise five region indicators, nine own lags, thirty shifted own rolling summaries, seven calendar fields and forty-five named cross lags; nine cross columns are deliberately masked for the row's own region. Lags are `[1,2,3,6,12,24,48,72,168]`, with maximum history 168 hours and newest observation `t-1`.

**Fairness means identical source modality, permitted history envelope, cutoff, target keys and fitting/evaluation populations; it does not mean identical numeric representations.** Dense sequences retain intermediate hourly cross-region observations that FG0 compresses or omits. This intentional representation difference is the research intervention. A positive result supports the sequence-model pipeline versus engineered FG0; it cannot establish that the neural architecture alone caused the gain. An equal-numeric-input tree/sequence ablation would require a separate protocol, not relabelling frozen FG0 or rebuilding all 96 features into the neural input.

## 4. Lookback decision and autocorrelation evidence

Freeze **168 hours only**, for both families and all horizons. There is no lookback search. Daily context (24h), multi-day context (48/72h) and weekly context (168h) are represented within that single sequence. A shorter fixed window would remove history already available to FG0; a longer window would enlarge the permitted envelope. This is a project-specific comparability and computational choice, not a literature claim that one week is optimal. Causal dilation can cover a long history with a compact stack [1].

A read-only design diagnostic used only the first fold's inner-training prefix of the existing development-only `data/processed/weather/phase3b1_pm25_reference_features.csv`: columns `issue_time_sgt`, `region`, `own_pm25_lag_1h`; exactly 271,445 rows; issue range `2017-01-01 00:00`–`2023-03-13 00:00`. The represented observation range is `2016-12-31 23:00`–`2023-03-12 23:00`. Each regional hourly series contains 54,289 positions and four missing values. No outer-validation or final-holdout observations entered this calculation.

The diagnostic is Pearson correlation of `series` with `series.shift(k)` on finite pairs, retaining the complete hourly index and applying no interpolation/detrending. It is a descriptive lag correlation, not a significance test or a forecast score.

| Region | 1h | 6h | 24h | 48h | 72h | 168h |
|---|---:|---:|---:|---:|---:|---:|
| North | 0.836951 | 0.535929 | 0.453698 | 0.388216 | 0.347616 | 0.290061 |
| South | 0.757466 | 0.528806 | 0.452781 | 0.389913 | 0.356038 | 0.296815 |
| East | 0.809373 | 0.524266 | 0.418991 | 0.340165 | 0.300536 | 0.244436 |
| West | 0.776523 | 0.517800 | 0.431336 | 0.359693 | 0.325944 | 0.273154 |
| Central | 0.827411 | 0.518753 | 0.412422 | 0.348754 | 0.300634 | 0.247240 |

The decaying but nonzero 168h association supports retaining the existing history envelope; it does not prove weekly seasonality, incremental lag value, stationarity or superiority of 168h over shorter inputs. Existing Phase 4B residual ACF is a different quantity and was not substituted for input ACF. Literature on forecast evaluation warns that serial dependence and nonstationarity complicate evaluation [3]. No holdout-based lookback choice is permitted.

Reproduction of this design diagnostic: derive `nrows=5*((inner_training_end-inner_training_start)/1h+1)` from split 01; read only those three columns and that many rows from the development-only reference; assert both endpoints, five regions and hourly spacing; for each region compute `v.corr(v.shift(k))` at the six lags above. The source checksum is the already frozen manifest value `f5d2c79753d94b3e324040b5ea90cff327d9c50fde94cbbf93892233d8a33381`; it was not recomputed here.

## 5. Missingness, scaling and sequence boundaries

Use the frozen missing-target exclusions and **retain feature-missing rows**, including gaps anywhere in a sequence. Reindex hourly; a missing timestamp produces a missing cell, not a compressed sequence. No interpolation, backfill, forward-fill, clipping or imputed target is permitted. Retain the unmodified observation/missingness record separately.

For each fitting stage and source region, fit mean and population standard deviation (`ddof=0`) using finite, unique source timestamp/region pairs from that stage's training-input union, restricted to the stage's training issue interval and ending no later than its last issue minus 1h. Deduplicate overlapping windows and repeated target-region examples. Do not use training targets, validation-only observations, or pre-training-start context to fit these statistics. Require at least two finite observations per region; otherwise fail. If standard deviation is below `1e-8`, use scale 1 and record the constant-channel flag.

Observed input becomes `(value-mean)/scale`. Missing input is filled with the fitted regional mean and therefore becomes zero **in standardized coordinates**, paired with mask 0. This is not an observation of zero PM2.5. Save the missingness rates and counts by stage/region. Targets and output remain in original µg/m³; no target scaler or per-region loss reweighting is used. Input statistics are fit once per stage, then frozen for all of that stage's validation transformations [4]. No BatchNorm, RevIN, global-data normalizer or validation-time statistic update is permitted.

Each scaler artefact records protocol/config/code hashes, fold, horizon, stage, source region/order, eligible observation count, mean, standard deviation, effective scale, minimum/maximum source time, sorted fit-observation-key checksum, source lineage and missingness policy. Stage-specific scalers must not be silently reused across different training boundaries. Refit them when refitting on complete inner or outer training.

Context may precede a training or validation issue boundary, as in FG0: the first 2017 training example needs context back to `2016-12-25 00:00`. That is context only, not added 2016 training targets. A validation sequence may contain earlier validation-period observations once they reach that example's `t-1` cutoff; this is rolling issuance, not a fixed-origin 90-day forecast. Parameters, scaler and GRU hidden state never update from validation. Do not purge a whole 168-hour context merely because train and validation inputs overlap; enforce target chronology instead.

## 6. Forecast heads and regional structure

Freeze **one pooled scalar-output model per horizon per family**: three direct TCN models and three direct GRU models for each fold/seed. All five target regions contribute training examples to each horizon model. Shared joint histories and one-hot region identity allow five regional forecasts without fifteen separate networks.

The encoder's last-time representation is concatenated with the 12 static fields, followed by `Linear(width+12,32) -> ReLU -> Dropout(p) -> Linear(32,1)`. Scientific outputs are unconstrained real concentration predictions: do not hide negative predictions by clipping; report their support. Any later display clipping is separate. No persistence residual skip, attention, teacher forcing or recursive forecast feedback is included.

A three-horizon vector output with properly separated labels would not inherently leak future targets, but it couples objectives, missing-label masks and training gradients. Three direct models preserve the existing experimental unit with fewer comparison ambiguities. Multi-horizon and per-region model selection are excluded.

## 7. TCN specification

Six residual blocks with dilation `[1,2,4,8,16,32]`. Each block contains two stride-1, kernel-size-3 causal convolutions of the same width, each followed by ReLU and channel-wise dropout. Add the residual and apply ReLU. Use a learned 1x1 projection only when input/output channel dimensions differ. Convolution biases are enabled. Apply weight normalization to the two dilated convolution weights, not to the residual projection or dense head. These mechanisms follow the generic TCN construction [1]; this project's dimensions and head are engineering choices.

For each convolution, explicitly left-pad by `(kernel_size-1)*dilation`, then use convolution padding 0; no right padding, symmetric `same` padding or future positions. Structural left zeros are boundary padding, not fabricated observations. Final output reads only the last valid sequence position. With two convolutions per block, receptive field is `1 + 2*(3-1)*(1+2+4+8+16+32) = 253` hourly positions, covering the entire 168h supplied sequence; positions before it are structural padding. This is receptive-field capacity, not proven learned memory. A future causality test must perturb a later position and show all earlier encoder outputs unchanged.

Widths are 32 or 64 according to the three explicit configurations in the budget. Initialise convolution/projection/first-head weights with Kaiming-uniform (`a=0`, `mode=fan_in`, `nonlinearity=relu`), final scalar layer with Xavier-uniform (gain 1), and biases zero. Initialise convolution weights before applying weight normalization so the effective initial weights are preserved. Register and initialise blocks in dilation order, then the head; record the implementation hash before training.

## 8. GRU specification

Use a unidirectional, batch-first GRU with ten input channels, bias enabled, zero initial hidden state for **every example**, and the final hidden state of the last recurrent layer as encoder output. Never carry hidden state between examples, batches, folds or inference requests. One or two recurrent layers and hidden size 64 or 128 are the only candidates. No bidirectionality or attention.

The GRU's gated state update is supported by the original peer-reviewed encoder-decoder work [2]. Freeze the PyTorch GRU cell convention, which differs slightly from the original candidate-state equation; the reviewed versioned API documents that difference [7]. Inter-layer dropout is zero for one-layer GRUs, and 0.2 for the two-layer candidate. Head dropout is separately active for every candidate, avoiding the mistaken claim that one-layer GRU's built-in dropout regularises its recurrent layer. Use documented GRU initialization; the shared dense head uses the initialization in Section 7. No recurrent-dropout sweep.

## 9. Nested selection, early stopping and chronology

Reuse all 18 fold/horizon entries in the frozen nested manifest. The existing inner validation tail is 90 days, minimum inner training span 730 days, and outer validation is never passed to a fit, callback, scheduler or selection function [5], [6]. Epoch selection adds a smaller chronological tail **inside inner training**, keeping the full existing 90-day inner validation available for configuration comparison:

1. Let `A=inner_training_start`, `B=inner_training_end`. Epoch-selection tail is `[B-30 days+1h, B]`. Let its first issue be `E`. Epoch-fit prefix is `[A,E-7h]`, leaving six excluded issue hours. Require at least 730 days in that prefix and `max(prefix target_time)<E` for each horizon. Do not fit input scalers on the epoch-selection tail.
2. For each of three family configurations, seed `20260713`, fit only that prefix. Monitor mean regional MAE on the 30-day tail, maximum 60 epochs, patience 8 completed epochs, improvement threshold `0.001 µg/m³`. Save the earliest checkpoint establishing each improvement. Stop after eight consecutive non-improvements; choose its recorded best epoch count `e*` (minimum 1). Never inspect outer validation.
3. Reinitialise the configuration and optimizer with the same seed; refit its scaler and network on the **complete frozen inner-training rows** for exactly `e*` epochs. Score the untouched 90-day inner validation once. Select lowest inner macro MAE, then macro RMSE, then declared configuration order. This additional refit aligns architecture selection's fitting population with the classical inner fit.
4. For the selected configuration, reinitialise and refit scaler/network on complete outer training for exactly its `e*` epochs. Run separately with seeds `20260713`, `20260714`, `20260715`; the two additional seeds do not select a different architecture or epoch count. Persist all three checkpoints and configuration provenance before releasing outer scores. Score the complete outer population once per seed. Do not choose the luckiest seed or average predictions into an undeclared ensemble.

For every prefix, inner and outer transition, let next validation start be `V`: the last permitted training issue is `V-7h`, so the h=6 training target is at most `V-1h`; h=1/3 have extra conservatism. Assert all individual target timestamps, not only sorted endpoints. Also require all evaluation targets before the final-holdout start. Never regenerate or modify frozen split dates. All five regional examples of an issue remain in the same partition.

Expanding folds may reuse an earlier fold's validation observations as later-fold training data under the frozen chronology. No neural checkpoints, selected settings or optimizer/scaler state carry across folds; each choice comes from that fold's inner procedure. No outer result may change a later fold's search budget or input design. Existing development data have already informed project-level choices, so outer results remain development evidence with possible selection optimism, not a new untouched test.

## 10. Finite training budget and computation

The following rows are a **list of three paired configurations per family, not a Cartesian product**. All use 168h lookback, effective batch 256 regional examples, MSE training loss in original units, Adam (betas 0.9/0.999, epsilon `1e-8`, weight decay 0), gradient norm clipping at 1.0, constant learning rate, float32 and no mixed precision. Matching squared-error training to XGBoost avoids adding a loss-function experiment; MAE controls selection. Iterate training examples in fixed chronological issue-time then frozen region order; `shuffle=false`, `drop_last=false`, no sample weighting. A short final batch uses its actual size.

| ID | Family | Width/hidden | Blocks/layers | Encoder dropout | Head dropout | Learning rate |
|---|---|---:|---:|---:|---:|---:|
| tcn_01 | TCN | 32 | 6 blocks | 0.1 | 0.1 | 0.001 |
| tcn_02 | TCN | 64 | 6 blocks | 0.1 | 0.1 | 0.001 |
| tcn_03 | TCN | 64 | 6 blocks | 0.2 | 0.2 | 0.0003 |
| gru_01 | GRU | 64 | 1 layer | 0 | 0.1 | 0.001 |
| gru_02 | GRU | 128 | 1 layer | 0 | 0.1 | 0.001 |
| gru_03 | GRU | 128 | 2 layers | 0.2 | 0.2 | 0.0003 |

Per family: `3 candidates * 18 fold/horizon cells * 2 inner fits = 108` fits, plus `18 * 3 outer seeds = 54`, total 162. Both families total **324 fits**. Add one repeat of the already specified fold-01/h1 primary-seed outer fit per family for reproducibility: **326 maximum fits**, at most **19,560 fit-epochs**. Resuming an identical interrupted checkpoint is not a new candidate; record all elapsed and failed work. No extra lookback, seed, architecture or learning-rate sweep. Persistence has zero fits; frozen FG0 predictions are reused with zero refits. No final full-development or holdout model fit belongs to this task sequence.

Process TCN before GRU, one fit at a time. Set a 48-hour total training wall-clock ceiling, a 2-hour ceiling per fit, 12 GiB process-RSS ceiling and a 5 GiB new-run artefact allowance. These are project stop budgets, not measured runtime forecasts. A timeout/OOM/nonfinite loss is a feasibility failure to record, not a reason to silently remove rows, shorten sequences, change batch size or enlarge the search. If any required configuration/cell cannot complete, do not declare a complete family comparison or select among only its successful trials; issue a separate feasibility report and stop dependent scoring. Any resource-driven amendment must be versioned before new outer results and explicitly authorised.

Use lazy sliding windows over one hourly matrix; do not materialise overlapping sequences once per target region/horizon/fold. A 256x168x10 float32 input batch alone is 1,720,320 bytes (~1.64 MiB), excluding activations, gradients, optimizer and framework. The largest network is expected below 200,000 trainable parameters; implementation must calculate exact counts before fit and reject an unexpected increase. Parameter count is not a RAM estimate.

D3A's recorded host is Ryzen 7 7745HX, Windows AMD64, 31.18 GiB physical RAM, Python 3.12.10. A read-only import-discovery check in P0 found **PyTorch absent**. No packages were installed; GPU/CUDA availability and training throughput have not been measured. The next implementation task must build an isolated pinned environment without changing the frozen classical environment; record Python/framework/NumPy/CUDA/cuDNN/driver versions, CPU/GPU model, RAM/VRAM, threads, precision and full dependency lock. Use one CPU thread and zero loader workers for the reproducibility baseline; a single GPU is optional only with the same frozen numerical and batching policy. Determine backend from preflight capability, not outer accuracy.

Seed Python, NumPy, framework CPU/GPU and loader RNGs; request deterministic algorithms, disable cuDNN benchmarking, TF32 and mixed precision, and record backend flags. Unsupported deterministic kernels fail preflight instead of silently relaxing determinism. Same-host repeat prediction tolerance is `1e-6 µg/m³`, recording maximum differences and all seeds; this is a new neural reproducibility tolerance, **not a replacement for the D3A classical cross-device `1e-12` gate**. Framework reproducibility is not guaranteed across releases/platforms [8]. No deep edge-fidelity claim is made.

## 11. Explicit comparison contract and fail-closed reuse

`reports/tables/phase5b_model_comparison_contract.csv` supplies 72 rows: four models x six folds x three horizons. Each row contains cutoff, history, representation, exact training/validation timestamps and counts, target/split/embargo, tuning population, missingness and source-lineage references.

| Model | Observation cutoff | History used | Representation / fitting | Selection / evaluation |
|---|---|---|---|---|
| Persistence | t-1 | own-region t-1 only, inside same permitted 168h envelope | `y_r(t-1)`; no training or imputer | no tuning; exact paired outer keys |
| XGBoost FG0 | t-1 | own lags/rolls and cross lags through 168h | unchanged 96 columns; pooled direct; native NaN | existing 3-config inner selection and complete outer refit |
| TCN | t-1 | all five hourly series t-168 through t-1 | 10 sequence channels + 12 static fields; pooled direct | three configs, internal epoch selection, same full inner/outer fitting rows |
| GRU | t-1 | identical TCN sequence | stateless sequence-to-scalar GRU + identical static head | identical TCN selection population and budget |

Persistence's training-row columns describe the matched cohort, not fitted parameters. For each horizon, use exact ordered keys `(issue_time_sgt,target_time_sgt,region,horizon_hours)` and exact target values from the frozen development modelling table, then the manifest's interval selection. Cross-check all 18 train and validation counts against FG0 lineage; emit stage-specific ordered row and target hashes for every model. No model-specific complete-case deletion, oversampling, or horizon intersection is allowed. Sequence missingness must not change target membership.

Copy the whole common-period row and target hashes from `phase3b2_model_input_manifest.json` as lineage anchors; do not confuse these with newly computed fold-specific hashes. Verify only confirmed development-only inputs. Reuse FG0's frozen primary outer prediction records from the read-only checkpoint database, checking config, split, features, seed, selected parameter ID, input hash, target/key identity and prediction payload hash. A summary table alone is insufficient for paired metrics, failure strata or bootstrap. The reconstructed fold-06 model pack cannot supply other folds' predictions by being applied backwards in time.

If retained predictions cannot be retrieved and verified, or counts/keys/targets differ, **block the affected comparison**. Never splice unmatched metrics or automatically refit XGBoost. Recovery/reconstruction would be a separately authorised task preserving frozen results. Invalid/missing persistence inputs likewise block the primary paired population instead of silently dropping difficult rows. No comparison should be reported when information timing is unmatched.

## 12. Metrics and reporting plan

Primary MAE; secondary RMSE, both in µg/m³. For each seed/fold/horizon compute all five regional metrics, then an equal-weight regional macro. Average equally across six folds for each horizon. Overall development summary averages the three horizon macros, but never replaces the horizon or regional tables. Compute persistence skill inside each fold as `1 - MAE_model/MAE_persistence`, then average; zero denominator means undefined. Retain paired absolute and percentage MAE deltas versus FG0, fold win/loss/tie counts, bias, negative-output support, and seed mean/std/range. Seeds are averaged **as metrics**, not as predictions.

Secondary failure evaluation uses identical keys and common, model-independent strata. Reuse the Phase 4B training-only ramp definition: `delta=y_r(t+h)-y_r(t-1)`, with the outer-training pooled 90th percentile of `abs(delta)` (finite pairs, linear quantile). Rapid rise is positive delta with absolute delta at least that threshold; rapid fall is negative with the same condition. Also report ordinary rows, outer-training P90/P95 concentration strata, month, region and sequence-missingness strata. Reuse frozen threshold tables only after provenance verification; otherwise derive them only from the exact outer training cohort. Targets used to label an evaluation stratum never enter predictors or tuning.

Report support, MAE, RMSE and bias for every stratum; fewer than 30 rows means sparse descriptive evidence, not a robust subgroup claim. Fixed `>55 µg/m³` event precision/recall/F1 and average precision from continuous predictions may be retained only as the existing Phase 4B-C secondary definition. It is not a new official-band verification or a classifier; any new public official-band claim needs a fresh official source check. No event threshold tuning, class weighting or error-conditioned model comparison. Existing FG_WIND uncertainty bands must not be attached to neural outputs; uncertainty coverage is not claimed without separate training-only calibration.

For paired development MAE uncertainty, predeclare 1,000 fold-preserving moving-block draws at both 24h and 168h, seed `20260729`, following the Phase 4B-C correction: independently resample within each fold and contiguous run, draw the same issue blocks jointly for all five regions and all models, preserve target pairing and each fold's issue count, truncate only the last block. Use mean seed-level absolute errors per observation (not ensemble errors), report 95% percentile intervals by horizon, and do not treat folds or seeds as independent hourly samples. These intervals describe development dependence; they neither remove model-selection optimism nor create formal significance guarantees.

## 13. Frozen stop rule and practical benefit

Define `gain_h=1-mean_seed_fold_region_MAE_deep_h/mean_fold_region_MAE_FG0_h`. A family demonstrates stable development improvement only if **all** conditions hold:

1. `gain_h >= 0.01` at **each** horizon (1% is the predeclared minimum worthwhile deep-model gain; smaller gains are negligible for promotion here).
2. Seed-mean macro MAE wins at least four of six folds at each horizon; ties are not wins.
3. At least two of three seeds have positive six-fold mean gain at each horizon; no seed is chosen or discarded by outer results.
4. No region has both positive mean MAE delta and more fold/horizon losses than wins (use seed-mean regional errors across the 18 cells). No horizon's seed-mean macro RMSE degrades by more than 1% versus FG0.
5. Complete paired rows, leakage/provenance checks, finite outputs and same-host reproducibility pass for both the candidate and references.

These thresholds are project engineering/selection rules, not literature-derived significance levels. Report bootstrap intervals and rapid-rise failures alongside the rule; do not silently change the rule if a borderline model looks attractive. Evaluate the two predeclared families only; no architecture redesign follows a disappointing outer score. If neither passes, retain simpler validated XGBoost as the final-candidate default and document the negative result. An incomplete computational run is **inconclusive**, not evidence that deep learning loses.

Passing is eligibility for later Strategy Freeze, not automatic replacement of FG0, deployment approval or final-holdout permission. When both pass, retain both eligible records with TCN as the planned priority; eventual choice must preserve the reported cost/accuracy trade-off and cannot use holdout evidence. Per-region/horizon routing remains separately governed.

## 14. Edge and deployment metrics for later Strategy Freeze

Require parameter count, serialized model bytes (per horizon and three-model pack), scaler/metadata bytes, installed inference-environment bytes, load/startup cost, peak process RSS, steady RSS, peak GPU allocated/reserved memory if used, CPU time and complete inference latency. Report raw bytes and MiB (`2^20` bytes). Do not conflate parameter bytes, RAM and installed dependencies.

On the same documented host, benchmark a full five-region/three-horizon request using an issue-time-valid development fixture such as D3A's `2024-10-15T14:00:00+08:00`: 15 fresh-process requests, three warmups and 50 measured warm requests, batch=5 regional examples per horizon. Separate history I/O, sequence/scaling construction, model verification/load, tensor-to-prediction, complete request and cold process completion. Report mean/median/p95/std, thread count, warm/cache/reload policy, precision, framework and input/checkpoint checksums. Synchronise GPU timings and report a CPU inference baseline for host comparability. Never benchmark training or an arbitrarily large throughput batch as interactive latency.

D3A recorded 1,205,851 booster bytes, 553.15 ms warm complete request, 12.26 ms DMatrix/prediction, 23.39 ms model loading and 339.84 MiB p95 peak RSS. These existing host measurements are context only; future ratios require matching fixture, host, process and timing boundaries. Report deep/FG0 ratios separately for three-model pack bytes, warm complete-request p95, peak RSS and cold-start p95. Ratios greater than 2 identify materially greater cost for discussion, not a hardware feasibility verdict or an accuracy-weighted score. Do not select the neural seed using latency. Benchmark the predeclared primary seed and report per-fold pack sizes.

No Raspberry Pi optimisation, quantisation, conversion, purchase or live/offline routing implementation is authorised. Training-time mean imputation does not relax D3A's current exact-history freshness rule. A neural deployment route would require its own validation and an explicitly frozen fidelity policy while retaining `ONLINE`, `OFFLINE EDGE`, `STALE` distinctions.

## 15. Preconditions, unresolved questions and next task

The scientific design is frozen. Execution readiness is conditional on: an isolated pinned neural environment, capability/throughput evidence within the finite budget, exact sequence/target membership reconciliation, verified retained FG0 predictions, and passing an implemented leakage audit. No claim is made that these future implementation checks already pass. Sparse gaps and dense cross-region representation may affect results; source publication latency remains Scenario B's stated operational assumption.

Required pre-training tests: injected `t` and `t+1/3/6` predictor rejection; exact t-168/t-1 endpoints; direct target joins; six-hour embargo at all three nested levels; same issue partition across regions; future-tail mutation leaves training/scaler artefacts unchanged; scaler fits exclude every validation-only key; missing masks and constant channels; no hidden-state carry; TCN future perturbation causality; row-key/target equality with FG0/persistence; serialization; deterministic repeat; and fail-closed loader rejection of holdout requests **before opening a file**. Use synthetic fixtures for holdout and future injection, not actual holdout values. New leakage reports must be versioned under the Phase 5B run directory, never overwrite frozen generic reports.

Safe input route for implementation: prefer development-only reference/modelling files. Raw sequence context may use a bounded prefix of the hourly wide source ending no later than `2024-12-02 18:00` (last fold-06 target); the sequence adapter itself must expose only `[t-168,t-1]`. Materialise and hash only a development-only artefact in a versioned run directory, with the bounded-read endpoints recorded. No whole-source hash or full read of the raw/processed holdout-bearing containers; do not call legacy convenience validators that hash raw PM2.5. Preserve the original frozen checksum as historical lineage.

**Exact next task proposed for separate authorisation:** `PHASE 5B-P1 — Implement and validate the frozen sequence pipeline, then run the bounded TCN development experiment`. Its initial environment, synthetic-test, row-manifest and resource gates must pass before the first training fit; then run only TCN's three configurations on all six folds/horizons and three outer seeds (163 fits including the fixed repeat), with retained persistence/FG0 references, versioned checkpoints, leakage reports, metrics and host resource measurements. No XGBoost refit, GRU execution, weather acquisition, Vision, routing, deployment extension or holdout access. `PHASE 5B-P2 — Execute the unchanged GRU development baseline` is a separate subsequent authorisation using the remaining 163 fits and the same overall budget. Training is **not authorised by P0 or by the proposed task title**.

## 16. Literature and source register

Access date for every external entry: **2026-09-05**. These are primary papers or official software documentation. Foundational papers are intentionally distinguished from current documentation; no claim is made that a newer architecture is required or that any paper establishes superiority on this project's data.

| Ref. | Source, publication/update date and URL/DOI | Exact support and limit | Primary / access constraint |
|---|---|---|---|
| [1] | S. Bai, J. Z. Kolter and V. Koltun, *An Empirical Evaluation of Generic Convolutional and Recurrent Networks for Sequence Modeling*, arXiv:1803.01271v2, 19 Apr. 2018. [Paper](https://arxiv.org/html/1803.01271v2), [DOI](https://doi.org/10.48550/arXiv.1803.01271). | Causal/dilated convolutions, residual blocks, weight normalization and temporal memory motivate TCN. This is a primary preprint, not asserted peer-reviewed PM2.5 evidence; 168h, widths and budgets are ours. | Primary; openly readable, linked author code; no source code copied or licence inferred. |
| [2] | K. Cho et al., *Learning Phrase Representations using RNN Encoder–Decoder for Statistical Machine Translation*, EMNLP, pp. 1724–1734, Oct. 2014, [doi:10.3115/v1/D14-1179](https://aclanthology.org/D14-1179/). | Foundational gated recurrent representation; justifies a compact GRU comparator, not pollution-forecast accuracy or our hidden size. | Primary, peer-reviewed; ACL open paper; implementation/framework convention must be recorded. |
| [3] | H. Hewamalage, K. Ackermann and C. Bergmeir, *Forecast evaluation for data scientists: common pitfalls and best practices*, Data Mining and Knowledge Discovery, vol. 37, pp. 788–832, 2023; online 2 Dec. 2022. [doi:10.1007/s10618-022-00894-5](https://link.springer.com/article/10.1007/s10618-022-00894-5). | Forecast evaluation under dependence/nonstationarity, leakage and competitive baselines; does not specify our dates, thresholds or lookback. | Primary, peer-reviewed; CC BY 4.0 open access. |
| [4] | scikit-learn developers, *Common pitfalls and recommended practices*, current stable documentation (page displays 1.9.0; update date unspecified). [Documentation](https://scikit-learn.org/stable/common_pitfalls.html). | Learn preprocessing only from training; transform validation using those fixed statistics. Our deduplication/missing-mask policy is project-specific. | Primary official docs, open web; rolling URL, not a dependency-upgrade instruction. |
| [5] | scikit-learn developers, *TimeSeriesSplit*, current stable documentation (page displays 1.9.0; update date unspecified). [Documentation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html). | Chronological accumulating training partitions and gap concept. Existing timestamp manifests, not default row-count splitting across pooled regions, control our execution. | Primary official docs, open web; no new splitter substituted. |
| [6] | scikit-learn developers, *Nested versus non-nested cross-validation*, current stable documentation (1.9.0; update date unspecified). [Documentation](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html). | Separating selection from outer evaluation avoids direct reuse bias. Its classification/K-fold example is not adopted as time-series methodology. | Primary official docs, open web; conceptual support only. |
| [7] | PyTorch contributors, *GRU*, versioned 2.8 documentation (update date unspecified). [Documentation](https://docs.pytorch.org/docs/2.8/generated/torch.nn.GRU.html). | Input/hidden-state shapes, inter-layer-only dropout, cell equation and initialization; prevents a nonfunctional single-layer dropout claim. | Primary official docs; versioned page used because stable URLs returned a redirect-only body; not a claim that 2.8 is latest or an installed package. |
| [8] | PyTorch contributors, *Reproducibility*, versioned 2.8 documentation (update date unspecified). [Documentation](https://docs.pytorch.org/docs/2.8/notes/randomness.html). | RNG and deterministic-kernel controls; reproducibility limits across releases/platforms. | Primary official docs, openly readable; execution version still must be pinned and checked separately. |

## 17. Validation of this design task

P0 performed read-only governance/code/manifest/table inspection, current primary-source research, a bounded inner-training-only input-correlation diagnostic and a PyTorch availability check. It created this report, the declarative JSON, two contract CSVs and narrow additions to the three governance logs. Schema/budget/split/count/source-link checks and `git diff --check` are recorded in `PROGRESS.md`. No training results, model artefacts, package changes, deployed runtime changes or frozen-evidence edits were generated. Full model/pipeline/dashboard tests are execution milestones and were not run for this design-only change.

## 18. Frozen decision table and verdict

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| Joint 168h PM2.5 + masks, five region indicators and seven calendar values | FG0 168h semantics, inner-training input correlations, [1] | Replicate all 96 engineered features or expand lookback | Dense representation differs from FG0 compression | State the pipeline-level estimand and enforce t-1 |
| Compact TCN first, GRU second | [1], [2], [7] and Architecture v2.1 | Transformer/GNN/model zoo | Deep models may lose | Three fixed configurations per family |
| Pooled scalar model per horizon | Existing direct regional reference | Fifteen models or multi-horizon objective | Region-specific errors can remain | Report all 15 regional/horizon cells |
| Fit-only scaling and masked mean imputation | [4], frozen missing-target rule | Full-data scaling or complete-case sequence deletion | Missingness is a learned signal | Save stage-specific statistics and identical target keys |
| Six frozen outer folds, inner 90 days, internal 30-day epoch tail | Corrected Phase 2, Phase 3.3B nested manifest, [3], [5], [6] | Outer early stopping or eight/six-fold mixing | Historical development selection optimism remains | Refit before each comparison and preserve embargo |
| 326-fit ceiling and explicit promotion rule | Project compute parsimony and stop rules | Unlimited sweeps until deep learning wins | Budget can end inconclusively | Record failures; retain XGBoost if benefit is unstable |
| Forecast and host-cost evidence kept separate | D3A and Architecture v2.1 | Infer ARM performance from desktop latency | Real edge feasibility remains unknown | Record size/latency/RAM/startup; no Pi optimisation |
| Conditional readiness; P1 needs separate authorisation | Missing neural environment and unimplemented checks | Treat protocol as training permission | Implementation could violate frozen design | Pass pre-training gates before bounded TCN execution |

PHASE 5B PROTOCOL CONDITIONALLY READY
