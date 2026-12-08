# D1 MQTT Forecast Transport v0 Implementation

## Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore

**Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**

Date: 2026-09-05  
Scope: Deployment Track D1 — forecast-service output transport over MQTT  
Status: complete after a successful real localhost-broker round trip

## 1. Outcome

D1 now projects the existing canonical `forecast_result_v1` produced by the
strict historical replay runtime into five deterministic regional MQTT
messages. The publisher does not construct features, load a model, or perform
independent inference. Its only forecast-producing entry point calls the
existing runtime once and passes the resulting `ForecastResult` into the
transport layer.

The implemented path is:

```text
ForecastRequest
  -> existing Forecast Runtime
  -> ForecastResult
  -> regional payload projection
  -> MQTT Publisher
  -> external local MQTT Broker
  -> validating MQTT Subscriber
```

No broker is bundled, installed, started, stopped, or otherwise managed by the
repository. During the initial implementation validation, no MQTT command,
MQTT service, or listener on `localhost:1883` was available. That initial run
established the mocked/network-boundary contract and graceful broker-failure
behavior. The remaining deployment condition was subsequently closed by a real
publisher/subscriber round trip through a user-managed Mosquitto 2.1.2 Windows
service on the local host.

## 2. Preserved governance and scientific boundary

- MQTT is a transport projection of a completed `ForecastResult`; it is not a
  second forecasting pipeline.
- The executable publisher is limited to strict `validation_fold_06`
  development-period replay and the existing `FG0_PM25` model pack.
- The five nodes are deterministic **virtual regional deployment nodes**, not
  virtual sensors, physical sensors, or monitoring stations.
- `issue_time` and `information_cutoff` retain their scientific meanings.
  `published_at` is transport metadata and cannot change the forecast identity.
- The final holdout remains sealed for scientific evaluation with a recorded
  prior byte-level procedural access incident. D1 did not read, hash, parse,
  score, or otherwise access it.
- No training, refitting, model selection, hyperparameter tuning, weather
  acquisition, live ingestion, ThingsBoard, edge inference, TCN, GRU, or Vision
  work occurred.

## 3. Frozen transport decisions

| Property | D1 value | Enforcement |
|---|---|---|
| Client library | Eclipse Paho Python `2.1.0` | pinned in both dependency files |
| Protocol | MQTT `3.1.1` | publisher and subscriber client construction |
| Topics | `pm25/v0/forecast/<region>` | canonical region validation |
| Regions | `north`, `south`, `east`, `west`, `central` | exact five-message projection |
| QoS | `1` | configuration validation, publish and subscribe calls |
| Retain | `false` | fail-closed configuration and payload validation |
| Message schema | `pm25_forecast_message_v1` | producer and subscriber validation |
| Transport schema | `pm25_mqtt_transport_v0` | configuration and payload validation |
| Dedupe identity | `region + issue_time + model_version` | explicit key plus SHA-256 ID |

