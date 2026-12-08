# Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

**Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**

This MSc Artificial Intelligence research project forecasts **regional 1-hour PM2.5 concentration (µg/m³)** in Singapore at **1, 3 and 6 hours** ahead. A pooled direct regressor for each horizon covers **North, South, East, West and Central**. The local Streamlit app presents official observations, project forecasts, their issue and target times, and derived trend labels.

## Reviewer Quick Start

| Requirement | What you need |
| --- | --- |
| Operating system | **Windows 11 x64** is the tested platform. Binary dependency resolution was checked for macOS Intel/Apple Silicon and Linux x86-64/ARM64 with glibc 2.28 or later. Native macOS and Linux runs remain untested. |
| Python and GPU | uv selects **Python 3.12**. The tested patch version is 3.12.10. The demo runs on **CPU**. |
| Internet and API key | Internet is needed for the initial clone and dependency sync, and for **LIVE / CURRENT**. Both replay modes work offline after setup. The reviewer workflow needs no API key. |
| Included resources | The repository contains all **12 runtime models**, historical replay inputs, feature definitions, app configuration, and local artwork. |

Install uv for your operating system by following the [official uv installation guide](https://docs.astral.sh/uv/getting-started/installation/). Open a new terminal and check that `uv --version` works.

Clone the public submission repository and start the app:

```sh
git clone --branch main https://github.com/yang2352858841/singapore-pm25-msc-submission.git
cd singapore-pm25-msc-submission
uv sync --locked
uv run --locked python -m streamlit run streamlit_app.py
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501). The dashboard starts in **LIVE / CURRENT** without making an automatic data request. Select **WIND MOMENTUM REPLAY** to begin the offline demo. Stop the server with Ctrl+C in the terminal.

| Mode | What to do |
| --- | --- |
| **WIND MOMENTUM REPLAY** · recommended first | Select **15 October 2024, 14:00 or 17:00 SGT**, then **Run paired Wind Momentum forecast** and choose **West**. At 17:00 the Wind Momentum cards show **8.01, 9.41 and 10.91 µg/m³**. The regional table covers all five regions. |
| **HISTORICAL REPLAY** | Select **15 October 2024, 14:00 SGT** and **Run Historical Forecast** for the strict Fold-06 FG0 forecast. |
| **LIVE / CURRENT** | Click **Refresh Now** for official PM2.5 input and the FG0 deployment forecast. The app displays source status and freshness. **LIVE WIND is unavailable.** |

Use the [illustrated demo walkthrough](docs/DEMO_RUNBOOK.md) for the exact controls in all three modes and the [expected replay results](examples/README.md) to check your screen. The original Windows one-click launcher is `START_PM25.bat`. The POSIX shell wrapper `START_PM25.sh` was checked through Git Bash on Windows. See [reviewer environment and platform details](docs/REVIEWER_ENVIRONMENT.md).

<details>
<summary>Troubleshooting and pip fallback</summary>

- **Port 8501 is busy.** Close the existing app server before launching another copy.
- **LIVE feed is unavailable.** Switch to either bundled replay mode. Historical replay requires no key, broker or additional data download.
- **XGBoost reports a missing native library.** See the [platform notes](docs/REVIEWER_ENVIRONMENT.md#platform-verification-on-7-december-2026).
- **uv cannot be installed.** See the [verified pip fallback](docs/REVIEWER_ENVIRONMENT.md#pip-fallback-on-windows).

</details>

![Wind Momentum Replay in the Futuristic Demo Edition, showing the West region at 17:00 SGT and forecasts for all three horizons](docs/screenshots/wind-momentum-replay.png)

*Actual run of the 3 December 2026 Futuristic Demo Edition used at the Viva. The chart compares point predictions for one development-period case. Its series show forecast disagreement.*

## Research objectives and findings

1. Measure how accurately regional PM2.5 can be forecast at 1, 3 and 6 hours using information available at issue time.
2. Test whether availability-aware wind inputs improve on a PM2.5-history backbone.

The R6.4.1 dissertation and R3.1 Viva use the same frozen scientific evidence. H1–H4 are retrospective labels for the corresponding analyses.

| Hypothesis | Finding |
| --- | --- |
| **H1 · FG0 vs persistence** | Supported by the one-time final point estimates. FG0 improved equal-region macro MAE at every horizon and had positive skill in all 15 region–horizon comparisons. |
| **H2 · Incremental wind value** | Limited development support. Across six matched folds, FG_WIND lowered mean macro MAE by **0.76%, 0.91% and 0.54%** at 1, 3 and 6 hours. Shared selection folds and unadjusted intervals limit inference. Final-period wind availability provenance remained unresolved, so there is no final-period estimate for FG_WIND. |
| **H3 · TCN replacement** | The tested temporal convolutional network did not satisfy the predeclared Phase 5B replacement criteria on matched development folds and seeds. |
| **H4 · GRU replacement** | The tested gated recurrent unit did not satisfy the same replacement criteria. FG0 was retained. |

### Final scientific evaluation

| Direct horizon | FG0 MAE (µg/m³) | FG0 RMSE (µg/m³) | Matched persistence MAE (µg/m³) | MAE skill |
| --- | ---: | ---: | ---: | ---: |
| 1 hour | 3.63 | 4.91 | 4.15 | **12.56%** |
| 3 hours | 4.20 | 5.60 | 5.08 | **17.28%** |
| 6 hours | 4.50 | 5.92 | 5.65 | **20.35%** |

These are published equal-region macro results. Skill is `1 − MAE(FG0) / MAE(matched persistence)`. Absolute FG0 error increases with horizon, even as skill improves because persistence degrades faster. [Frozen aggregate results](reports/tables/phase6c_final_holdout_summary.csv)

The held-out event analysis recorded **zero recall at every horizon** for the frozen `>55 µg/m³` cutoff, with 20 positive cases per horizon. Rapid rises and high concentrations were systematically underpredicted. The app is a research prototype. Use NEA for official air-quality information. The ensemble, SHAP, and empirical uncertainty analyses are development evidence. SHAP describes model-associated feature contributions, and the replay display shows point forecasts. [Known limitations](KNOWN_LIMITATIONS.md)

## System architecture

```mermaid
flowchart LR
    A["NEA and data.gov.sg observations"] --> B["Timestamp checks, source availability and past-only features"]
    B --> C["Chronological development folds"]
    C --> D["Persistence, XGBoost, TCN, GRU and ensemble studies"]
    D --> E["Frozen FG0 scientific evaluation and released aggregates"]
    A --> F["Official current input or bundled development snapshots"]
    F --> G["Verified deployment or Fold-06 replay model packs"]
    G --> H["Local Streamlit dashboard"]
    G --> I["Optional local MQTT delivery for FG0 modes"]
```

Python, pandas and NumPy handle data processing. XGBoost supplies the direct FG0 and wind models. PyTorch supports the TCN and GRU comparisons. The research code includes matched persistence, feature-group ablation, SHAP, a fixed ensemble study and empirical uncertainty analysis. Streamlit serves the dashboard and Paho MQTT transports canonical FG0 forecast messages to five logical regional endpoints.

### Scientific and runtime model identities

| Role or app mode | Models and inputs |
| --- | --- |
| **Final scientific evaluation** | `phase6a_fg0_pm25_final_evaluation_v1`. Three frozen 96-feature FG0 models generated the reported one-time holdout results. This release includes the aggregate evidence. |
| **LIVE / CURRENT** | `fg0_pm25_deployment_refit_v1`. Three post-evaluation 96-feature FG0 models use official PM2.5 and a contiguous 168-hour input window. Click **Refresh Now**. The app reports unavailable or stale inputs explicitly. The refit has a separate operational identity. |
| **HISTORICAL REPLAY** | `strict_replay_fg0_fold06_model_pack_v1`. Three 96-feature FG0 models run offline at **15 October 2024, 14:00 SGT** using the supplied development input window. Select **Run Historical Forecast**. |
| **WIND MOMENTUM REPLAY** | `wind_momentum_replay_fold06_v1`. Shares the Fold-06 FG0 models and adds three 114-feature FG_WIND models and three 118-feature Wind Momentum models. Select **14:00 or 17:00 SGT on 15 October 2024** and **Run paired Wind Momentum forecast**. Inspect the five-region table or export the comparison. |

**LIVE WIND and LIVE Wind Momentum are unavailable.** Wind Momentum is exploratory and showed no consistent incremental MAE improvement over FG_WIND. The 12 shipped boosters serve the three app modes. [Live forecast screenshot](docs/screenshots/live-current.png) · [Strict FG0 replay screenshot](docs/screenshots/historical-replay.png)

## Repository and reproducibility

| Location | Contents |
| --- | --- |
| [`src/pm25_forecasting/`](src/pm25_forecasting/) and [`scripts/`](scripts/) | Official-source acquisition, preprocessing, availability-aware feature construction, forecasting, validation, Streamlit adapters and MQTT. |
| [`configs/`](configs/) and [`experiments/`](experiments/) | Research protocols, feature and split definitions, and the fixed development ensemble implementation. |
| [`research_extensions/wind_momentum/`](research_extensions/wind_momentum/) | Proxy definition, development runner, frozen aggregate evidence and replay lineage. |
| [`models/`](models/), [`assets/`](assets/) and [`data/demo/`](data/demo/) | Twelve verified runtime boosters, local visuals and approved historical replay inputs. |
| [`examples/`](examples/) | Expected screen values for the two bundled replay times and links to the full-precision baselines. |
| [`tests/`](tests/) and [`scripts/windows_launcher/`](scripts/windows_launcher/) | Model, replay, transport, leakage and launcher regression coverage. |
| [`reports/`](reports/) and [`paper/`](paper/) | Released research evidence and historical project records. |
| [`docs/`](docs/) | Demo walkthrough, screenshots, reviewer verification and [repository map](docs/REPOSITORY_MAP.md). |

The original study used chronological development folds, a horizon-specific purge, and a separate one-time final period. Scenario B limits PM2.5 input to the information cutoff at `t−1`. The wind comparison uses the frozen `LATENCY_T_MINUS_2` rule. [Reviewer environment](docs/REVIEWER_ENVIRONMENT.md) describes optional test and research dependencies. Reproducing development experiments requires the corresponding authorised archival snapshots and contracts. The shipped snapshots support deterministic software replay. See the [data source audit](docs/data_source_audit.md), [release scope and verification](docs/MSC_RELEASE_SCOPE.md), and [P001 disclosure](docs/P001_AUDIT_DISCLOSURE_EXISTING.txt).

The [submission scope](docs/MSC_RELEASE_SCOPE.md#privacy-and-repository-history) explains which materials are held in the restricted research archive and how to request authorised access.

### Data attribution

This release contains National Environment Agency data from the data.gov.sg PM2.5 API accessed on 28 October 2026, and derived inputs from Historical 1-hr PM2.5, Wind Speed and Wind Direction archive sources checked on 15 July 2026. The data are available under the Singapore Open Data Licence v1.0. See the [historical PM2.5 dataset](https://data.gov.sg/datasets/d_6c0d5fc34838b12472475fdb73c0af29/view), [PM2.5 API guide](https://guide.data.gov.sg/developer-guide/real-time-apis), [wind speed](https://data.gov.sg/collections/2280/view), [wind direction](https://data.gov.sg/collections/2281/view) and [licence terms](https://data.gov.sg/open-data-licence).
