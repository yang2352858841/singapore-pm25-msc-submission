# Phase 4B-C Leakage and Scope Audit

**Status: PASS**

- Frozen prediction rows: 194,400.
- Ordered Phase 4B population hash: `a1ab5d2f0e3ed63aac58501ab078c52de6a607d882884b9a57176f5763f79f18` (manifest and full artefact hash lineage verified).
- Ignored Phase 4B artefacts hash-verified: 41.
- Corrected bootstrap blocks are constructed and sampled within each outer fold; each fold's issue-time count is preserved per replicate.
- Fixed event is exactly `observed PM2.5 > 55 µg/m³`; no validation-derived classification threshold was selected.
- Average Precision uses continuous predicted PM2.5 as its ranking score.
- Training-relative P90/P95 thresholds remain outer-training-derived conditional diagnostics.
- No model was fitted or retuned; no feature definition changed; no SHAP calculation ran.
- No final-holdout path was loaded or evaluated.
- No 2025-2026 weather was acquired; no rainfall archive was rebuilt.
- PM2.5 SHA-256: `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.
- FG_WIND remains the frozen Scenario B / LATENCY_T_MINUS_2 candidate.
