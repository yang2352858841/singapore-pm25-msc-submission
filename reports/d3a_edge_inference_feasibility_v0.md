# D3A Edge-Inference Feasibility v0

## Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

**Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**

Date: 2026-09-05

Task type: host measurement and edge-feasibility assessment

Runtime under test: strict `validation_fold_06` `FG0_PM25` historical replay

Issue time: `2024-10-15T14:00:00+08:00`

Scientific boundary: no training, refitting, conversion, final-holdout prediction, or final-holdout scoring

## 1. Outcome

The unchanged native XGBoost strict-replay path is small and fast enough on the
measured host to justify a real 64-bit Linux SBC trial. The three boosters total
only `1.150 MiB`, native DMatrix construction plus prediction takes a warm mean
of `12.26 ms`, and the full existing request completes in a warm mean of
`553.15 ms`. The current bottleneck is bounded CSV history loading and pandas
feature construction, not the boosters or native XGBoost inference.

This does **not** prove performance on ARM hardware. Peak host RSS reached a
warm p95 of `339.84 MiB`, the current environment is much larger on disk than
the model pack, and no ARM64 device has yet reproduced the canonical
`ForecastResult`. Raspberry-Pi-class deployment is therefore plausible but
conditional on a measured native-runtime D3B trial. No hardware purchase or
model conversion is justified by D3A alone.

## 2. Scope and method

The isolated script `scripts/benchmark_d3a_edge_inference.py` calls the existing
`forecast_strict_replay` implementation. It instruments the existing functions
with transparent timing wrappers; it does not implement a second forecast path.
Reproduction command:

```powershell
.\.venv\Scripts\python.exe scripts\benchmark_d3a_edge_inference.py `
  --cold-runs 15 `
  --warm-runs 50 `
  --warmups 3 `
  --output-dir reports\tables
```

The evidence set is:

- `reports/tables/d3a_host_runtime_benchmark.csv`: aggregate timing and RSS;
- `reports/tables/d3a_host_runtime_samples.csv`: all 65 request samples;
- `reports/tables/d3a_model_footprint.csv`: booster and pack metadata;
- `reports/tables/d3a_dependency_audit.csv`: dependency roles and host sizes;
- `reports/tables/d3a_host_environment.json`: host, package and run identity.

Every one of the 15 cold and 50 warm measured requests returned `SUCCESS`, the
same deterministic `result_id`, and prediction hash
`b2d41974194877c5d26b0d8212c62dee0f7190b6261a6c816f43154fa71c2bd2`.
Every result reported `final_holdout_accessed_by_runtime=false`.

The 2 ms RSS polling thread and timing wrappers add small measurement overhead.
Cold process-complete time includes child-process launch, imports, the first
request, JSON transfer, and process exit. A “warm request” means a persistent
Python process with warm OS/package caches; the current runtime still verifies
the manifest and hashes, reloads all three boosters, and rereads bounded history
for every request. It does not silently benchmark a new cache implementation.

## 3. Existing model pack

| Component | Size | Trees / rounds | Runtime metadata |
|---|---:|---:|---|
| 1h UBJ | 400,749 bytes (`0.382 MiB`) | 150 / 150 | 96 features; depth 5; learning rate 0.08 |
| 3h UBJ | 401,701 bytes (`0.383 MiB`) | 150 / 150 | 96 features; depth 5; learning rate 0.08 |
| 6h UBJ | 403,401 bytes (`0.385 MiB`) | 150 / 150 | 96 features; depth 5; learning rate 0.08 |
| Three boosters | 1,205,851 bytes (`1.150 MiB`) | 450 / 450 | direct pooled model per horizon |
| Manifest | 24,763 bytes (`0.024 MiB`) | — | hashes, lineage, ordered feature contract |
| Complete pack directory | 1,230,614 bytes (`1.174 MiB`) | 450 / 450 | boosters plus manifest |

All three boosters use `reg:squarederror`, `hist`, `n_jobs=1`, the frozen
`xgb_p03_deeper_regularized` configuration, and exactly 96 ordered `FG0_PM25`
features. The benchmark only called the verified loaders and did not modify the
UBJ files or manifest.

