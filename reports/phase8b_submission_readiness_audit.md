# Phase 8B Submission Readiness and Dissertation Gap Audit

**Project:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore  
**Subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features  
**Audit date:** 2026-09-23 (Asia/Singapore)  
**Dissertation audited:** `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.8_A5.docx`  
**Scope:** Read, audit and planning only. The dissertation, models, scientific results and frozen artefacts were not modified.

## 1. Verdict

Version v0.8 is scientifically accurate, visually coherent and well below the confirmed 15,000-word ceiling. It correctly preserves the two authoritative dissertation research questions, the immutable one-time final evaluation, the development-only weather result and the separation among scientific, live and replay model identities.

It is not yet submission-ready. The strongest parts are the leakage-safe scientific method, exact final-result reporting, failure analysis, limitations and separation of scientific from operational evidence. The principal blockers are academic-report gaps rather than missing experiments: the literature review is materially too small for an MSc dissertation; legal, social, ethical and professional issues are dispersed and incomplete; submission front matter still contains placeholders and internal draft scaffolding; the contribution/originality claim is not situated against a sufficient literature base; and the table/citation apparatus is not yet final-publication quality.

**v0.9 editorial revision may begin:** **YES.** It should remain documentation-only and must not reopen modelling, tuning, scoring or holdout access.  
**v1.0 may be declared submission-ready now:** **NO.**

## 2. Audit basis and method

### 2.1 Authoritative inputs

- `AGENTS.md` and the current governance/evidence chain in its mandatory order.
- `PROJECT_IDENTITY.md`, `PROJECT_MASTER_STATE.md`, `RESEARCH_ARCHITECTURE.md`, `DOCUMENT_AUTHORITY_MATRIX.md`, `DOCUMENT_REGISTER.md`, `DECISIONS.md`, `KNOWN_LIMITATIONS.md`, `PROGRESS.md` and `DEPLOYMENT_SCOPE.md`.
- `reports/phase8a1_research_question_traceability_audit.md`.
- `reports/phase6c_final_holdout_evaluation_summary.md` and the released machine-readable evidence under `reports/final/phase6a_fg0_pm25_final_evaluation_v1/`.
- Phase 3.3B-2/3.3B-2A, Phase 5B closure and Phase 7D evidence for weather, neural-model and engineering claims.
- Local external governance: `MSc Project-CS7P01SR-Module Handbook (JUNE 2026 TERM)_translated.pdf`, SHA-256 `928ec63bd4debb22d622ba846f72ae260c310d5ab3d72648eee523c65597c681`.
- Dissertation v0.8 SHA-256 `d13f60561953a8d8d74f7794aed864b5dc7135f3955883380d91450df2d40981`.

The handbook confirms 100% coursework, a written report of up to 15,000 words, an assessed artefact, a compulsory viva, Canvas submission of the report and software/code, an approximately 30-minute viva and an approximately 10-12-minute student presentation. Its criteria emphasise problem definition, literature, methodological justification, conceptual understanding, design/development/testing/evaluation, legal/social/ethical/professional issues, depth, critical analysis, originality, risk/result evaluation, report quality and correct referencing. No grade is estimated in this audit.

### 2.2 DOCX inspection

- The DOCX ZIP package passed an integrity test: 37 package members, `word/document.xml` present, no corrupt member.
- The package contains no comments and no actual `w:ins` or `w:del` tracked revisions.
- Microsoft Word opened the source read-only and exported a temporary PDF. All 14 A5 pages were inspected at full resolution.
- No clipping, overlap, missing glyph, broken image or unreadable table was found.
- The document contains 208 paragraphs, 24 tables, 16 inline shapes and one section.
- Word's built-in word count returned 7,690 words. The reproducible token method below returned 7,708.

### 2.3 Reproducible word-count method

The DOCX was parsed in document order with `python-docx`. Paragraph text and each table cell were normalised by collapsing whitespace. Approximate words were counted with the Unicode-aware regular expression:

```text
\b[\w]+(?:[.'/-][\w]+)*\b
```

The block boundaries were:

- abstract: the paragraph beginning `Abstract.`;
- main body: `I. INTRODUCTION` through the end of `XII. CONCLUSION`;
- references: `REFERENCES` through entry `[14]`;
- appendices: `APPENDIX A` onward;
- figure captions: paragraphs beginning `Fig. <number>.`;
- table text: cell text counted separately from surrounding paragraphs.

Repeated header/footer text was not multiplied by page count. The unique header contains 11 words and the footer contains the page-number field; neither is material to the result. Because the handbook does not specify exclusions, the conservative result includes front matter, abstract, main-body prose, table cells, captions, references and appendices.

