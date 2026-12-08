# Deployment Scope Freeze

## D0 status

This file freezes the engineering deployment proof-of-concept for
**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore** under
**Deployment Track D0 — IoT Architecture Freeze**. The project remains a
time-series regression research project. D0 authorises documentation only.

## Proposal-era D0 MVP intent

The D0 proposal originally listed the following proof-of-concept components.
That historical intent is retained here, but the later Phase 7D closure
supersedes the physical-terminal item for current completion scope.

- five virtual regional deployment nodes: North, South, East, West and Central;
- MQTT transport using the frozen canonical forecast-message contract;
- issue-time-safe historical replay using authorised development-period data only;
- Streamlit research-dashboard integration; and
- one physical ESP32 **PM2.5 Forecast IoT Terminal** (proposal-era intent;
  currently optional and non-blocking).

The five virtual nodes are logical forecast-delivery endpoints, not virtual
sensors or monitoring stations. If built later, the terminal is a display
endpoint, not a PM2.5 monitoring station.

## Current completed demonstration scope

The authoritative completed demo path is local Streamlit plus localhost
Mosquitto/MQTT with five logical regional endpoints. A physical ESP32,
Raspberry-Pi-class terminal or on-device deployment is optional future work and
is not required for the dissertation, video, local demo or project completion.

## Optional components

- simplified ThingsBoard telemetry view;
- buzzer with no public-warning meaning;
- enclosure; and
- local PM sensor, only under separate authorisation and labelled **LOCAL SENSING DEMONSTRATION ONLY**.

Optional components must not delay or displace required scientific work. A local
sensor is not regional NEA ground truth and must never be used to retrain the
frozen forecasting model.

## Out of scope

- five physical monitoring stations;
- national sensor deployment;
- air-purifier or fan control;
- any actuator control;
- traffic sensing;
- MQ-135, DHT11 or gas-sensing additions unless separately authorised;
- local-sensor retraining;
- describing virtual nodes as real sensors or monitoring stations;
- using the IoT layer to establish forecasting-model accuracy;
- production live ingestion during D0; and
- changes to the frozen model, parameters, features, manifests, hashes, predictions or final-selection rule.

## Explicit simulation boundary

Environmental observations are not simulated. LIVE mode will use verified
official NEA/data.gov.sg observations; HISTORICAL_REPLAY will use authorised
official development-period observations with their historical provenance.
Only IoT communication, deployment endpoints and message transport are
simulated. The completed final-evaluation period remains excluded from replay;
its one-time scientific access does not make it development/demo input.

## Phase 7A live/current implementation

Phase 7A is now ready as an operational/demonstration input and inference path.
It uses official data.gov.sg / NEA current five-region PM2.5, records source and
freshness provenance, requires a complete real 168-hour history, and fails
closed rather than inventing missing observations. At Phase 7A completion its
runtime model was the verified fold-06 strict-replay FG0 pack, explicitly
distinct from the final scientific artefact set; Phase 7C later supersedes the
live/current model identity only. Phase 7A added no deployment refit, weather
route, offline cache or third-party fallback.

## Phase 7B Streamlit live/current integration

Phase 7B adds a distinct `LIVE / CURRENT` mode to the existing Streamlit
application while preserving `HISTORICAL REPLAY — NOT LIVE SENSOR DATA`. The
live view calls the exact Phase 7A runtime, labels official observations and
project forecasts separately, displays freshness and source/model provenance,
and fails closed without fabricated cards. It adds no feature builder, model
training, deployment refit, scientific scoring or final-holdout access.

## Phase 7C FG0 operational deployment refit

Phase 7C is complete as a separately governed post-evaluation operational model
pack. `fg0_pm25_deployment_refit_v1` reuses the frozen `FG0_PM25`, 96-feature
Scenario B, `xgb_p03_deeper_regularized`, seed-20260713 contract and fits exactly
one pooled direct model for each of 1 h, 3 h and 6 h. It uses all legitimate
observed PM2.5 targets through `2026-06-01T00:00:00+08:00`, with a
horizon-specific final issue-time purge.

`LIVE / CURRENT` uses this deployment pack by default. `HISTORICAL REPLAY`
continues to use `strict_replay_fg0_fold06_model_pack_v1`. The deployment pack
is not `phase6a_fg0_pm25_final_evaluation_v1`, supplies no new scientific
accuracy evidence, and does not modify the immutable Phase 6 release. See
`reports/phase7c_fg0_deployment_refit.md`.

## Phase 7D demo and transport closure

