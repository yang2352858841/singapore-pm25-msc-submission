# IoT Deployment Architecture

## Document status

- Project: **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**
- Subtitle: **Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**
- Deployment track: **D0 — IoT Architecture Freeze**
- Status: architecture and interface design only; no MQTT, API, ESP32 or production-ingestion implementation is authorised by D0.

The primary project remains supervised time-series regression of future regional
PM2.5 concentration in µg/m³. The IoT layer is an engineering deployment
proof-of-concept and is not a new scientific experiment, monitoring network or
source of forecasting evidence.

## Frozen end-to-end architecture

```text
Official NEA PM2.5 / weather observations
        ↓
Existing leakage-safe preprocessing
        ↓
Frozen PM2.5 forecasting pipeline
        ↓
1h / 3h / 6h regional forecasts
        ↓
Trend interpretation + empirical uncertainty
        ↓
Forecast service
        ↓
MQTT / API transport
        ↓
Five Virtual Regional Deployment Nodes
  North | South | East | West | Central
        ↓
One Physical ESP32 PM2.5 Forecast IoT Terminal
        ↓
Streamlit research dashboard
        +
Optional simplified ThingsBoard IoT telemetry view
```

The forecast service is the boundary between frozen forecasting outputs and
deployment transport. It validates and serialises an already produced forecast;
it must not retrain, retune or silently modify the model output. MQTT is the
preferred device transport. A read-only API may provide the same canonical
message to Streamlit or a client that cannot subscribe to MQTT.

## Simulation and provenance boundary

Environmental observations are **not simulated**. In LIVE mode, observations
must come from official NEA/data.gov.sg sources after their provenance and
availability semantics are verified. In HISTORICAL_REPLAY mode, observations
must come from authorised development-period official data and retain their
historical timestamps.

Only the IoT communication, deployment endpoint and message-transport layer are
simulated. The five regional nodes represent logical forecast-delivery
endpoints. They are **not virtual sensors**, do not measure the environment and
must never be described as monitoring stations. The one physical terminal
displays official observations and project-generated forecasts; it is not a
regional measurement device.

Official observations and project forecasts must remain visibly distinct in
every consumer. Every view must show data source, mode, issue time and model
version, and must identify project forecasts as experimental rather than
official NEA forecasts.

## Component responsibilities

| Component | Responsibility | Prohibited responsibility |
|---|---|---|
| Official observation source | Supply traceable PM2.5 and, where authorised, weather observations | Supply a project forecast |
| Existing preprocessing | Enforce the frozen issue-time-safe information set | Use data unavailable at the issue time |
| Frozen forecasting pipeline | Produce direct pooled regional 1h/3h/6h forecasts | Retrain or change model selection within the deployment layer |
| Trend/uncertainty layer | Derive trend interpretation and attach empirical error information | Convert trend into the primary ML target or imply guaranteed coverage |
| Forecast service | Validate, version and serialise forecast messages | Alter predictions or use transport outcomes as accuracy evidence |
| Virtual regional node | Publish/deliver one region's canonical message | Sense PM2.5 or claim to be a monitoring station |
| PM2.5 Forecast IoT Terminal | Select a region and display the canonical message | Actuate equipment or represent local sensing as regional truth |
| Streamlit dashboard | Present research evidence, provenance, freshness and deployment status | Conflate official observations with project forecasts |
| Optional ThingsBoard view | Show simplified engineering telemetry | Replace the Streamlit research dashboard or establish forecast accuracy |

## Forecast service contract

The service should reject a message when required fields are absent, units or
regions are invalid, target timestamps disagree with the 1h/3h/6h horizons, or
the source timestamp is later than the issue time. The service should expose
health and message-validation status separately from forecast values.

LIVE mode is a future design only in D0. Its intended flow is:

1. retrieve an official NEA/data.gov.sg observation with source and retrieval metadata;
2. establish the latest eligible issue-time information set without assuming undocumented publication latency;
3. run the separately authorised frozen forecasting pipeline;
4. attach issue time and the three target timestamps;
5. validate and publish the canonical regional messages; and
6. show freshness or staleness explicitly, failing closed or using labelled cached data when live retrieval fails.

Production ingestion, broker deployment and forecast execution are not part of
D0. A future implementation must preserve official provenance, issue-time
timestamps, target timestamps and availability semantics.

## Five virtual regional deployment nodes

The proposed MQTT data topics are:

```text
pm25/forecast/north
pm25/forecast/south
pm25/forecast/east
pm25/forecast/west
pm25/forecast/central
```

Recommended supporting topics are `pm25/status/service` for forecast-service
health and `pm25/status/terminal/{terminal_id}` for device connectivity. Status
topics must not carry alternative forecast values.

- Publish forecast messages at MQTT QoS 1.
- Treat delivery as at least once; consumers must tolerate duplicates.
- Deduplicate on the canonical key `region + issue_time + model_version`.
- Derive `message_id` deterministically from that key, or verify that a supplied
  identifier maps one-to-one to it.
- If the same deduplication key arrives with different forecast content, reject
  or quarantine it as a conflict rather than silently overwriting it.
- Preserve messages only as needed for reconnection/demo behaviour; a retained
  message must still expose its issue time and freshness so it cannot appear new.

### Canonical JSON payload proposal

