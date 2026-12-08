# Phase 8A.1 Research-Question Traceability Audit

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Audit date:** 2026-09-19 (Asia/Singapore)  
**Scope:** Dissertation traceability and document correction only  

## 1. Verdict

The v0.8 working dissertation had research-question drift. Its Section II table
used the four forward-looking questions from Research Architecture v2.1 as if
they were the final dissertation research questions. The current registered
project proposal instead contains two scientific research questions: forecast
accuracy and the incremental value of availability-aware wind. The architecture
migration is explicitly a planning-only extension for forward research; no
repository record states that it formally replaced the proposal's dissertation
RQ numbering. Version v0.7's six-question table was likewise a report-level
expansion rather than a documented proposal amendment.

Version v0.8 has therefore been corrected to restore the two proposal questions,
classify the weather question as partially answered, and retain TCN/GRU, Phase
V0 and Phase 7 as supporting comparison, future feasibility gate and engineering
evidence rather than newly numbered scientific RQs.

## 2. Authority and proposal lineage

The repository does not contain a separate signed approval sheet or supervisor
record that amends the research questions. For this audit, the proposal file
registered in `DOCUMENT_REGISTER.md` as the current proposal narrative is the
proposal baseline named in the task. It identifies itself as the IoT-integrated
A5 academic draft v4.0 and a supervisor-discussion version.

| Stage | Exact RQ structure | Governance interpretation |
|---|---|---|
| Final-reviewed v3 / identity-aligned v3.1 proposal, 9 July 2026 | RQ1: "Does a leakage-safe multi-source feature set improve 1-, 3- and 6-hour regional PM2.5 forecasts over persistence and seasonal-naive baselines?" RQ2: "How does forecast skill vary across horizons, regions, seasons and elevated-PM2.5 periods?" RQ3: "Do meteorological features and cross-region PM2.5 lags add measurable value beyond own-region temporal history?" RQ4: "Are the main SHAP feature rankings and feature-group effects sufficiently stable across rolling folds, regions and seasons to support cautious model interpretation?" RQ5: "Can predicted PM2.5 bands and uncertainty be communicated through an informational dashboard without implying official forecast status, medical authority or causal source apportionment?" | Historical proposal structure. Version v3.1 states that it is an identity-migrated successor with unchanged scientific content. |
| Registered IoT-integrated proposal v4.0 | RQ1: "How accurately can regional PM2.5 concentrations in Singapore be forecast 1, 3 and 6 hours ahead using only information available at forecast issue time?" RQ2: "Does availability-aware wind information provide incremental predictive value beyond the PM2.5-history forecasting backbone?" | Current proposal baseline for this audit. It adds a secondary engineering question and explicitly states that the IoT addition does not change the research question. |
| Research Architecture v2.1, 4 September 2026 | Four forward-looking questions covering leakage-safe accuracy, learned temporal representations, conditional remote-sensing/haze context and availability-aware routing. | A formally documented planning extension for future research, but not an explicit amendment of the proposal's dissertation RQs. The adoption decision calls it planning-only; current governance calls the questions forward-looking. |
| Report v0.7 | Six report questions covering model performance, variation, wind value, SHAP, uncertainty and learned temporal models. | Report-level expansion. No proposal-amendment or supervisor-approval record was found for this renumbering. |
| Report v0.8 before Phase 8A.1 | The four Architecture v2.1 forward-looking questions were presented as final dissertation RQs. | Drift: a future-planning set was used as the final dissertation answer table. |

## 3. Authoritative dissertation RQ traceability

| ID | Exact proposal wording | Source | Formally amended? | Evidence used | Final status | Dissertation answer location |
|---|---|---|---|---|---|---|
| RQ1 | How accurately can regional PM2.5 concentrations in Singapore be forecast 1, 3 and 6 hours ahead using only information available at forecast issue time? | `paper/Singapore_PM25_Short_Horizon_Project_Proposal.docx`, Section 4 | No formal dissertation-level amendment found | Phase 3.1 matched information-set evidence; frozen Phase 6A protocol; one-time Phase 6 release and Phase 6C validation; regional and failure summaries | **ANSWERED** | Section II RQ table; Section VI-A and VI-H; Section VIII; Section XII |
| RQ2 | Does availability-aware wind information provide incremental predictive value beyond the PM2.5-history forecasting backbone? | `paper/Singapore_PM25_Short_Horizon_Project_Proposal.docx`, Section 4 | No formal dissertation-level amendment found | Phase 3.3B-2 matched development comparison; Phase 3.3B-2A wind-control diagnostic; Phase 4 interpretation; Phase 6A provenance decision | **PARTIALLY ANSWERED** | Section II RQ table; Section VI-B and VI-C; Section VIII; Section X |