## 4. Host baseline

Measured host: Windows 11, AMD64, AMD Ryzen 7 7745HX, 16 logical CPUs,
31.18 GiB physical RAM, CPython 3.12.10, NumPy 2.2.6, pandas 2.3.3,
SciPy 1.18.1, and XGBoost 3.1.2.

### 4.1 Latency

| Measurement | n | Mean | Median | p95 | Standard deviation |
|---|---:|---:|---:|---:|---:|
| Fresh Python worker lifetime without scientific imports | 15 | 362.96 ms | 371.50 ms | 392.44 ms | 26.55 ms |
| Cold process complete | 15 | 2,670.08 ms | 2,656.85 ms | 2,743.55 ms | 46.81 ms |
| Cold startup/import/IPC overhead | 15 | 2,028.81 ms | 2,009.10 ms | 2,091.66 ms | 38.05 ms |
| Runtime imports within cold worker | 15 | 1,397.85 ms | 1,388.54 ms | 1,437.91 ms | 20.91 ms |
| First request after imports | 15 | 641.27 ms | 645.23 ms | 660.94 ms | 16.30 ms |
| Complete warm request | 50 | 553.15 ms | 547.58 ms | 583.37 ms | 17.41 ms |
| Verify/load three boosters | 50 | 23.39 ms | 22.81 ms | 27.01 ms | 3.54 ms |
| Bounded history CSV load | 50 | 463.18 ms | 460.67 ms | 484.73 ms | 11.36 ms |
| Feature build after history load | 50 | 43.63 ms | 40.71 ms | 71.14 ms | 12.46 ms |
| History load plus feature build | 50 | 506.81 ms | 502.43 ms | 536.55 ms | 16.26 ms |
| Three DMatrix builds | 50 | 6.07 ms | 6.01 ms | 6.99 ms | 0.74 ms |
| Three booster predictions | 50 | 6.20 ms | 5.96 ms | 6.93 ms | 1.68 ms |
| DMatrix plus prediction | 50 | 12.26 ms | 11.98 ms | 13.18 ms | 2.32 ms |

On the measured host, history loading plus feature construction is `91.6%` of
mean warm request time. Native prediction is `2.2%`. Optimisation or conversion
of the booster runtime would therefore target the wrong component at this gate.

### 4.2 Memory, CPU and disk

| Measurement | n | Mean | Median | p95 | Standard deviation |
|---|---:|---:|---:|---:|---:|
| Bare Python/benchmark worker RSS before scientific imports | 15 | 31.88 MiB | 32.41 MiB | 32.55 MiB | 0.87 MiB |
| RSS immediately before booster load in warm process | 50 | 297.10 MiB | 297.70 MiB | 302.55 MiB | 4.63 MiB |
| RSS immediately after three boosters load | 50 | 297.54 MiB | 298.11 MiB | 302.63 MiB | 4.30 MiB |
| Observed booster-load RSS delta | 50 | 0.44 MiB | 0.24 MiB | 1.35 MiB | 0.49 MiB |
| Peak RSS during warm request | 50 | 334.76 MiB | 334.45 MiB | 339.84 MiB | 3.43 MiB |
| RSS after warm request | 50 | 297.47 MiB | 297.78 MiB | 302.61 MiB | 4.26 MiB |
| End-of-run warm steady-state RSS | 1 | 302.58 MiB | 302.58 MiB | 302.58 MiB | — |

Mean aggregate process CPU time was `1,723.13 ms` per `553.15 ms` warm wall
request. Because process CPU time sums work across threads, this is about 3.12
logical-core equivalents over the request interval, not a sampled whole-device
CPU percentage. It is a conservative signal to measure CPU behaviour on the
real SBC; it is not evidence that the small boosters themselves require three
cores.

Disk and memory are distinct:

- boosters: `1.150 MiB` on disk;
- complete model pack: `1.174 MiB` on disk;
- current full research `.venv`: `855.90 MiB` on disk, including
  `793.55 MiB` of site packages;
