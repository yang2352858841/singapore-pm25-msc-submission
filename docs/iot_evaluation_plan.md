# IoT Deployment Evaluation Plan

## Evaluation boundary

This plan evaluates the engineering deployment proof-of-concept for
**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**. It does
not revise or extend the scientific model evaluation.

Forecast accuracy evaluates the ML research. Message delivery and display integrity evaluate the IoT deployment prototype. The IoT prototype must never be used as evidence that the forecasting model is accurate.

## Separate evidence streams

| Scientific ML evaluation (unchanged) | IoT engineering evaluation (D4) |
|---|---|
| Persistence comparison | Message delivery success rate |
| MAE and RMSE | Publish-to-display latency |
| 1h/3h/6h performance | Payload correctness |
| `FG0_PM25` versus `FG_WIND` | Region switching correctness |
| Rolling validation | Reconnection recovery |
| One-time completed final-holdout evaluation | Duplicated-message handling |
| SHAP and failure analysis | Historical replay temporal integrity |
| Uncertainty analysis | Correct LIVE/REPLAY labelling and cross-display consistency |

Transport latency, broker uptime and correct rendering cannot demonstrate low
forecast error. Conversely, a scientific forecasting error is not automatically
an MQTT delivery failure. Reports, tables and plots must keep the two evidence
streams separate.

## Canonical test oracle

For each test message, archive one canonical JSON fixture and checksum. Broker
receipt, Streamlit state and ESP32-rendered state must be compared with that
fixture using the same message ID. Numeric comparisons must define display
rounding explicitly; stored payload values must not be overwritten with rounded
display values.

Tests should cover all five regions, 1h/3h/6h fields, both modes, available and
missing observations, uncertainty present/unavailable, stale status, duplicate
delivery, broker interruption and malformed/conflicting payloads.

## Proposed metrics and acceptance rules

Targets below are engineering MVP acceptance criteria, not scientific claims.
They may be tightened before D4 without changing the forecasting protocol.

| Metric | Measurement | Proposed D4 MVP acceptance |
|---|---|---|
| Message delivery success rate | Unique valid message IDs received by the intended consumer / unique valid IDs published during a controlled run | 100% in a controlled local 100-message test at QoS 1; retries may occur |
| Publish-to-display latency | Monotonic time from successful publish call to complete consumer display update | Report median, p95 and maximum separately for Streamlit and ESP32; provisional p95 ≤ 2 s on the documented local network |
| Payload correctness | Required fields, enum values, timestamps, units, region/topic match, model version and schema validation | 100% of accepted test messages valid; malformed or conflicting messages rejected visibly |
| Region switching correctness | Selected region and all displayed fields match the latest valid canonical message for that region | 100% across a scripted sequence covering all five regions |
| Reconnection recovery | Time and correctness from broker/network restoration to the latest valid non-stale display | Recover without manual reset in each controlled outage; report recovery time and lost IDs |
| Duplicated-message handling | Duplicate deliveries that cause an extra state transition or duplicate display/log record | Zero user-visible duplicates for identical deduplication keys; conflicting duplicates quarantined |
| Replay temporal integrity | Future-data disclosures or event-order violations | Zero across boundary-injection, acceleration, pause/resume and reconnect tests |
| Mode labelling | Frames/screens with correct persistent `LIVE` or `HISTORICAL REPLAY` label | 100%; replay must also show `NOT LIVE SENSOR DATA` |
| Cross-display consistency | Canonical values/status/version matching among MQTT fixture, Streamlit and ESP32 after declared rounding | 100% for all scripted messages |

## Edge-AI evaluation extension

Research Architecture v2.1 adds deployment comparison between **SERVER / HOST
INFERENCE** and **EDGE / ON-DEVICE INFERENCE**. This remains an engineering
evidence stream distinct from scientific forecast evaluation.

For each candidate device/runtime/model representation, D3A-D4 must report:

- prediction fidelity versus host inference using checksummed identical input
  fixtures;
- inference latency, including warm and cold runs;
- model artefact size;
- peak or bounded RAM/memory requirement;
- startup/load time;
- CPU load where measurable;
- operation without network access;
- cached-input acceptance and rejection;
- transition from `ONLINE` to `OFFLINE EDGE` to `STALE`;
- reconnection behaviour and offline-to-online recovery; and
- power consumption only if practical.

The test record must include platform, processor, RAM, operating system or
firmware, runtime/library versions, numeric precision or quantisation, fixture
checksum, warm-up, repetitions and measurement method. Fidelity tolerances and
freshness thresholds must be declared before evaluation.

A deployment recommendation must present **accuracy versus complexity versus
deployability**. A small predictive improvement does not automatically justify
a larger, less stable or missing-modality-sensitive model. Conversely, exact
host/edge fidelity does not demonstrate forecast accuracy.

Latency measurement must use monotonic clocks within each measured path or a
documented clock-synchronisation method. Network conditions, broker host,
firmware version, Wi-Fi conditions, sample size and warm-up must be recorded.

## Required test scenarios

1. **Nominal five-region flow:** publish a full issue-time set and select every region.
2. **Duplicate QoS 1 delivery:** resend the same message and confirm idempotent display.
3. **Conflicting duplicate:** reuse a deduplication key with altered content and confirm rejection/quarantine.
4. **Broker/network interruption:** disconnect and restore Wi-Fi/broker access; verify stale/connection status and recovery.
5. **Out-of-order messages:** deliver an older issue time after a newer one and prevent display regression unless explicitly replaying a new session.
6. **Malformed payload:** omit required fields, mismatch topic and region, or supply invalid horizon timestamps.
7. **Historical boundary injection:** attempt to reveal a target observation before the replay clock allows it.
8. **Acceleration/pause/resume:** repeat at 5- and 10-second historical hours without event-order changes.
9. **Mode separation:** verify LIVE and HISTORICAL_REPLAY cannot be confused by reconnect, cache or retained-message behaviour.
10. **Cross-consumer comparison:** compare MQTT fixture, Streamlit and ESP32 values, labels, timestamps and versions.
11. **Host/edge fidelity:** run identical fixtures through host and candidate
    edge inference and compare unrounded predictions within the predeclared
    tolerance.
12. **Cached-input boundary:** test the last valid `OFFLINE EDGE` state and first
    invalid `STALE` state at the frozen freshness threshold.
13. **Offline-to-online recovery:** restore connectivity, validate provenance
    and prevent older cached or retained messages from replacing the newest
    eligible issue state.

## Evidence to retain

D4 should produce a versioned engineering test manifest, canonical fixture
checksums, broker/client configuration, ESP32 firmware identifier, test clock
method, raw delivery/latency logs, summary tables, screenshots or photographs,
failures and rerun results. These artefacts belong to the deployment track and
must not overwrite scientific experiment manifests or prediction results.

## Reporting language

Allowed: “All 100 controlled local messages were displayed with matching
payloads,” or “ESP32 p95 publish-to-display latency was 1.4 seconds under the
documented test conditions.”

Not allowed: “Reliable MQTT delivery proves the forecast is accurate,” “the
virtual nodes validate regional sensors,” or “the ESP32 is an NEA monitoring
station.”