RQ1 is answered by the one-time final evaluation: frozen `FG0_PM25` improves on
matched persistence at all three horizons and in all five regions, with the
reported error and rare-event limitations retained.

RQ2 is only partially answered. Development evidence shows a small, repeatable
incremental wind gain beyond `FG0_PM25` and availability controls. Final-period
weather update provenance remained unresolved, so the one-time final scientific
evaluation correctly used PM2.5-only `FG0_PM25`. There is no final-period
weather validation and no basis for describing the weather question as wholly
unanswered.

## 4. Supporting work that is not a proposal RQ

### TCN and GRU

TCN and GRU are a completed matched modelling comparison. Both beat persistence
but underperform `FG0_PM25` at every horizon and fail the frozen replacement
rule. This is valid supporting model-selection evidence. It was never formally
promoted to a proposal research question, so v0.8 now describes it as a
supporting comparison rather than RQ2.

### Phase V0

`V0` means **Phase V0 - Visual / Remote-Sensing Context Feasibility Gate**. It
tests archive availability, temporal and spatial coverage, issue-time validity,
cloud contamination, licensing, provenance, storage and preprocessing cost
before any visual model can be authorised. It was not executed. Its associated
remote-sensing question belongs to the forward Architecture v2.1 plan and is
not one of the proposal's dissertation RQs.

### Phase 7 engineering

The proposal includes a secondary engineering question asking whether evaluated
forecasts can be transported and consumed through an IoT-enabled proof of
concept while preserving provenance, issue-time integrity and clear live versus
historical-replay labelling. Phase 7A-7D answers that engineering question for
the completed localhost demonstration. It does not become a scientific RQ and
does not create new forecast-accuracy evidence.

## 5. Corrections applied to v0.8

Only research-question traceability wording was changed:

1. Replaced the four-row Architecture v2.1 RQ table with the two exact proposal
   RQs.
2. Classified RQ1 as `ANSWERED` and RQ2 as `PARTIALLY ANSWERED`.
3. Added the development-only and unresolved-final-period qualification to the
   RQ2 answer without changing any scientific value.
4. Clarified in the scope and discussion that TCN/GRU is supporting comparison
   evidence, Phase V0 is an unexecuted future feasibility gate, and Phase 7
   answers a secondary engineering question rather than a new scientific RQ.
5. Added the same engineering-question boundary to the conclusion.

The abstract required no change: it reports the scientific result, negative
neural comparison and operational separation without numbering them as RQs.
All scientific metrics, model identities, feature contracts, released results,
Phase 7 evidence, limitations and non-claims were preserved.

## 6. Validation

- RQ wording consistency: passed for the proposal and corrected v0.8 table.
- RQ numbering consistency: passed; v0.8 contains proposal RQ1 and RQ2 only.
- Weather representation: passed; development wind evidence is positive but
  small, final-period weather provenance is unresolved, and no final-period
  weather validation is implied.
- TCN/GRU classification: passed as supporting comparison rather than proposal
  RQ.
- V0 classification: passed as the unexecuted visual feasibility gate rather
  than an authoritative dissertation RQ.
- Phase 7 boundary: passed as engineering evidence, separate from scientific
  model evaluation.
- Report/reference consistency: passed; all in-text numbered citations resolve
  to the 14-entry reference list, and the frozen scientific identities and
  reported value sentinels remain present.
- DOCX package integrity: passed; the package opens cleanly, contains no
  comments or tracked revisions, and the corrected document renders to 14
  pages.
- Visual render: passed; all 14 rendered pages were inspected, including the
  corrected RQ table and the affected scope, discussion and conclusion pages.
- Git checks: passed; `git diff --check` reported no whitespace errors, and
  `git status --short` plus `git diff --stat` were recorded without staging,
  committing or pushing.

## 7. Commit readiness

The corrected v0.8 RQ structure is aligned to the current registered proposal,
the weather evidence is represented accurately, and no scientific or
operational result has been altered. Version v0.8 is safe to commit as the
dissertation working draft once the user chooses to commit the intended file
set; this audit did not stage, commit or push anything.

V0.8 RQ TRACEABILITY CORRECTED