## 3. Word-count audit

| Component | Approximate words | Treatment |
|---|---:|---|
| Front matter, including the title-page status table | 191 | Included in conservative total |
| Abstract | 197 | Separately reported; included in conservative total |
| Main narrative prose and headings | 4,905 | Main text excluding table cells and figure captions |
| Main-body table cells | 1,279 | Separately reported; included in main-body estimate |
| Figure captions | 129 | Separately reported; included in main-body estimate |
| References | 213 | Included in conservative total because no exclusion is confirmed |
| Appendices, including 544 words in appendix tables | 794 | Included in conservative total because no exclusion is confirmed |
| **A. Conservative total** | **7,708** | All visible body content categories above |
| **B. Main-body estimate** | **6,313** | Introduction through conclusion, including main-body tables and captions |
| Narrative-only cross-check | 4,905 | Main-body prose/headings only |
| Microsoft Word built-in count | 7,690 | Independent application-level cross-check |

The 18-word difference between the two whole-document counts is attributable to tokenisation rules. On the most conservative available interpretation, v0.8 is approximately **7,300 words below** the confirmed 15,000-word limit. Word count is not a blocker. This headroom should be used selectively for literature synthesis, methodology justification, testing and LSEP rather than for additional experiments or engineering detail.

## 4. Handbook assessment-criterion audit

| Criterion | Classification | Evidence and gap |
|---|---|---|
| Problem definition and motivation | PASS | The introduction defines short-horizon regional PM2.5 forecasting, issue-time availability and public-communication boundaries. Motivation would benefit from broader literature, but the project problem is clear. |
| Aims and objectives | PASS | Section II states a bounded design, implementation and evaluation aim and preserves the five regions and 1 h, 3 h and 6 h horizons. |
| Authoritative research questions | PASS | Only the two proposal-traceable scientific RQs remain. RQ1 is answered; RQ2 is partially answered. |
| Literature review depth and criticality | MISSING | There is no defensible literature-review section or equivalent synthesis. Fourteen references mainly support data/method definitions; they do not establish the PM2.5 forecasting state of the art or the research gap. |
| Methodology justification | PARTIAL | The report explains what was done and the leakage controls, but gives limited comparative justification for pooled direct XGBoost, the chosen baseline set, the direct strategy, the fixed feature envelope and the TCN/GRU scope. |
| Leakage-safe experimental methodology | PASS | Scenario B, issue-time availability, horizon purge, nested selection, fold separation, one-time holdout and no post-score tuning are explicit and coherent. |
| System and design architecture | PASS | Figure 1 and Section VII clearly separate scientific and operational paths and distinguish the three fitted-model identities. |
| Implementation | PASS | Data, modelling, Streamlit, official-source ingestion, replay and MQTT implementation are described sufficiently to establish a real artefact. Some operational detail should move to an appendix. |
| Testing | PARTIAL | Test counts and integrity statements exist, but the report lacks a coherent testing strategy organised by unit, leakage, scientific integrity, failure-state, UI and transport evidence. |
| Evaluation | PASS | Baselines, MAE/RMSE/skill, regional results, development-versus-final comparison, SHAP, uncertainty and failure strata are well covered. |
| Discussion | PASS | Section VIII interprets positive average performance alongside generalisation penalty, regional variation, rare-event failure and engineering/scientific boundaries. |
| Limitations | PASS | Section X is unusually explicit and technically accurate, including weather provenance, rare events, rapid changes, neural compute scope and live uncertainty limits. |
| Risk and result appraisal | PASS | The draft does not hide negative evidence; it foregrounds zero fixed-55 recall, rapid-rise weakness, generalisation degradation and the non-warning boundary. |
| Legal, social, ethical and professional issues | PARTIAL | Relevant statements are dispersed, but no coherent LSEP treatment exists. Human-subject status, licence obligations, third-party software responsibilities, regional misuse/fairness and professional reporting obligations need explicit treatment. |
| Originality and contribution framing | PARTIAL | Section IX identifies project-specific empirical and engineering contributions, but cannot establish originality convincingly without a critical literature gap and comparison to prior work. |
| Critical self-evaluation | PASS | Discussion and limitations evaluate failure, generalisability, mapping uncertainty, provenance constraints and tested-model scope. |
| References | PARTIAL | All numbered citations resolve and every bibliography entry is cited, but the list is too narrow, metadata is inconsistent and important technical/scientific claims lack literature coverage. |
| Report structure and writing quality | PARTIAL | The 14-page report is concise, readable and visually stable, but it still contains working-draft/status scaffolding, no literature review or LSEP section, unnumbered tables and two awkward table splits. |