- host base CPython files excluding global site packages: `134.52 MiB` on disk;
- current warm process: about `303 MiB` resident, with p95 peak near `340 MiB`.

The full research environment is not a proposed edge image. Its size includes
training, evaluation, plotting, dashboard and testing packages that the FG0
headless inference route does not import.

## 5. Dependency boundary

Static import tracing of the current strict-replay route and installed-file
measurement give this split:

| Package | Current role | Required for headless FG0 inference? | Host installed size |
|---|---|---:|---:|
| NumPy 2.2.6 | float32 matrices and finite checks | yes, direct | 51.72 MiB |
| pandas 2.3.3 | bounded CSV parsing, timezone/index work, lags and rolling features | yes, direct | 63.21 MiB |
| XGBoost 3.1.2 | UBJ load, DMatrix, native prediction | yes, direct | 103.45 MiB |
| SciPy 1.18.1 | XGBoost installation/runtime dependency on this host | resolver/transitive, not directly imported | 128.83 MiB |
| scikit-learn 1.7.2 | training/evaluation | no | 41.03 MiB |
| Streamlit 1.63.0 | host dashboard | no | 31.50 MiB |
| SHAP 0.52.0 | research explainability | no | 2.97 MiB |
| matplotlib 3.10.7 | research plotting | no | 28.58 MiB |
| joblib 1.5.2 | training utilities | no | 1.87 MiB |
| paho-mqtt 2.1.0 | optional MQTT transport | only for an MQTT-enabled edge role | 0.56 MiB |

Candidate minimal direct edge set: CPython 3.12, the project inference modules
and frozen config/manifest, `numpy==2.2.6`, `pandas==2.3.3`, and
`xgboost==3.1.2`; let the package resolver install XGBoost's required
transitives, including SciPy. Add `paho-mqtt==2.1.0` only for architecture A's
consumer or architecture B's MQTT output. Do not install scikit-learn,
Streamlit, SHAP or matplotlib for a headless inference-only image.

