# Historical Replay Specification

## Purpose and boundary

Historical replay supports a reproducible deployment demonstration for
**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**. It
replays official development-period observations and already authorised frozen
forecast outputs through the proposed IoT transport. It is not live sensing,
model retraining, a new scientific experiment or a substitute for final-holdout
evaluation.

Only development-period data already authorised for analysis may enter a replay
bundle. The completed final-evaluation period is prohibited from replay; its
one-time scientific access does not make it development or demonstration data.
D0 defines this behaviour but does not build or execute the replay.

## Required visible label

Every replay consumer, including Streamlit, MQTT telemetry views and the PM2.5
Forecast IoT Terminal, must display:

> **MODE: HISTORICAL REPLAY — NOT LIVE SENSOR DATA**

The label must remain visible throughout replay and after pause, reconnection or
completion. Historical timestamps must not be replaced with the wall-clock time.

## Authorised replay bundle

A future replay bundle must be generated from an explicit development-period
allow-list and record:

- replay-bundle version and checksum;
- source dataset identifiers and checksums;
- earliest and latest authorised timestamps;
- an explicit assertion that the completed final-evaluation period is excluded;
- frozen feature, split and model versions used by the source forecasts;
- time zone and timestamp format;
- region and horizon coverage; and
- creator, creation timestamp and code commit where available.

Replay assembly must fail closed if a row falls outside the allow-listed
development interval, overlaps the final-evaluation boundary, lacks lineage, or
cannot satisfy issue-time availability checks. The final holdout must not be
opened merely to compare values; exclusion must use already recorded split
boundaries/manifests.

## Replay clock and information boundary

The replay engine owns a monotonic simulated clock in Asia/Singapore time. At
replay issue time `t`, the system may expose only observations and derived
features that would have been available at or before `t` under the frozen
forecast-origin and latency convention. Forecasts issued at `t` may show target
times `t+1h`, `t+3h` and `t+6h`, but future truth must stay hidden.

For example, at replay issue time 12:00:

- eligible historical observations through the frozen issue-time cutoff may be shown;
- project forecasts targeting 13:00, 15:00 and 18:00 may be shown; and
- the true 13:00 PM2.5 observation must not appear until the simulated clock reaches 13:00 and its recorded availability rule permits display.

This rule applies to OLED pages, Streamlit charts, tooltips, tables, cached API
responses, MQTT payloads, telemetry history and logs visible to a demonstrator.
Preloading a replay file in memory is permitted only if application interfaces
cannot reveal future rows.

## Event ordering

For each simulated timestamp, the future implementation should process events
deterministically:

1. advance the replay clock;
2. release only observations eligible at the new simulated time;
3. establish the frozen issue-time information set;
4. retrieve or produce the corresponding frozen forecast message without retraining;
5. publish one canonical message per region;
6. update Streamlit and the selected ESP32 region from that same message; and
7. record transport telemetry separately from observation/forecast content.

If a source observation is missing or stale, the replay must reproduce that
state and its missingness/status flag. It must not interpolate, borrow a future
value or silently replace a historical value for presentation convenience.

## Acceleration and controls

Recommended demonstration rates are:

- 1 historical hour = 10 seconds for a readable default; or
- 1 historical hour = 5 seconds for a shorter demonstration.

Pause/resume and region switching must not change simulated time or reorder
events. A restart must either begin a new replay session or resume from a
persisted, unambiguous cursor. Changing speed affects wall-clock scheduling only;
it must not change payload content, order or historical timestamps.

## Replay message requirements

Replay uses the canonical regional payload in
`docs/iot_deployment_architecture.md` with:

- `mode = HISTORICAL_REPLAY`;
- `data_source = NEA` for the underlying official observations;
- `deployment_node_type = VIRTUAL_REGIONAL_NODE`;
- original historical `issue_time`, observation time and target times;
- the frozen `model_version`; and
- a deterministic `message_id`/deduplication key.

The transport timestamp may record when the replay message was published, but it
must be distinct from the historical issue time.

## Temporal-integrity validation

### Edge and cached-state simulation

Future D2/D4 replay may exercise edge behaviour without representing replay as
live sensing. A scripted network interruption may transition a consumer from
`ONLINE` to `OFFLINE EDGE` only while its cached issue-time-valid input remains
inside the frozen freshness limit. Once that limit is exceeded, the consumer
must transition to `STALE`, warn visibly and stop presenting outputs as fresh
live forecasts.

Replay must record the simulated network state separately from historical issue
time, source availability and model mode. Reconnection must not skip event-order
checks, reveal future observations or replace a newer valid issue state with an
older retained message. Offline edge tests may generate only the supported
1h/3h/6h outputs from the cached state; they may not recursively extend the
forecast timeline.

D2/D4 tests must deliberately attempt to inject or display a future observation
and confirm rejection. At minimum, validate:

- no displayed observation has an eligible-availability time after the replay clock;
- each target time equals issue time plus its declared horizon;
- the three forecast horizons share the intended regional issue time;
- event order is stable at both acceleration rates;
- pause, resume and reconnect do not release future truth;
- duplicate MQTT delivery does not duplicate a displayed forecast;
- all consumers show the same values and model version; and
- the replay label never changes to LIVE because of connection state.

Replay integrity evaluates the deployment mechanism only. Replayed forecast
errors must not be reported as new evaluation evidence, and replay must never be
run against the completed final-evaluation period.