## 5. Authoritative research-question check

### 5.1 Required dissertation RQs

**RQ1:** How accurately can regional PM2.5 concentrations in Singapore be forecast 1, 3 and 6 hours ahead using only information available at forecast issue time?  
**Status:** **ANSWERED**.

**RQ2:** Does availability-aware wind information provide incremental predictive value beyond the PM2.5-history forecasting backbone?  
**Status:** **PARTIALLY ANSWERED**.

### 5.2 Consistency result

- Each exact RQ appears once in the RQ table.
- `RQ3` through `RQ6` do not appear as dissertation RQ labels.
- TCN and GRU are correctly treated as supporting model-comparison evidence.
- Phase V0 is correctly treated as unexecuted future/planning work.
- Phase 7 is correctly treated as engineering/demo evidence and not a new scientific RQ.
- The RQ2 answer correctly distinguishes modest development-only wind gains from unresolved final-period weather provenance.

**RQ consistency verdict:** **PASS. No RQ drift detected.**

## 6. Structure audit

| Expected element | Status | Audit finding |
|---|---|---|
| Title and front matter | PARTIAL | Canonical title is correct, but the page is labelled `Working Draft v0.8`, contains an internal document-status table and retains student/supervisor placeholders. Institution, final date and declaration format are unresolved. |
| Abstract | PASS | It states problem, method, exact headline results, principal weaknesses, engineering boundary and non-claims. |
| Introduction | PASS | Clear problem, information-availability issue, artefact scope and non-claims. |
| Problem and motivation | PASS | Present in the introduction, though literature support is thin. |
| Literature and context | MISSING | No standalone section or equivalent critical synthesis of relevant PM2.5/time-series work. |
| Aims, objectives and RQs | PASS | Explicit and authority-aligned. |
| Methodology | PASS | Chronology, leakage, nested selection, interpretation scope and final-freeze logic are present. Justification depth remains partial. |
| Data and provenance | PASS | Official PM2.5/weather sources, periods, issue-time/update-time controls, QC and mapping limitations are presented. |
| Feature engineering | PARTIAL | Feature families, Scenario B and the 96-feature contract are explained, but the report-alone description is insufficient to reconstruct the ordered feature set or all transformations. |
| Experiments and model comparison | PASS | PM2.5 fairness, weather ablation, wind-control diagnostic, SHAP, uncertainty and TCN/GRU comparison are included. |
| Final scientific evaluation | PASS | One-time semantics, exact results, regional pattern and failure evidence are prominent. |
| System implementation | PASS | Architecture and operational identities are clear. |
| Deployment/demo engineering | PASS | Streamlit, official-source ingestion and MQTT are covered, with correct non-production boundaries. Some detail should move to an appendix. |
| Discussion | PASS | Strong and evidence-bounded. |
| LSEP | MISSING AS A COHERENT SECTION / PARTIAL IN CONTENT | Several ingredients exist, but the handbook-assessed topic is not assembled into a clear, auditable argument. |
| Limitations | PASS | Detailed and candid. |
| Conclusion | PASS | Answers the scientific question without overstating warning or causal capability. |
| References | PARTIAL | Closed citation graph but insufficient breadth and inconsistent bibliographic detail. |
| Appendices | PARTIAL | Reproducibility material is useful; the version-update plan and author checklist are internal drafting artefacts rather than submission appendices. |

**Overall MSc-structure verdict:** **PARTIAL.** The scientific spine is defensible, but literature review and LSEP are missing as report-level components.

## 7. Criticality audit

### 7.1 Overall status

**Critical-analysis status: PARTIAL, with strong results/discussion but weak literature- and design-choice criticality.**

Sections VI, VIII and X are already critical: they contrast evidence populations, report failed replacement attempts, quantify generalisation degradation and examine failure modes. The following sections are too descriptive and should be strengthened without changing the science.

