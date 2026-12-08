# Project Master Consolidation v1.0 Report

**Date:** 2026-09-04  
**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Task:** Consolidate current Markdown governance, frozen scientific evidence, archived Word/PPT narrative material, deployment planning and current Phase 5A status without changing models, data or experimental evidence.

## 1. Consolidation verdict

**PROJECT MASTER CONSOLIDATION v1.0 COMPLETE**

The project itself is scientifically more stable than the historical document set makes it appear. Most apparent contradictions are versioning/supersession problems rather than conflicting scientific evidence.

The consolidation therefore creates a formal authority hierarchy instead of rewriting historical artefacts.

## 2. Evidence reviewed

The compact master pack contained 44 current/frozen files:
- 8 root governance files;
- 5 current docs/architecture/terminology files;
- 21 phase/migration/weather reports;
- 10 machine-readable summary tables.

Additional archived narrative sources reviewed in the broader file library include:
- scope-clarified Proposal v0.2;
- IoT-integrated Proposal v4.0;
- IEEE report drafts v0.1/v0.1.1/v0.3;
- old 10-minute presentation;
- older broad air-quality/source-correlation materials;
- the June 2026 MSc Project module handbook.

The recovered `QandA.zip` was inspected directly. Its sole `QandA.docx` member is 0 bytes and contains no recoverable text.

## 3. New consolidation files

Created:
1. `PROJECT_MASTER_STATE.md`
2. `DOCUMENT_AUTHORITY_MATRIX.md`
3. `DOCUMENT_REGISTER.md`
4. `reports/project_master_consolidation_v1_0.md`

These are documentation-only outputs. They do not alter scientific evidence.

## 4. Main supersession map

### Project identity
Legacy:
- Singapore regional air-quality prediction;
- pollution-source correlation/identification;
- trend-classification framing.

Current:
- **Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**
- supervised time-series regression;
- future PM2.5 concentration at 1h/3h/6h;
- trend derived from continuous forecasts.

### Phase 2
Legacy:
- `phase2_chronological_v1` and its leakage/completion claims.

Current:
- `phase2_chronological_v2_horizon_purged`
- post-correction certification controls.

### Weather development evidence
Current:
- 2017–2024 weather only;
- Scenario B + `LATENCY_T_MINUS_2`;
- four conditionally approved weather variables;
- rainfall rejected as predictive input;
- `FG_WIND` retained as a small-gain development candidate/reference.

### Phase 4B bootstrap
Legacy:
- original pooled-across-folds resampling interpretation.

Current:
- Phase 4B-C fold-preserving correction.
- Corrected intervals remain below zero at 1h/3h/6h for both 24h and 168h blocks.

### Human-facing report status
Legacy:
- IEEE v0.3 status text saying Phase 4B-C is pending.

Current:
- Phase 4B-C is complete.
- The old report remains useful for technical narrative but cannot supply current status.

### Final-research roadmap
Legacy:
- Proposal v4.0 sequence: Phase 5A -> final holdout -> D1-D4.

Current:
- Phase 5A + Phase V0 data readiness;
- Phase 5B TCN/GRU;
- conditional Phase 5C Vision;
- Phase 5D deterministic orchestrator;
- optional Phase 5E GNN;
- Strategy Freeze;
- one-time Phase 6 sealed final evaluation.

### Deployment
Legacy:
- server inference plus a fixed ESP32 display architecture as the final form.

Current:
- D0 remains a valid baseline architecture;
- D3A edge-inference feasibility precedes hardware commitment;
- host and on-device inference become planned comparison modes;
- ESP32 may remain a display/lightweight endpoint.

## 5. Important scientific consolidation findings

### XGBoost is not obsolete
The advanced roadmap does not replace the completed classical evidence. Persistence, `FG0_PM25` and `FG_WIND` are now **Model A — Classical Leakage-Safe Reference**.

TCN, GRU or future multimodal models must beat or justify themselves against the same information boundaries and development protocol.

### Weather value is real but small
Phase 3.3B-2 and 3.3B-2A jointly support a small development-fold wind value that is not reproduced by availability controls alone. This is not a large operational gain and not causal evidence.

