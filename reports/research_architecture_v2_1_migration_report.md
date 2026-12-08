# Research Architecture v2.1 Migration Report

## Migration verdict

`DOCUMENTATION-ONLY MIGRATION COMPLETE — SCIENTIFIC EVIDENCE PRESERVED`

This report records the planning migration for **Short-Horizon Regional PM2.5
Concentration Forecasting in Singapore**. The migration introduces an advanced
development and Edge AI roadmap without changing the supervised time-series
regression target, horizons, regions, completed results or final-holdout state.

## Architecture changes

Research Architecture v2.1 defines four layers:

1. **Data and Evidence** — existing official PM2.5, weather and availability
   evidence, with visual/spatial data remaining candidates behind a formal gate.
2. **Forecasting Models** — Model A classical reference, Model B deep temporal,
   conditional Model C multimodal vision, and optional Model D graph extension.
3. **Availability-Aware Decision Layer** — deterministic, auditable routing and
   fallback rules planned for Phase 5D.
4. **Host and Edge Deployment** — separate server/host and edge/on-device modes,
   with `ONLINE`, `OFFLINE EDGE` and `STALE` operational states.

The architecture preserves XGBoost `FG0_PM25` and `FG_WIND` as the classical
leakage-safe reference. Future candidates must use matched information,
chronology, rows, horizons and regional reporting.

## New and revised phases

| Phase | Status | Purpose |
|---|---|---|
| Phase 5A | `NOT YET STARTED` | 2025-2026 weather acquisition and QC gate |
| Phase V0 | `NOT YET STARTED` | Visual/remote-sensing feasibility gate before any vision training |
| Phase 5B | `NOT YET STARTED` | Matched TCN and GRU temporal baselines |
| Phase 5C | `CONDITIONAL / NOT STARTED` | Vision/time-series multimodal forecasting only after `V0 PASS` |
| Phase 5D | `PLANNED` | Deterministic availability-aware forecast orchestrator |
| Phase 5E | `OPTIONAL` | Stretch spatiotemporal/GNN study |
| Strategy Freeze | Planned | Freeze models, modalities, routing, fallbacks, uncertainty and deployment candidate |
| Phase 6 | `SEALED` | One-time final evaluation of the complete frozen strategy |

The deployment roadmap now retains `D0 — IoT Architecture Freeze` as
`COMPLETE` and plans D1 Forecast Service + MQTT, D2 Historical Replay +
Streamlit, D3A Edge-Inference Feasibility, D3B On-Device Model Deployment, D3C
Physical Forecast Terminal and D4 Online / Offline End-to-End Evaluation.

## Research questions

1. How accurately can leakage-safe models forecast regional PM2.5
   concentrations 1, 3 and 6 hours ahead using only information available at
   forecast issue time?
2. Do learned temporal representations improve upon the engineered-feature
   XGBoost reference under matched information and validation constraints?
3. Does issue-time-valid remote-sensing or haze-context information provide
   incremental predictive value, particularly during rapid-rise and
   elevated-PM2.5 conditions?
4. Can an availability-aware decision policy reliably route forecasts across
   regions and missing-modality conditions while preserving leakage-safe
   information boundaries?

RQ3 is conditional on `V0 PASS`.

## Conditional components and stop rules

- **Vision:** V0 must end with `V0 PASS` or `V0 FAIL`. A failure cancels Phase
  5C for the MSc core and records vision as future work.
- **Deep learning:** if TCN/GRU lack stable development-fold benefit, XGBoost
  remains a final candidate.
- **Complexity:** prefer a simpler validated model when additional complexity
  lacks robust predictive or deployment benefit.
- **Time/scope:** cut optional GNN, then multimodal vision, then optional
  IoT/hardware extras. Do not cut scientific validation.

## Edge-AI and supervisor-feedback integration

The migration records the supervisor suggestion to investigate on-device
inference because candidate models may be compact. It creates a feasibility-first
track rather than committing to hardware. A Linux SBC/Raspberry Pi-class device
and, for sufficiently small models, a microcontroller-class device remain
candidates. ESP32 is not mandatory for inference and may remain a display or
lightweight endpoint.

Future edge evaluation must report host/edge prediction fidelity, latency,
model size, memory, startup, CPU load where available, network independence,
cache/stale handling, reconnection and offline-to-online recovery. Optional
power measurement may be added if practical. These measures do not replace
MAE, RMSE, persistence skill or final-holdout evaluation.

## Files created

- `RESEARCH_ARCHITECTURE.md`
- `reports/research_architecture_v2_1_migration_report.md`

## Files modified

- `AGENTS.md`
- `README.md`
- `DEPLOYMENT_SCOPE.md`
- `docs/iot_deployment_architecture.md`
- `docs/historical_replay_spec.md`
- `docs/iot_evaluation_plan.md`
- `PROGRESS.md`
- `DECISIONS.md`
- `KNOWN_LIMITATIONS.md`

No historical scientific report was rewritten for presentation consistency.

## Frozen evidence confirmation

- Phase 2, Phase 3/3.1, Phase 3.3B-1, Phase 3.3B-2, Phase 3.3B-2A, Phase 4,
  Phase 4B and Phase 4B-C remain completed historical development evidence.
- `FG0_PM25`, `FG_WIND`, Scenario B and `LATENCY_T_MINUS_2` retain their exact
  identifiers and meanings.
- Commit `ca199b7` remains in history as the D0 architecture freeze.
- No raw data, processed data, model, model result, experiment manifest,
  configuration hash or frozen metric was intentionally changed.
- The final holdout remains sealed and was not accessed.

## Validation record

Validation is limited to documentation integrity because this task authorises no
model or data execution.

- Protected-path audit: passed. No tracked or untracked change exists under
  `data/`, `models/`, `experiments/`, `configs/`, `src/`, `scripts/` or
  `tests/`. No existing report changed; the sole new `reports/` path is this
  required migration report.
- `git diff --check`: passed; Git emitted Windows line-ending notices only.
- `git status --short`: nine tracked documentation/planning files modified and
  two new documentation files untracked, exactly matching the declared scope.
- `git diff --stat`: nine tracked files, 319 insertions and 17 deletions before
  this report-validation update. The two untracked new documents are reported
  separately by status and are not included in Git's unstaged diff stat.
- Required-content audit: passed for the four layers, status register, four
  research questions, V0 verdicts, Phase 5B/5C/5D/5E, stop rules, D1-D4 roadmap,
  host/edge modes and `ONLINE`/`OFFLINE EDGE`/`STALE` states.
- `git cat-file -t ca199b7` returned `commit`; its subject remains
  `docs: freeze IoT deployment architecture`.