| Target section | Current descriptive tendency | Critical analysis required in v0.9 |
|---|---|---|
| I. Introduction | States the project problem and finished artefact but does not synthesise prior findings or disagreements. | Establish the literature gap; distinguish what is known about persistence, boosted trees, temporal models, regional forecasting and issue-time validity; state why this project tests a narrower gap. |
| III-B/III-C. Meteorological archives and QC | Lists sources, counts and treatments. | Explain how archive revisions, mapping approximation, missingness and update-time exclusions affect validity and generalisability, and why alternative treatments were rejected. |
| IV. Model definition | Defines pooled direct XGBoost and equations. | Justify direct versus recursive forecasting, pooled versus per-region models, XGBoost versus statistical/neural alternatives, and why MAE is primary. |
| V-A/V-B. Splitting and feature groups | Accurately describes the chosen protocol. | Explain why rolling/nested chronological evaluation is appropriate, what bias the embargo prevents, why the baseline set is sufficiently strong and what remains untested. |
| V-D. TCN/GRU comparison | Gives substantial architecture and fit detail. | State why these two families were selected, what the compute ceiling may have constrained, what a negative result does and does not generalise to, and why further tuning was rejected. |
| V-F and VII. Operational integration | Primarily says which component exists and which phase produced it. | Evaluate the design trade-offs: fail-closed versus availability, 168-hour completeness versus usability, provisional freshness, localhost-only evidence, and why operational success cannot substitute for scientific evaluation. |
| IX. Contributions | Lists empirical and engineering outputs. | Link each claimed contribution to an evidenced literature gap; distinguish replication, project-specific synthesis, empirical finding and engineering contribution. |
| XI. Project status and next steps | Functions as an internal completion ledger. | Replace with academically framed future work and remaining limitations, or remove if redundant with the conclusion and appendices. |
| Appendix A recovery narrative | Describes internal recovery chronology. | Retain only the reproducibility consequences; keep detailed incident chronology in the repository unless it supports a methodological lesson. |

## 8. Literature-review audit

| Literature dimension | Rating | Finding |
|---|---|---|
| Peer-reviewed background | WEAK | Only XGBoost, SHAP and ClimODE are conference papers; the forecasting textbook is useful but does not substitute for a field review. |
| Relevant PM2.5 forecasting work | MISSING | No peer-reviewed PM2.5 forecasting study is compared with the project's task, inputs, horizons, geography or results. |
| Temporal forecasting literature | WEAK | A forecasting textbook is cited, but direct multi-horizon design, persistence and temporal validation are not critically situated in research literature. |
| Regional/spatiotemporal context | MISSING | Cross-region forecasting and spatial dependence are not placed against relevant multi-station or regional literature. |
| Availability, leakage and provenance | ADEQUATE AS PROJECT METHOD; WEAK AS LITERATURE | The report explains its own controls well, but provides almost no scholarly context for delayed/revised environmental observations and issue-time availability. |
| Model-choice context | WEAK | XGBoost and SHAP have foundational citations; TCN, GRU, empirical residual bands and model-selection practice do not. |
| Critical synthesis rather than citation list | MISSING | The report does not compare findings, assumptions, populations or methodological weaknesses across studies. |
| Research gap | WEAK | A plausible gap is implied—availability-aware, leakage-safe regional PM2.5 forecasting with provenance—but it is not demonstrated against prior literature. |

**Literature-review status: WEAK.** This is a blocker before v1.0. Existing repository references may be reused only after authority and relevance checks; no reference should be invented. The revision should compare methods and evidence, not merely add a longer citation list.

## 9. Methodology and reproducibility audit

### 9.1 What a marker can reconstruct from the report alone

The report adequately states:

- official five-region 1-hour PM2.5 target and source;
- North, South, East, West and Central;
- direct 1 h, 3 h and 6 h horizons;
- chronological/horizon-purged evaluation and six-hour embargo;
- Scenario B with latest PM2.5 at `y(t-1)`;
- weather timing at completed hours ending no later than `t-2` plus update-time validity;
- pooled direct XGBoost and the 96-feature FG0 contract;
- matched persistence, development comparisons, TCN/GRU supporting comparison and model-selection freeze;
- one-time 365-day final holdout and no post-score tuning;
- MAE, RMSE and persistence-relative skill;
- unresolved final-period weather provenance and PM2.5-only final route.

### 9.2 Report-alone reconstruction gaps

- The exact six outer-fold date windows and inner-window schedule are not tabulated.
- The ordered 96-feature inventory is represented by a hash and family description, not a reproducible list.
- The XGBoost configuration is named by internal ID but its actual hyperparameter values are absent.
- Preprocessing, missing-value handling and categorical/region encoding details are not consolidated.
- Station-to-region mapping inputs/coordinates and sensitivity procedure are not reproducible from the report alone.
- Software/library versions and executable reproduction commands are not presented as a compact environment table.
- Testing evidence is reported as phase counts rather than as a coherent verification strategy tied to requirements.

**Methodology/reproducibility status: PARTIAL / scientifically strong.** A marker can reconstruct the scientific logic, but not the complete executable method without repository governance/configuration files. These are should-fix documentation gaps; they do not authorise new experiments.