This is a candidate, not a newly frozen requirements file. D3A removes no
dependency. Official package files currently include Linux AArch64 wheels for
[XGBoost 3.1.2](https://pypi.org/project/xgboost/3.1.2/#files),
[NumPy 2.2.6](https://pypi.org/project/numpy/2.2.6/#files), and
[pandas 2.3.3](https://pypi.org/project/pandas/2.3.3/#files). XGBoost documents
Linux AArch64 wheel support in its
[official installation guide](https://xgboost.readthedocs.io/en/stable/install.html).
The exact candidate SBC OS, Python ABI and glibc compatibility must still be
proved by installation rather than inferred from file listings.

## 6. Exact offline input contract

For an issue time `t`, the existing Scenario-B FG0 runtime requires:

- exactly 168 contiguous hourly timestamps from `t-168h` through `t-1h` in
  `Asia/Singapore`;
- five regional PM2.5 columns—North, South, East, West and Central—at those
  timestamps, or 840 regional numeric slots in the cache;
- the current input `quality_flag` field and a complete, ordered hourly grid;
- no row at `t` and no future observation;
- local derivation of issue hour, day of week, weekend, month and cyclical
  calendar encodings from the timezone-aware issue time;
- the frozen 96-feature order, including own-region lags and cross-region lags
  at 1, 2, 3, 6, 12, 24, 48, 72 and 168 hours, plus past-only rolling mean,
  median, standard deviation, minimum and maximum over 3, 6, 12, 24, 48 and
  168 hours.

The grid must end exactly at `t-1h`; this is the current hard freshness rule.
Missing regional values may remain `NaN` and follow the frozen XGBoost missing
paths, but timestamps cannot be missing, duplicated, shifted, fabricated or
forward-filled into a new issue time. The current live-ingestion publication
latency and a broader elapsed-age threshold have not yet been frozen.

Operational state interpretation:

| State | Condition | Allowed behaviour |
|---|---|---|
| `ONLINE` | Fresh official inputs are being received and the cache contains the exact complete window ending `t-1h` | Issue the new 1h/3h/6h `ForecastResult`; transport/display may be online |
| `OFFLINE EDGE` | Network is unavailable, but the device already has the exact issue-time-valid window ending `t-1h`, verified models/config and local clock | Issue that forecast locally; queue or omit network transport; retain its original issue and target times |
| `STALE` | The cache no longer reaches the required `t-1h` cutoff for a proposed new issue, or freshness cannot be established | Do not invent observations and do not issue a new forecast as fresh; show the last result only as stale with its original timestamps |

Offline capability is therefore bounded, not indefinite. With no new PM2.5
observations, calendar time alone cannot advance the forecast issue time and
predictions must never be fed back as observations.

## 7. Hardware feasibility envelope

Public specifications establish categories, not measured compatibility. The
[Raspberry Pi Zero 2 W product brief](https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-product-brief.pdf)
lists a 64-bit quad-core Cortex-A53 at 1 GHz, 512 MB RAM, microSD and Wi-Fi. The
[Raspberry Pi 4 product brief](https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-product-brief.pdf)
lists a 64-bit quad-core Cortex-A72, 1/2/4/8 GB RAM, microSD, Wi-Fi and Gigabit
Ethernet. The official
[Raspberry Pi 5 page](https://www.raspberrypi.com/products/raspberry-pi-5/)
lists a 2.4 GHz quad-core 64-bit Cortex-A76, 1/2/4/8/16 GB RAM, microSD, Wi-Fi,
Gigabit Ethernet and PCIe.

| Category | Evidence-based assessment |
|---|---|
| Low-end 512 MB Linux SBC | Architecture may be compatible and the model pack easily fits on storage, but the measured p95 process peak of ~340 MiB leaves too little unverified margin for OS, broker/display and cache services. Conditional/high risk; do not select or buy from specs alone. |
| Raspberry-Pi-class 64-bit Linux SBC with at least 2 GB RAM | Plausible first measurement target. ARM64 wheels exist for the direct stack; model storage is trivial; hourly forecasting makes sub-second host inference encouraging. Real installation, thermal/CPU, RSS and fidelity evidence are still absent. |
| Measured desktop/host | Passes this baseline: 2.67 s cold complete, 0.553 s mean warm complete, 0.340 GiB p95 process peak on a much faster 16-logical-CPU/31.18-GiB system. It is the reference, not an SBC proxy. |

Approximate experimental envelope for D3B is: AArch64/ARM64 CPU, a 64-bit
Linux OS compatible with the pinned Python wheels, at least 2 GB RAM for the
first conservative trial, microSD/eMMC storage sufficient for the OS plus the
roughly 1 GiB current environment baseline and logs/cache, and a stable local
clock. Network is required to acquire new observations and for remote MQTT, but
not for a forecast whose exact `t-168h..t-1h` input window is already cached.
These are trial constraints, not a purchase recommendation or final bill of
materials.

## 8. Native XGBoost versus conversion

Native XGBoost is already sufficient for the next feasibility stage. The host
mean for verifying/loading all three native UBJ boosters is `23.39 ms`, and
three DMatrix constructions plus predictions take `12.26 ms`; the pack is only
`1.174 MiB`. Conversion cannot materially address the dominant `506.81 ms`
history/feature path and would introduce a new numerical-fidelity and artefact-
lineage gate.

No ONNX, Treelite, TFLite or other conversion is justified in D3A. Revisit
conversion only if a real SBC fails a predeclared latency, RSS, installation or
startup budget and profiling attributes the failure to native XGBoost rather
than pandas/history handling. TFLite is not a natural first target for these
tree boosters. If conversion later becomes necessary, compare native XGBoost,
Treelite and a demonstrably compatible ONNX route against the same frozen
request set and `ForecastResult` contract.

## 9. Frozen future edge-fidelity requirement

Any future edge runtime must use the same frozen booster hashes, ordered
96-feature contract, issue-time window and `forecast_result_v1` semantics. For
every region and each 1h/3h/6h horizon:

```text
abs(edge_prediction - verified_host_prediction) <= 1e-12
```

It must also reproduce canonical region/horizon ordering, issue/target times,
model/version/provenance fields, availability/trend derivation and deterministic
result identity. Any row above tolerance fails the fidelity gate. Quantisation,
tolerance relaxation or a smaller approximation may not silently trade
scientific fidelity for deployment convenience; that would require a separate
authorised scientific decision and new evidence.

## 10. Future deployment architectures

Architecture A—host inference:

```text
Host Forecast Runtime -> ForecastResult -> D1 MQTT projection
                      -> local broker -> edge display/consumer
```

D1 has already proven this transport boundary through a real Mosquitto 2.1.2
localhost round trip at QoS 1, `retain=false`, with five valid regional
messages matching the CLI/Streamlit strict replay. D3A adds no new hardware
consumer.

Architecture B—edge inference:

```text
issue-time-safe cached/received five-region PM2.5 history
  -> verified edge Forecast Runtime
  -> canonical ForecastResult
  -> local display and/or D1-compatible MQTT projection
```

Architecture B must fail closed to `STALE` when the input cache cannot prove the
exact cutoff. D3A does not implement it.

The existing D1 `pm25_forecast_message_v1` regional topics are sufficient for a
later ThingsBoard telemetry adapter without changing model inputs, predictions
or forecasting science. ThingsBoard could add operational visualisation,
device status and message monitoring; it adds no forecasting accuracy,
scientific validation, model evidence or holdout value. It remains optional and
unimplemented.

## 11. Explicit answers and D3B gate

1. **Current model-pack size:** three boosters are 1,205,851 bytes
   (`1.150 MiB`); boosters plus manifest are 1,230,614 bytes (`1.174 MiB`).
2. **Cold startup latency:** mean `2,670.08 ms`, median `2,656.85 ms`, p95
   `2,743.55 ms`, standard deviation `46.81 ms` for fresh-process completion;
   runtime imports alone average `1,397.85 ms`.
3. **Warm forecast latency:** mean `553.15 ms`, median `547.58 ms`, p95
   `583.37 ms`, standard deviation `17.41 ms`; native inference averages
   `12.26 ms`.
4. **Runtime memory footprint:** warm steady RSS `302.58 MiB`; request peak
   mean `334.76 MiB` and p95 `339.84 MiB`; bare worker mean `31.88 MiB`.
5. **Minimum inference dependencies:** CPython, project inference/config files,
   NumPy, pandas and XGBoost plus resolver-required transitives; Paho only when
   MQTT is used. scikit-learn, Streamlit, SHAP and matplotlib are not required.
6. **Offline input requirements:** exact contiguous `t-168h..t-1h` hourly
   five-region PM2.5 cache (840 slots), quality/timestamp context, issue time and
   frozen feature/model contract; no future, fabricated or recursively predicted
   observations.
7. **Is native XGBoost sufficient?** Yes for the next trial: model/load/inference
   evidence shows no current native-runtime bottleneck.
8. **Is conversion justified?** No. It is unmeasured complexity directed at a
   non-dominant component.
9. **Does Raspberry-Pi-class hardware appear plausible?** Yes, conditionally,
   for a 64-bit Linux class with at least 2 GB RAM; this is not device proof.
10. **Is physical hardware purchase now justified?** No. First benchmark an
    available, borrowed or otherwise non-committing ARM64 Linux SBC environment.
11. **Does ThingsBoard add scientific value?** No. It can add operational
    monitoring only; D1's schema is already adequate for a later adapter.
12. **Recommended D3B next step:** run the same isolated script and a fixed
    multi-request fidelity corpus on one real 64-bit Raspberry-Pi-class Linux
    SBC, using native pinned XGBoost first. Record installation compatibility,
    cold/warm latency, per-stage timing, RSS, CPU/thermal behaviour, storage,
    offline cache/recovery and the `1e-12` cross-host fidelity gate before any
    purchase selection or conversion experiment.
13. **Final-holdout status:** sealed for scientific evaluation with a recorded
    byte-level access incident. D3A made no new final-holdout access and produced
    no final-holdout prediction, score, selection or scientific conclusion.

## 12. Verdict

EDGE INFERENCE FEASIBILITY CONDITIONAL