```json
{
  "schema_version": "pm25_forecast_message_v1",
  "message_id": "sha256:<region|issue_time|model_version>",
  "region": "North",
  "issue_time": "2026-08-13T12:00:00+08:00",
  "observation_time": "2026-08-13T11:00:00+08:00",
  "observed_pm25": {
    "value": 18.0,
    "unit": "ug/m3",
    "status": "AVAILABLE"
  },
  "forecast_1h": {
    "target_time": "2026-08-13T13:00:00+08:00",
    "value": 18.7,
    "unit": "ug/m3"
  },
  "forecast_3h": {
    "target_time": "2026-08-13T15:00:00+08:00",
    "value": 19.4,
    "unit": "ug/m3"
  },
  "forecast_6h": {
    "target_time": "2026-08-13T18:00:00+08:00",
    "value": 20.1,
    "unit": "ug/m3"
  },
  "trend": {
    "label": "RISING",
    "basis": "DERIVED_FROM_CONTINUOUS_FORECASTS"
  },
  "uncertainty": {
    "method": "EMPIRICAL_RESIDUAL_BAND",
    "status": "DEVELOPMENT_EVIDENCE_WITH_LIMITATIONS",
    "by_horizon": {
      "1h": {"lower": 12.3, "upper": 25.1, "nominal_coverage": 0.9},
      "3h": {"lower": 11.5, "upper": 27.3, "nominal_coverage": 0.9},
      "6h": {"lower": 10.2, "upper": 30.0, "nominal_coverage": 0.9}
    }
  },
  "model_version": "<frozen-model-version>",
  "data_source": "NEA",
  "mode": "HISTORICAL_REPLAY",
  "deployment_node_type": "VIRTUAL_REGIONAL_NODE",
  "published_at": "2026-08-13T12:00:01+08:00"
}
```

The values above are schema examples only, not scientific results or live
observations. Allowed `mode` values are `LIVE` and `HISTORICAL_REPLAY`.
`deployment_node_type` is fixed to `VIRTUAL_REGIONAL_NODE`. Timestamps use
ISO 8601 with the Singapore UTC+08:00 offset. Implementations must use the
actual frozen model identifier and must not alter historical identifiers.

## Physical PM2.5 Forecast IoT Terminal

The physical device is named **PM2.5 Forecast IoT Terminal**. It must not be
called a PM2.5 monitoring station.

Minimum recommended functions are:

- ESP32 with Wi-Fi;
- MQTT subscriber or read-only API client;
- OLED display;
- region selector button or rotary encoder;
- RGB LED or status LEDs;
- connection-status display; and
- optional buzzer, disabled by default and carrying no public-warning meaning.

The OLED must be capable of displaying the region, current official PM2.5
observation, +1h/+3h/+6h project forecasts, derived trend,
uncertainty/status, issue time, and `LIVE` or `HISTORICAL REPLAY` mode. On a
small display, these fields may rotate across pages, but mode and stale/offline
status must remain conspicuous.

Fan control, purifier control, MQ-135, DHT11, gas sensing and actuator logic are
outside the frozen scope. A PM2.5 sensor is not required for the MVP. If one is
separately authorised later, its output must be labelled **LOCAL SENSING
DEMONSTRATION ONLY** and must never be treated as regional NEA ground truth or
used to retrain the frozen forecasting model.

## Deployment-track sequence

1. **D0 — IoT Architecture Freeze**: complete; preserve this document set and
   its transport/provenance boundary.
2. **D1 — Forecast Service + MQTT**: implement the canonical service and
   transport contract.
3. **D2 — Historical Replay + Streamlit**: implement issue-time-safe replay and
   consistent dashboard display.
4. **D3A — Edge-Inference Feasibility**: benchmark runtime and resource fit
   before selecting a platform.
5. **D3B — On-Device Model Deployment**: deploy an eligible frozen model and
   verify prediction fidelity against host inference.
6. **D3C — Physical Forecast Terminal**: build the single display terminal;
   model inference on that terminal is not assumed.
7. **D4 — Online / Offline End-to-End Evaluation**: evaluate routing, cached and
   stale states, transport, recovery and display integrity separately from ML
   accuracy.

These deployment stages do not renumber the scientific phases. The next
scientific phase remains **Phase 5A — 2025–2026 Weather Acquisition and QC
Gate**, to be started only under separate authorisation.

## Research Architecture v2.1 edge extension

The planned deployment architecture now distinguishes **SERVER / HOST
INFERENCE** from **EDGE / ON-DEVICE INFERENCE**. Both must consume the same
eligible issue-time state and identify the frozen model/version. The project is
not committed to a specific device: a Linux SBC/Raspberry Pi-class platform and,
for sufficiently small artefacts, a microcontroller-class platform are
candidates. ESP32 may remain a display/lightweight endpoint.

All routes and displays must expose one of three operational states:

- `ONLINE` for fresh official inputs;
- `OFFLINE EDGE` for temporary network loss with a sufficiently fresh cached,
  issue-time-valid state; or
- `STALE` when cached input age exceeds a predeclared limit.

`OFFLINE EDGE` supports only the frozen 1h/3h/6h forecasts. It does not allow
unbounded recursive forecasts. `STALE` must warn visibly and must not appear as
a fresh live forecast. The future Phase 5D orchestrator owns deterministic
model/fallback eligibility; the transport layer must not silently override it.
