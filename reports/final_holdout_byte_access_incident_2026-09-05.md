# Final Holdout Byte-Level Access Incident Adjudication

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Adjudication date:** 2026-09-05 (Asia/Singapore)  
**Task type:** Documentation and governance only  
**Phase 6:** `NOT STARTED / NOT AUTHORISED`

## Executive adjudication

During the Runnable Forecast Vertical Slice provenance audit, a checksum
command mistakenly hashed the complete processed wide file bytewise. That
container includes a final-holdout suffix. This was a real procedural access
incident and permanently invalidates any absolute claim that the final holdout
has had zero byte-level access.

The established evidence does not show semantic inspection or scientific use
of final-holdout values. No holdout PM2.5 value was parsed or displayed, no
holdout prediction or metric was produced, no model or hyperparameter was
selected or tuned using holdout evidence, and no scientific conclusion was
changed from holdout evidence. The strict historical replay used
`validation_fold_06` in 2024 only.

The conservative adjudication is therefore:

- procedural zero-byte-access seal: **COMPROMISED**;
- semantic/value blindness: **PRESERVED on the established evidence**;
- scientific evaluation blindness: **PRESERVED on the established evidence**;
- Phase 6 final evaluation: **NOT STARTED / NOT AUTHORISED**.

**SCIENTIFIC FINAL-HOLDOUT BLINDNESS PRESERVED**

## Scope and evidence boundary

This adjudication relies only on the incident facts already established in the
Runnable Forecast Vertical Slice record and the current governance documents.
It does not read, hash, inspect, parse, score, copy, or otherwise access the
final holdout or any data file containing its values. It does not create or
inspect a replacement holdout and does not perform Phase 6.

No frozen scientific report, prediction, metric, model artefact, manifest,
checkpoint, or scientific result is changed by this adjudication.

## Access taxonomy

| Access layer | Definition | Incident finding | Consequence |
|---|---|---|---|
| Byte-level procedural access | A command reads bytes from a file or container, even without interpreting records or values | **Occurred.** The complete holdout-bearing processed container was read to calculate a checksum. | The project cannot claim zero byte access or an entirely untouched procedural seal. |
| Semantic/value inspection | A person or process parses, displays, queries, summarises, or otherwise exposes holdout records or values as data | **Not established.** No final-holdout PM2.5 record or value was parsed, displayed, or inspected semantically under the established evidence. | Value blindness remains preserved on the available record. |
| Scientific evaluation access | Holdout values affect predictions, metrics, model selection, hyperparameter tuning, or scientific conclusions | **Not established.** No holdout prediction or metric was produced, no model was selected, no hyperparameter was tuned, and no scientific conclusion was changed from holdout evidence. | Scientific final-holdout blindness remains preserved on the available record. |

This separation does not minimise the checksum incident. It records the
procedural breach accurately without representing a bytewise checksum as
value-level or scientific evaluation when the established evidence does not
support those stronger findings.

## Claims retired and claims retained

The following claims are retired for all future documentation:

- “The final holdout has had zero byte access.”
- “No command has ever read any file containing final-holdout bytes.”
- “The final holdout is untouched in every procedural sense.”
- Any unqualified use of `SEALED` that would imply those absolute claims.

The following narrower statement remains scientifically accurate on the
established evidence:

> The final holdout has not been semantically inspected, scored, used for model
> selection, used for hyperparameter tuning, or used in scientific evaluation.
> A recorded checksum incident read its containing file bytewise without
> parsing or displaying holdout values.

For current governance, the preferred status wording is:

> **Sealed for scientific evaluation with a recorded byte-level access
> incident.**

## Conservative final-evaluation status

Phase 6 remains `NOT STARTED / NOT AUTHORISED`. This adjudication does not
authorise final evaluation and does not alter the Strategy Freeze requirement.

Before any future Phase 6 execution, the Strategy Freeze record must:

1. acknowledge this incident and the retired zero-byte-access claim;
2. confirm that no later evidence changes the semantic or scientific-use
   findings;
3. restate the frozen model, feature, modality, routing, fallback, uncertainty,
   and deployment strategy without reference to holdout evidence; and
4. predeclare the one-time final-evaluation procedure and access controls.

On the present evidence, creating a replacement holdout is neither required nor
authorised. No replacement is created or inspected in this task.

## Mandatory prevention rule

Until final evaluation is separately authorised:

1. Audit, provenance, and checksum commands may operate only on
   development-only files or explicitly bounded development-only ranges that
   physically exclude every final-holdout byte.
2. Never calculate a whole-file checksum for a container whose contents include
   the sealed final-holdout suffix, even when the intended purpose concerns only
   development provenance.
3. Prefer existing frozen checksum records when they are sufficient. If a new
   checksum is necessary, first use or create an explicitly authorised
   development-only artefact whose boundary is independently known without
   opening the holdout-bearing container during the audit.
4. Command plans and scripts must name the development-only boundary and fail
   closed when a path can contain the holdout. A filename, extension, or stated
   intent alone is not proof of development-only scope.
5. Any future suspected access must stop the active task and be recorded before
   scientific work resumes.

These controls prohibit whole-container hashing and make the physical data
boundary, rather than operator intent, the acceptance criterion.

## Revisit and escalation condition

The verdict is based only on the established evidence. It must change to
`SCIENTIFIC FINAL-HOLDOUT BLINDNESS COMPROMISED` if later evidence shows that a
holdout value was semantically inspected, predicted, scored, used for model
selection or hyperparameter tuning, or allowed to change a scientific
conclusion.

Absent such evidence, the accurate final incident verdict remains:

**SCIENTIFIC FINAL-HOLDOUT BLINDNESS PRESERVED**
