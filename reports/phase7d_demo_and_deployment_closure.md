# Phase 7D Demo and Deployment Closure

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Date:** 2026-09-19 (Asia/Singapore)  
**Verdict:** `PHASE 7D DEMO SYSTEM READY`

## 1. Closure boundary

Phase 7D closes the local engineering/demo path only. It performed no training,
refit, rescore, tuning, model selection, weather integration, deployment-model
change or scientific result mutation. The current identities remain:

| Role | Frozen identity |
|---|---|
| Scientific evaluation | `phase6a_fg0_pm25_final_evaluation_v1` |
| Live operational model | `fg0_pm25_deployment_refit_v1` |
| Historical replay model | `strict_replay_fg0_fold06_model_pack_v1` |

## 2. Final dashboard modes

- `LIVE / CURRENT` calls the existing official-source runtime and deployment
  pack. It shows official observations separately from point forecasts,
  provenance, freshness and both operational/scientific identities.
- `HISTORICAL REPLAY` remains development-fold replay and is persistently
  labelled `NOT LIVE SENSOR DATA`.
- The modes share the canonical `ForecastResult` boundary but do not share
  fitted model artefacts or evidence roles.

The checked-in Streamlit configuration binds locally to `127.0.0.1:8501`, and
the exact launch command is recorded in `docs/DEMO_RUNBOOK.md`.

## 3. MQTT closure

The original `pm25_forecast_message_v1` / `pm25_mqtt_transport_v0` historical
contract is preserved. Phase 7D adds the versioned successor
`pm25_forecast_message_v2` / `pm25_mqtt_transport_v1` on
`pm25/v1/forecast/<region>`.

The successor supports `LIVE` and `HISTORICAL_REPLAY`, while retaining MQTT
3.1.1, QoS 1 and `retain=false`. Every regional message contains:

- mode, region, issue time and information cutoff;
- official current/historical observation and source timestamp;
- 1h, 3h and 6h project forecasts;
- trend and presentation-caution cue;
- source, retrieval and freshness context;
- operational/scientific/replay model roles as applicable; and
- full canonical forecast provenance.

The subscriber validates mode/topic/region/time/value/model/provenance
consistency. In-session identical QoS 1 duplicates are ignored by message ID;
conflicting duplicates are rejected visibly.

## 4. Real local broker evidence

Mosquitto was already running as a Windows service on `localhost:1883`. The
controlled live smoke produced:

- five unique regional messages and ten acknowledged publications after an
  intentional duplicate publication;
- ten valid broker deliveries, exactly two per deterministic message ID;
- exact equality with the runtime-derived MQTT projection;
- `fg0_pm25_deployment_refit_v1`, issue time
  `2026-09-19T11:00:00+08:00`, five regions and 1h/3h/6h horizons;
- QoS acknowledgement, duplicate identity and payload comparison: all `PASS`.

Machine evidence is
`reports/tables/phase7d_mqtt_live_smoke.json`. The measured controlled
round-trip was approximately 16 ms on this host; it is engineering smoke only,
not a forecast-accuracy result or general latency guarantee.

## 5. Presentation-caution policy

The policy is deterministic and display-only:

- trend: existing `RISING`, `STABLE` or `FALLING` rule;
- elevated forecast cue: any point forecast strictly above 55 µg/m³;
- rapid-rise cue: `UNAVAILABLE_NO_FROZEN_OPERATIONAL_THRESHOLD`;
- confidence cue: `UNAVAILABLE_POINT_FORECAST_ONLY`;
- caution: active only for an elevated forecast cue or stale input.

This does not create an alert, warning, health, medical, safe/unsafe or causal
claim. It does not transfer Phase 4 weather uncertainty into the FG0 live path.

## 6. Visual and failure-state QA

Actual local browser QA passed after launch:

- canonical title and all three canonical title/subtitle lines rendered;
- historical replay rendered five complete regions, three horizons, the
  `NOT LIVE SENSOR DATA` label and non-warning cue text;
- live/current rendered source observation/retrieval/age/freshness,
  five official observations, 15 project forecasts and visible elevated cues
  where the strict 55 comparison applied;
- official observations and project forecasts remained visually distinct;
- no application exception was visible in either successful mode.

The automated Streamlit failure-state test also confirmed that a live timeout
shows a friendly diagnostic and no region cards. Machine-readable visual QA is
`reports/tables/phase7d_visual_qa.json`.

## 7. Reproducible demonstration

`docs/DEMO_RUNBOOK.md` freezes a 3–5 minute sequence covering project boundary,
replay, live/current, provenance, MQTT and limitations. It includes a
deterministic replay fallback when the official API is unavailable and never
labels fallback output as live.

## 8. Optional public showcase assessment

Status: `CONDITIONALLY READY FOR A FUTURE ON-DEMAND HOST; NOT DEPLOYED`.

Positive evidence:

- the app, compact operational pack and dependencies are in the repository;
- no API secret is required for the tested public source route;
- failure states are clean and source provenance is explicit.

Remaining conditions:

- no existing hosting workflow or host-specific smoke exists;
- the official source rate limit and egress behavior must be checked on the
  chosen host;
- optional `DATA_GOV_SG_API_KEY` must use host secret storage;
- the host must include the operational pack but need not expose the immutable
  scientific release directory; and
- the showcase must remain on-demand and make no 24/7 or production claim.

Because no existing low-risk reversible publish workflow was present, Phase 7D
did not deploy a public site.

## 9. Hardware disposition

No hardware was purchased or made mandatory. Prior D3A evidence remains the
feasibility basis for possible Raspberry-Pi-class inference. ESP32 remains an
optional display/lightweight endpoint. Neither blocks the dissertation, video
or local demo.

## 10. Validation

- 99 focused Phase 7A/7B/7C, replay, MQTT and final-release-protection tests
  passed in 7.76 seconds;
- scoped and repository Ruff checks passed;
- Python compilation passed for `src`, `scripts`, `tests` and
  `streamlit_app.py`;
- the real official-source live MQTT smoke passed through Mosquitto;
- Streamlit launched from the exact runbook command and listened only on
  `127.0.0.1:8501`;
- `git diff --check` passed with line-ending notices only;
- no scientific evaluator, training or refit command ran.

## 11. Public-facing readiness

The local dashboard, live/current mode, historical replay, MQTT transport,
provenance labelling, deterministic display cues and demo runbook are ready for
the dissertation/video demonstration. Optional public hosting and optional
hardware remain separate future deployment choices.

`PHASE 7D DEMO SYSTEM READY`