Phase 7D closes the stable local demonstration path. The Streamlit application
is localhost-bound and retains isolated `LIVE / CURRENT` and
`HISTORICAL REPLAY` modes. The versioned MQTT v1 successor transports either
mode without changing its `ForecastResult`, model identity or source
provenance. The original D1 historical-only v0 contract remains preserved.

Phase 7D requires no physical terminal or new hardware. The earlier D0 terminal
concept remains optional future deployment work; it is not a dissertation,
video or demo blocker. No public site was deployed because the repository has
no existing host workflow. See `reports/phase7d_demo_and_deployment_closure.md`
and `docs/DEMO_RUNBOOK.md`.

## Deployment tracks

1. **D0 — IoT Architecture Freeze**: `COMPLETE`; preserve the frozen message,
   replay, simulation and scientific-evaluation boundaries.
2. **D1 — Forecast Service + MQTT**: `COMPLETE`.
3. **D2 — Historical Replay + Streamlit**: `COMPLETE`.
4. **D3A — Edge-Inference Feasibility**: `COMPLETE AS FEASIBILITY EVIDENCE` on
   the host; this is not physical edge execution.
5. **D3B — On-Device Model Deployment**: `OPTIONAL / NOT EXECUTED`.
6. **D3C — Physical Forecast Terminal**: `OPTIONAL / NOT EXECUTED`.
7. **D4 — Online / Offline End-to-End Evaluation**: `LOCAL DEMO PATH COMPLETE`;
   public hosting and broader host/edge recovery remain optional/not deployed.

These are a separate deployment sequence. Existing scientific phases must not be
renumbered or rewritten. Phase 6A, Phase 6B1, Phase 6B2, the one-time Phase 6
scientific evaluation and Phase 6C release validation are complete. The
immutable final release cannot be rerun, retuned or replaced by deployment
work. The unresolved weather route remains optional and does not alter the
completed PM2.5-only scientific result.

## Edge AI deployment track

Supervisor feedback motivated investigation of on-device inference because the
candidate forecasting artefacts may be compact. D3A completed the host-side
feasibility assessment; physical edge implementation remains optional and was
not executed. This deployment evidence does not change the primary time-series
regression task.

Two inference modes are allowed for future evaluation:

- **SERVER / HOST INFERENCE**; and
- **EDGE / ON-DEVICE INFERENCE**.

No physical platform was selected or executed. A compact Linux SBC or Raspberry
Pi-class device remains a candidate for optional D3B work. A
microcontroller-class device is eligible only after platform-specific resource
evidence. The project is not committed to ESP32-only inference; an ESP32 may
remain a display or lightweight endpoint.

All future consumers must distinguish:

- `ONLINE`: fresh official inputs permit normal eligible inference;
- `OFFLINE EDGE`: the network is temporarily unavailable but a sufficiently
  fresh cached issue-time-valid state permits local 1h/3h/6h inference; and
- `STALE`: cached inputs exceed the predeclared freshness limit, requiring a
  warning and prohibiting presentation as a fresh live forecast.

Offline inference does not authorise recursive or unlimited forecasting without
new observations.

## Edge evaluation boundary

D3A recorded host-side prediction fidelity, latency, model size, RAM/memory,
startup and dependency-footprint evidence. Optional physical D3B/D3C work and
any broader D4 extension would still need platform-specific CPU/power,
network-independence, cache/stale, reconnection and offline-to-online recovery
evidence. These deployment measures remain separate from MAE, RMSE,
persistence skill and final-holdout scientific evidence.

Model selection must consider accuracy, complexity and deployability. A simpler
validated model may be preferred when a more complex candidate provides only
negligible stable development-fold benefit but materially increases resource,
reproducibility or missing-modality risk.

## Project priority order

1. Preserve the completed immutable ML final evaluation.
2. Final report / dissertation successor integrating Phase 6 results.
3. Streamlit research dashboard.
4. MQTT and five virtual deployment nodes.
5. Optional physical edge/on-device implementation and forecast terminal.
6. Simplified ThingsBoard telemetry view.
7. Optional local PM sensor.

If deployment work threatens the scientific timeline, remove ThingsBoard and
optional hardware first. Never compromise or overwrite the completed scientific
final release to preserve IoT scope.

## Change control

Any change that adds sensing, actuation, production ingestion, model retraining,
another deployment refit or any further scientific final-holdout access
requires separate explicit authorisation. A second scientific final evaluation
is prohibited.
D0 is complete because the architecture, replay rules, evaluation boundary and
scope were documented and validated. Later implemented tracks retain their own
authorisation and evidence boundaries.