### Regional interpretation is asymmetric
- North: zero usable local wind in the Phase 4 outer-validation population.
- Central: primary wind coverage is high but collapses under the frozen uncertainty-exclusion sensitivity.
- South/East/West: much stronger observed-wind support.

Forecast availability and weather-supported interpretation must therefore remain separate concepts.

### Failure evidence is part of the contribution
Rapid rises, rare high-PM2.5 events and conditional uncertainty are weaknesses, not reasons to hide results. The final system should expose those conditions rather than presenting one average MAE as universal reliability.

### Vision has a coherent scientific origin
Vision/remote-sensing is not justified merely because a new course teaches it. Earlier project materials already identified transboundary haze/fire context as scientifically relevant but not safely integrated. Architecture v2.1 turns that unresolved extension into a formal `V0 PASS/FAIL` gate before any multimodal training.

### Edge AI is an extension of D0, not a project rename
On-device inference adds a deployment research question around compactness, latency, offline operation, stale-input handling and host/edge fidelity. It does not change the core PM2.5 regression task.

## 6. Phase 5A current-state correction

The architecture migration recorded Phase 5A as not started. The later Phase 5A-P0 report is now the more specific current status:

**Phase 5A-P0 COMPLETE — ACQUISITION BLOCKED**

Blockers:
1. missing record-level update provenance in the 2025–2026 real-time response;
2. missing Python 3.11/3.12 project environment;
3. old absolute raw paths in the frozen acquisition manifest;
4. insufficient disk headroom under the frozen reserve policy.

This is not a new failure of the research design. Earlier weather gate documents already recorded that official publication latency and a reproducible 2025–2026 route were unresolved.

## 7. Governance conflicts discovered

### `AGENTS.md` older RQs
The file still contains an older three-RQ core set while the v2.1 extension later points to the new architecture. The current forward-looking RQs should be taken from `RESEARCH_ARCHITECTURE.md`.

### `AGENTS.md` older deep-learning prohibition
An earlier section treats TCN/GNN etc. as stretch work until core acceptance. The later v2.1 extension plans TCN/GRU as Phase 5B under separate authorisation. This is a temporal supersession, not a scientific contradiction.

### Summative report length
`AGENTS.md` correctly labels exact assessment requirements as provisional. The June 2026 module handbook states the summative project report is up to 15,000 words plus artefact and compulsory viva. Any 2,500-word IEEE case report should be treated as a separate/interim artefact unless current Canvas instructions say otherwise.

These items should be cleaned up in a later documentation-only patch so future AI/Codex runs do not need to infer precedence.

## 8. Q&A recovery result

The archived Q&A file is empty:
- ZIP: `QandA.zip`
- Member: `QandA.docx`
- Size: 0 bytes

Therefore no claims in this consolidation are based on the Q&A filename or assumed contents. The earlier scope-clarified Proposal v0.2 and current identity/terminology documents already preserve the important supervisor-facing distinctions.

## 9. Preservation policy

Historical Word/PPT files should remain unchanged. Their role is provenance.

Do not delete or rewrite them merely to make terminology current.

Instead:
- mark them in `DOCUMENT_REGISTER.md`;
- use Tier-0 governance for current scope;
- use Tier-1 phase evidence for current science;
- create versioned successors for new Proposal/Report/PPT deliverables.

## 10. Recommended follow-up documentation patch

After placing these four files into the repository, a small Codex documentation-only task should:
- add links to `PROJECT_MASTER_STATE.md`, `DOCUMENT_AUTHORITY_MATRIX.md` and `DOCUMENT_REGISTER.md` from `AGENTS.md`/`README.md`;
- explicitly mark the older RQ section in `AGENTS.md` as superseded for forward work by Architecture v2.1;
- record Phase 5A-P0 as complete/acquisition-blocked in `PROGRESS.md`;
- avoid touching data, models, configs, manifests or frozen scientific reports.

Suggested commit:

`docs: consolidate project master state and document authority`

## 11. Scientific safety confirmation

This consolidation:
- did not train or refit any model;
- did not acquire weather or imagery;
- did not alter any raw/processed data;
- did not alter manifests, hashes or configurations;
- did not recompute SHAP;
- did not access or score final-holdout targets;
- did not reopen `FG_WIND` selection;
- did not change frozen scientific conclusions.

The final holdout remains **SEALED**.