## 10. Final-result identity audit

No predictions were recomputed and no scoring was rerun. Values were compared with the immutable released CSV/JSON evidence.

| Item | Authoritative value/finding | Result |
|---|---|---|
| 1 h MAE | 3.6284726664301465 | PASS |
| 3 h MAE | 4.202227215527399 | PASS |
| 6 h MAE | 4.496690088058716 | PASS |
| 1 h RMSE | 4.905233572924574 | PASS |
| 3 h RMSE | 5.600485443527473 | PASS |
| 6 h RMSE | 5.924236568905668 | PASS |
| 1 h persistence-relative MAE skill | 12.561632277003942% (12.5616% at four decimals) | PASS; exact proportion and rounded percentage are consistent |
| 3 h persistence-relative MAE skill | 17.28382458863813% (17.2838%) | PASS |
| 6 h persistence-relative MAE skill | 20.353667658642882% (20.3537%) | PASS |
| Development-to-final MAE degradation | 3.6084%, 5.2254%, 4.1509% (reported as 3.61%, 5.23%, 4.15%) | PASS |
| Regional pattern | North lowest; Central highest at all horizons; every region has positive skill | PASS |
| Fixed `>55` event | 20 positives per horizon; recall 0 at 1 h, 3 h and 6 h | PASS |
| Rapid rise | Systematically underpredicted; MAE 14.1745, 14.4645, 15.7808 | PASS |
| Rapid fall | Systematically overpredicted; MAE 9.2649, 8.8935, 8.3395 | PASS |
| TCN/GRU | Both beat persistence but underperform FG0 at every horizon; neither replaces FG0 | PASS |
| Development-only wind gain | FG_WIND improves on FG0 by approximately 0.76%, 0.91%, 0.54%; modest and not final-period evidence | PASS |

**Numerical identity verdict:** **PASS.** No scientific-value correction is required.

## 11. Scientific versus engineering balance

The balance is acceptable but can be sharpened.

- The main scientific methodology/results/discussion materially outweigh operational integration. Section VII contains approximately 578 words compared with 1,645 words in Section VI alone.
- Scientific contribution and operational demonstration are visibly separated in Figure 1 and in the model-identity table.
- Streamlit/MQTT do not currently overshadow final scientific evaluation.
- The title-page status table, Section XI completion ledger, detailed deployment-refit training-row table, localhost MQTT mechanics and phase-by-phase QA counts create avoidable engineering/project-management weight.

Recommended treatment:

- Keep in the main text: the scientific/operational identity distinction, fail-closed official-source design, live-versus-replay separation and evidence that the artefact was tested.
- Condense or move to an implementation appendix: endpoint/schema mechanics, exact training-row counts for the operational refit, MQTT QoS/duplicate details and extended component status.
- Keep only in the repository: full smoke logs, phase closure labels, exact internal run identities not needed to understand the method, and recovery chronology.

**Balance status:** **ADEQUATE; concise relocation is useful, not a blocker by itself.**

## 12. Internal-governance language audit

The body contains approximately 54 phase-label occurrences, 21 `READY`/`COMPLETE`-style status labels, 24 protocol/configuration/model-ID occurrences, eight `SHA-256`/hash mentions, seven v0.8/v1.0 mentions and eight `draft` mentions. There are no commit references or execution-token references.

| Category | Treatment | Examples and rationale |
|---|---|---|
| Scientific freeze and one-time evaluation concept | KEEP IN MAIN TEXT | Essential to leakage control and final-test credibility, but express in methodological language rather than project-gate language. |
| Development versus final versus operational evidence populations | KEEP IN MAIN TEXT | Essential to valid interpretation. Define terms directly and avoid relying on phase numbers. |
| Scenario B | KEEP IN MAIN TEXT | Scientifically useful if defined as `y(t-1)` availability; do not leave it as an unexplained internal label. |
| Exact final model identity and operational/replay identity | KEEP ONCE IN MAIN TEXT; MOVE DETAIL TO APPENDIX | The separation is scientifically important; repeated long identifiers are not. |
| Exact config ID, seed, feature hashes, execution timestamps and release integrity counts | MOVE TO APPENDIX | Useful reproducibility detail, not main narrative. |
| Phase 5B recovery incidents and per-phase test-count chronology | KEEP ONLY IN REPOSITORY, with a concise reproducibility consequence in appendix | Detailed internal recovery mechanics distract from the scientific argument. |
| Full SHA inventory and historical gate mechanics | KEEP ONLY IN REPOSITORY | Preserve provenance without turning the dissertation into a governance ledger. |
| `Working Draft v0.8`, current-version status, remaining-work row and draft disclaimer | REMOVE FROM SUBMISSION DRAFT | These are drafting controls, not dissertation content. |
| Section XI `Project Status and Next Steps` as a completion ledger | REMOVE OR REFRAME | Replace with evidence-based future work; completion labels belong in repository governance. |
| Appendix B version update plan | REMOVE FROM SUBMISSION DRAFT | Internal version-control history. |
| Appendix C author checklist | REMOVE FROM SUBMISSION DRAFT | Working checklist rather than academic appendix. |
| `READY`, `COMPLETE`, `CURRENT` and gate labels used as conclusions | REMOVE OR REWRITE | Replace with direct claims and evidence. Historical labels may remain only where they are the object of analysis. |