Paho uses callback API version 2 and the publisher waits for every QoS 1
publication to be acknowledged before reporting success. This follows the
[official Paho client API](https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html).
The pinned release is recorded on the
[official PyPI project page](https://pypi.org/project/paho-mqtt/).

## 4. Configuration and topics

`configs/mqtt_v0.json` defines the external broker endpoint, keepalive,
timeouts, schema versions, client IDs, base topic, QoS, and retain setting. The
loader rejects unsupported versions, invalid endpoints, wildcard base topics,
QoS other than 1, `retain=true`, missing client IDs, and non-positive timeouts.

The publisher emits exactly:

```text
pm25/v0/forecast/north
pm25/v0/forecast/south
pm25/v0/forecast/east
pm25/v0/forecast/west
pm25/v0/forecast/central
```

The debug subscriber subscribes to `pm25/v0/forecast/+` and validates that the
received topic agrees with the payload region.

## 5. Regional payload contract

Each JSON message carries:

- schema and message type;
- deterministic `message_id` and readable `dedupe_key`;
- source `forecast_result_id`;
- replay mode and virtual-node type;
- region and region label;
- scientific `issue_time` and `information_cutoff`;
- model family, model version, model pack, and replay fold;
- latest `t-1` official historical PM2.5 observation;
- project-model forecasts at 1h, 3h, and 6h with target times;
- presentation-only derived trend;
- regional and complete-result statuses;
- warnings and unchanged forecast provenance;
- separate transport `published_at`, topic, QoS, and retain metadata.

The current observation is explicitly labelled
`OFFICIAL_HISTORICAL_OBSERVATION`; forecast values are explicitly labelled
`PROJECT_MODEL_FORECAST`. The subscriber rejects malformed JSON, invalid UTF-8,
missing horizons, region/topic mismatches, tampered identities, incorrect
Scenario B time alignment, non-finite values, invalid provenance, and an
unsuccessful source result.

## 6. Deterministic identity

The readable dedupe key is:

```text
<region>|<issue_time ISO-8601>|<model_version>
```

The message ID is:

```text
sha256:<SHA-256 of the UTF-8 dedupe key>
```

Republishing the same regional forecast produces the same `message_id` even
when `published_at` changes. This supports consumer-side idempotency under MQTT
QoS 1's at-least-once delivery. Durable dedupe storage, conflicting-message
quarantine, out-of-order policy, and reconnection/recovery evaluation remain
D4 concerns.

## 7. Entry points

Publisher:

```powershell
.\.venv\Scripts\python.exe scripts\publish_historical_forecast.py `
  --issue-time "2024-10-15T14:00:00+08:00"
```

Debug subscriber:

```powershell
.\.venv\Scripts\python.exe scripts\subscribe_forecasts.py --max-messages 5
```

Both use `configs/mqtt_v0.json` by default and accept `--config` for an
alternative repository/user-managed endpoint configuration. The publisher also
accepts `--model-pack`, which remains subject to the existing strict-replay
provenance validation.

## 8. External-broker smoke-test closure

1. Start a user-managed MQTT 3.1.1-compatible broker listening on
   `localhost:1883`; for example, launch an already installed Mosquitto broker
   in a separate terminal with `mosquitto -v`.
2. In terminal 2, run the subscriber command above. It should report
   `pm25/v0/forecast/+` and wait for five valid messages.
3. In terminal 3, run the publisher command above.
4. Confirm the publisher reports five acknowledged regional publications and
   the subscriber prints five matching region/issue-time/message-ID summaries,
   then exits with `SUBSCRIBER COMPLETE: 5 valid message(s)`.
5. Repeat the publisher command if desired and confirm each region's message ID
   is unchanged while its `published_at` value is later.

During initial implementation validation, broker discovery returned:

```text
MOSQUITTO_COMMAND: NOT FOUND
MQTT_PORT_1883_LISTENER: NOT FOUND
MQTT_SERVICE: NOT FOUND
```

Running the real publisher at `2024-10-15T14:00:00+08:00` reached the broker
boundary and exited with the intended actionable error that no connection could
be made and an external local broker must be started. This confirms graceful
failure but was not a publish/subscribe round trip.

The later real-broker smoke test closed that remaining condition with the
following established evidence:

- Mosquitto 2.1.2 ran as a Windows service and accepted local connections on
  `localhost`, `127.0.0.1`, and `::1` at port `1883`.
- The publisher used MQTT QoS 1 with `retain=false` and successfully published
  one message to each of the five regional topics listed in Section 4.
- The validating subscriber received and accepted all five regional messages.
- Every regional payload was for issue time
  `2024-10-15T14:00:00+08:00`, and its forecast values matched the previously
  verified strict-replay CLI and Streamlit outputs for that issue time.
- The subscriber terminated successfully with
  `SUBSCRIBER COMPLETE: 5 valid message(s)`.
- The smoke test did not access or score final-holdout data. It exercised only
  the established development-period strict-replay transport path.

This is a real localhost broker round trip, not mocked transport evidence. It
confirms broker interoperability and end-to-end delivery/validation for the
frozen D1 MQTT v0 contract. It does not add forecasting-accuracy evidence or
change any scientific result.

## 9. Tests and verification

The focused D1 suite contains 15 tests covering configuration, five topics,
five-region/three-horizon projection, exact forecast values, provenance,
deterministic identity, publication-time separation, serialization, subscriber
parsing, malformed/tampered messages, incomplete results, QoS 1 acknowledgement,
publish failure, broker unavailability, subscriber operation, and the absence
of a second inference path.

Focused pre-documentation validation:

```text
python -m ruff check <D1 files>: passed
python -m pytest -q tests/test_mqtt_transport.py: 15 passed
```

The repository-wide final commands and their results are recorded in
`PROGRESS.md` after execution.

Real-broker validation:

```text
Broker: Mosquitto 2.1.2 Windows service
Endpoint: localhost / 127.0.0.1 / ::1, port 1883
Delivery: QoS 1, retain=false
Published topics: 5 regional topics
Validated subscriber messages: 5
Payload comparison: matched verified CLI / Streamlit strict replay
Subscriber result: SUBSCRIBER COMPLETE: 5 valid message(s)
```

## 10. Readiness and remaining work

The regional schema is suitable as the input contract for a later, separately
authorised ThingsBoard adapter because it already exposes stable topics,
timestamps, values, status, provenance, and message identity. No ThingsBoard
code or telemetry mapping exists yet.

The same schema is suitable as the network input contract for a later edge
display or fidelity study. It does not establish Raspberry Pi/ESP32 feasibility,
on-device inference, caching, offline freshness, resource budgets, or recovery
behavior. Those remain D3A-D4 work under separate authorisation.

## Verdict

**D1 MQTT FORECAST TRANSPORT COMPLETE**

The implementation, mocked/network-boundary checks, graceful unavailable-broker
behavior, and successful real Mosquitto 2.1.2 localhost publish/subscribe round
trip are complete. All five QoS 1, non-retained regional messages were received
and validated, and their payload values matched the verified CLI and Streamlit
strict-replay outputs.