## 13. LSEP audit

| LSEP dimension | Status | Existing coverage | Gap to fix |
|---|---|---|---|
| Public environmental data use | PARTIAL | Official data.gov.sg/NEA sources and the Singapore Open Data Licence are named. | State the applicable attribution/reuse obligations, access dates and licence link; distinguish dataset availability from endorsement. |
| Human-subject data | MISSING | The report does not claim human data. | State explicitly that no human-subject, personal or special-category data are used and that no human-subject intervention was conducted. Do not invent an ethics-approval requirement. |
| Responsible interpretation | PASS | Predictive association, SHAP non-causality and source-apportionment boundaries are clear. | Consolidate in LSEP rather than leaving it dispersed. |
| Warning-system limitation | PASS | Zero fixed-55 recall and non-warning language are prominent. | Discuss foreseeable misuse and why official guidance remains authoritative. |
| Health-claim boundary | PASS | The report distinguishes project forecasts from health advice and official PSI/NEA guidance. | Explain the social risk of users treating point forecasts as advice. |
| Provenance and transparency | PASS | Source, freshness, model identity and scientific/operational separation are strong. | Add professional responsibility for maintaining these disclosures in any future interface. |
| Model limitations and misuse risk | PARTIAL | Rare events, rapid rises, mapping and stale/live limits are documented. | Connect regional underperformance and missing wind support to fairness/equity of representation and misuse risk. |
| Software and reproducibility responsibility | PARTIAL | Hashes, tests and environment evidence exist. | Discuss third-party software licences/dependencies, reproducible release responsibilities and maintenance/security boundaries. |
| Legal and third-party licensing | WEAK | Data licence is cited. | Add software/dependency and figure/source licensing where relevant; verify the required dataset attribution notice. |
| Professional conduct/originality/AI declaration | PENDING / PARTIAL | The report is careful about claims and provenance. | Use only the university/Canvas-required declaration when published; do not invent wording. |

**LSEP status: PARTIAL and a blocker before v1.0.** The content should become a coherent, evidence-based section; no new experiment is needed.

## 14. Citation and reference audit

### 14.1 Mechanical closure

- References are numbered `[1]` through `[14]` without gaps.
- Every in-text citation resolves to a bibliography entry.
- Every bibliography entry is cited, including the grouped range `[3]-[7]`.
- Citation style is consistently numeric in the body.
- All 14 entries correspond to identifiable primary, official or published sources in the repository record and external source check: NEA PM2.5 guidance, data.gov.sg PM2.5/weather datasets and licence, XGBoost, SHAP, the forecasting text, WHO guidance, ClimODE and the live API all resolve. Some dataset titles/collection labels still require bibliographic normalisation.

### 14.2 Academic sufficiency and formatting gaps

- The 14-entry bibliography is not sufficient for a critical MSc literature review.
- No peer-reviewed PM2.5 forecasting studies are cited.
- No focused literature supports rolling-origin leakage control, direct multi-horizon forecasting, regional/spatiotemporal forecasting, TCN/GRU selection, empirical residual uncertainty or SHAP under correlated features.
- Entries `[1]-[7]` lack consistent URLs and access dates in the bibliography. Several entries are dataset/collection labels rather than complete IEEE references.
- `[8]` omits DOI `10.1145/2939672.2939785`; `[9]` lacks fuller proceedings metadata; `[13]` should be cited consistently as the published ICLR 2024 conference paper rather than mixed arXiv/acceptance wording.
- Official dataset pages are dynamic and now extend beyond the frozen project period. The report must distinguish the project's frozen data snapshot from the source's current coverage.
- Recent and field-specific claims are under-sourced even where the project-specific evidence is strong.

**Citation/reference status: PARTIAL.** The graph closes and checked sources are real, but breadth, critical use and bibliographic completeness are blockers to submission readiness.

## 15. Figure and table audit

### 15.1 Figures

- Six figures are numbered sequentially and have readable captions.
- All figures render clearly; there are no unnecessary screenshots.
- Figure 1 is referenced twice in the narrative.
- Figures 2-6 are not explicitly referenced in body prose; they appear only by placement and caption.
- Scientific and operational labelling is generally clear.

### 15.2 Tables

- The DOCX contains 24 tables.
- No table has a numbered caption and there are no `Table <n>` cross-references.
- The wind-control table is awkwardly split between pages 6 and 7, leaving the 6 h row on a new page.
- The final macro-result table is awkwardly split between pages 8 and 9, leaving the 1 h row on one page and the remaining rows on the next.
- Other tables are readable, but several are dense and could be shortened or moved to appendices.

### 15.3 Recommendations

**REQUIRED**

- Add sequential numbered captions to every retained table and cite each table in the text.
- Add explicit prose references to Figures 2-6 or remove figures that are not discussed.
- Keep each three-horizon result table together; fix the two page splits identified above.
- Remove or relocate the title-page status table and internal version/status tables from the submission draft.

**USEFUL**

- Move dense audit/reproducibility/status tables to appendices and keep synthesis tables in the main body.
- Simplify Figure 2's in-plot Central sensitivity annotation and ensure it remains legible in the final required paper size.
- Add source notes where a figure/table is derived from a frozen repository artefact.

**OPTIONAL**

- Add a list of figures/tables if the official template or final length makes it useful.
- Harmonise running headers once the submission template is confirmed.

**Figure/table status: PARTIAL.** Visual quality is good; academic numbering, cross-referencing and pagination are not final.

## 16. Human placeholders and user/official inputs

### 16.1 User-provided information required

- Student ID (`[Insert Student ID]`).
- Supervisor name (`[Insert Supervisor Name]`).
- Confirmation of the student's preferred formal name if it differs from `Yang Tingxuan`.
- Institution/school/programme wording for the title page if not supplied by an official template.

### 16.2 Official information required

- Final submission date to replace the working-draft date.
- Required declaration/originality wording.
- Any required AI-use declaration wording.
- Required title-page, approval or supervisor-signature wording.

These values must not be guessed.

## 17. PENDING CANVAS CONFIRMATION

The following remain **PENDING OFFICIAL CONFIRMATION** as of 2026-09-23:

- exact final deadline;
- final Canvas upload location;
- accepted document format(s), including whether PDF and/or DOCX is required;
- exact filename requirements;
- whether the demonstration video is a separate submission;
- whether an additional AI-use/originality declaration is required and its exact wording;
- exact viva date.

These items do not block literature, LSEP, methodology, citation, table/figure and front-matter editorial work. They block only the affected final packaging and official fields.

## 18. Pre-v1.0 issue prioritisation

### BLOCKER BEFORE V1.0

1. **Build a critical literature review and evidenced research gap.** Cover PM2.5 forecasting, temporal/multi-horizon design, leakage-safe validation, regional/spatiotemporal context, XGBoost versus temporal models, uncertainty and interpretation limits. Do not invent sources.
2. **Create a coherent LSEP treatment.** Cover public-data licensing, no human-subject/personal data, responsible interpretation, warning/health boundaries, provenance, regional/misuse risk, software responsibilities and third-party licensing.
3. **Remove submission-inappropriate drafting/governance scaffolding.** Replace `Working Draft v0.8`, remove the status/remaining-work table, remove/reframe Section XI, and remove Appendix B/Appendix C internal planning material.
4. **Resolve human identity/front-matter placeholders.** Student ID and supervisor name must be supplied by the user; institution/declaration/date fields must follow official requirements.
5. **Make the academic apparatus submission-ready.** Add table numbers/captions/cross-references, fix split tables, explicitly reference retained figures, and complete bibliography metadata.
6. **Strengthen originality/contribution framing against the completed literature review.** Distinguish empirical, methodological, integrative and engineering contributions without claiming unproved algorithmic novelty.

### SHOULD FIX BEFORE V1.0

1. Expand methodological justification for pooled direct XGBoost, baselines, direct horizons, Scenario B, feature groups and the bounded TCN/GRU comparison.
2. Add a compact report-alone reproducibility specification: fold dates, inner/outer design, exact XGBoost hyperparameters, preprocessing, ordered-feature reference, environment versions and mapping method.
3. Add a coherent testing subsection linking requirements to leakage tests, unit/integration tests, final-release integrity, failure-state UI checks and MQTT transport evidence.
4. Reframe Phase 7 detail around engineering evidence and trade-offs; move low-level MQTT/refit/status detail to an appendix.
5. Distinguish frozen project data coverage from the current, evolving data.gov.sg dataset coverage.
6. Replace phase/gate/status labels with direct academic explanations wherever the label is not itself necessary evidence.
7. Add a contents/navigation structure appropriate to the confirmed submission template.
8. Complete document accessibility checks for headings, reading order, table headers and figure alternative text.

### OPTIONAL POLISH

1. Simplify dense tables and reduce repeated numerical statements where a table already carries the evidence.
2. Harmonise running headers after the official template is known.
3. Add a list of figures/tables if useful at final length.
4. Tighten the abstract after literature/LSEP additions so it remains concise.
5. Move detailed reproducibility hashes to a compact supplementary appendix while retaining the main methodological identities.

### PENDING OFFICIAL CONFIRMATION

1. Exact final deadline.
2. Final Canvas upload location.
3. Accepted PDF/DOCX format.
4. Filename rule.
5. Separate demo-video requirement.
6. AI-use/originality declaration and exact wording.
7. Viva date.
8. Official title-page/declaration template wording, if any.

## 19. Validation record

| Validation | Result |
|---|---|
| DOCX package integrity | PASS; ZIP package and `word/document.xml` valid |
| Word/read-only open and temporary PDF export | PASS |
| Fourteen-page visual inspection | PASS for rendering; academic table/cross-reference issues recorded |
| Word-count extraction | PASS; 7,708 conservative token count, 7,690 Word cross-check |
| RQ consistency | PASS; exact RQ1/RQ2 only, statuses correct, no RQ3-RQ6 |
| Numerical identity | PASS against released Phase 6 tables/JSON; no recomputation |
| TCN/GRU and wind-scope identity | PASS against frozen development evidence |
| Citation/reference closure | PASS mechanically; all 14 used and resolved |
| Source-authenticity spot check | PASS for official/primary sources checked; breadth/format gaps remain |
| Figure numbering | PASS, 1-6 sequential |
| Figure text references | PARTIAL; Figures 2-6 not referenced in prose |
| Table numbering/captions | FAIL; 24 tables are unnumbered |
| Placeholder search | FOUND; student ID and supervisor name plus official front-matter fields |
| Dissertation modified | NO |
| Model/training/scoring/holdout action | NONE |
| `git diff --check` | PASS; no output |
| `git status --short` | Two untracked requested outputs only |
| `git diff --stat` | Empty because both requested outputs are untracked; no tracked file changed |

## 20. Final handoff

1. **Approximate word count:** 7,708 conservative total; 6,313 main-body estimate; 4,905 narrative-only; Word cross-check 7,690.
2. **Handbook compliance summary:** 11 PASS, 6 PARTIAL and 1 MISSING across the 18 audited criteria; no grade awarded.
3. **Blockers:** literature/research gap, coherent LSEP, removal of internal draft scaffolding, human/front-matter placeholders, academic table/reference apparatus, and originality framing.
4. **Should-fix items:** methodology justification, report-alone reproducibility, testing narrative, concise Phase 7 treatment, dynamic-source coverage wording, reduced internal phase language, navigation and accessibility.
5. **Optional polish:** table density, headers, lists of figures/tables, abstract tightening and compact reproducibility appendix.
6. **Canvas-pending items:** deadline, upload point, formats, filename, separate video, AI/originality declaration and viva date.
7. **Critical-analysis status:** PARTIAL; strong result interpretation and limitations, weaker literature/design-choice critique.
8. **Literature-review status:** WEAK / blocker.
9. **Methodology/reproducibility status:** PARTIAL but scientifically strong; logic is reconstructable, exact execution is not fully report-contained.
10. **LSEP status:** PARTIAL / blocker.
11. **Citation/reference status:** mechanically closed and source-authenticity spot checks pass; breadth and metadata are not submission-ready.
12. **Figure/table status:** figures are clear and numbered; figures 2-6 lack prose references; all 24 tables lack numbered captions; two result tables split awkwardly.
13. **Human placeholders:** student ID, supervisor name, preferred formal-name confirmation, institution/programme wording and final official front-matter fields.
14. **Files created:** `reports/phase8b_submission_readiness_audit.md` and `reports/tables/phase8b_submission_checklist.csv`.
15. **Whether v0.9 editorial revision may begin:** YES, without any scientific rerun, refit, rescore or new experiment.

PHASE 8B SUBMISSION READINESS AUDIT FOUND BLOCKERS
