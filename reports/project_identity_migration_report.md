# Project Identity Migration Report

Migration date: 2026-08-12 (Asia/Singapore)

## Outcome

- **Canonical title:** Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore
- **Canonical subtitle:** Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features
- **Canonical Chinese title:** 新加坡区域 PM2.5 短时浓度预测与趋势解释
- **Primary machine-learning task:** Time-series regression / supervised machine learning
- **Exact prediction target:** Future regional PM2.5 concentration in µg/m³
- **Audit scope:** All 591 files tracked at the start of the migration, including extracted text and metadata from tracked DOCX, PDF and PPTX artefacts

No modelling, experiment rerun, data acquisition, final-holdout access or remote
GitHub-setting change occurred.

## Files updated

Eight existing active text files were updated:

1. `AGENTS.md`
2. `README.md`
3. `docs/research_gap_and_contribution.md`
4. `pyproject.toml`
5. `src/pm25_forecasting/__init__.py`
6. `DECISIONS.md`
7. `PROGRESS.md`
8. `KNOWN_LIMITATIONS.md`

Two current human-facing document successors were produced without overwriting
their sources:

1. `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.4_A5.docx`
2. `Singapore_PM25_Short_Horizon_Project_Proposal_v3.1_A5.docx`

Therefore, **10 current human-facing files were updated or produced**. Four
additional governance/audit files were created:

1. `PROJECT_IDENTITY.md`
2. `docs/TERMINOLOGY.md`
3. `reports/tables/project_identity_legacy_term_audit.csv`
4. `reports/project_identity_migration_report.md`

No Streamlit application, poster source or dissertation source currently exists
in the tracked repository, so no such file was available to edit.

## Files deliberately left unchanged

The following tracked documents remain byte-for-byte unchanged because they are
historical evidence:

| File | Reason preserved |
|---|---|
| `Singapore_PM25_IEEE_Report_Draft_v0.3_A5.docx` | Frozen v0.3 development report; the new v0.4 copy carries the canonical identity. |
| `project_materials/新加坡区域PM2.5预测项目方案_最终核查修订版.docx` | Historical final-reviewed proposal; the new v3.1 copy carries the canonical identity. |
| `project_materials/新加坡区域PM2.5预测项目方案_最终核查修订版.pdf` | Historical PDF rendering of the proposal; retained to preserve document provenance. |
| `project_materials/新加坡区域空气质量预测与污染源关联分析系统 - 开题汇报.pptx` | Historical opening deck records the former scope; changing only its title would misrepresent the rest of the deck. |
| `project_materials/MSc project plan.docx` | Historical planning document; no requested English legacy-title match was found and its older rain-project content is not a current project description. |

The pre-existing untracked `paper/Singapore_PM25_IEEE_Report_Draft_v0.3_A5.docx`
is SHA-256-identical to the tracked v0.3 report and was deliberately not
overwritten or moved.

All tracked data, models, configurations, experiment manifests, frozen result
tables and historical phase reports were deliberately left unchanged.

## Legacy terminology audit and residuals

The detailed 39-row audit is in
`reports/tables/project_identity_legacy_term_audit.csv`. It records nine active
findings that were corrected and 30 findings retained for provenance, explicit
non-claim wording, contextual research terminology or frozen identifiers.

After the migration:

- zero legacy-title occurrences remain as an active current project identity;
- 62 legacy-title occurrences remain outside the audit/report records under a
  strict full-title/close-title search;
- 59 of those 62 are preserved inside the four frozen historical DOCX/PDF/PPTX
  artefacts listed below;
- the remaining three are explicit do-not-use examples in `AGENTS.md`.

| Preserved location | Legacy-title occurrences | Preservation reason |
|---|---:|---|
| `AGENTS.md` | 3 | Mandatory prohibited-title examples, not current identity claims. |
| Frozen v0.3 IEEE report DOCX | 4 | Historical title/body/footer/metadata provenance. |
| Historical proposal DOCX | 7 | Historical title/header/footer/metadata provenance. |
| Historical proposal PDF | 43 | Historical title plus repeated rendered page headers/footers and metadata. |
| Historical opening PPTX | 5 | Historical title in filename, metadata and slide text. |

Administrative audit files necessarily quote legacy terminology and are excluded
from the residual count above. A broader text scan also finds `classification
model`, `trend prediction` and related phrases only in explicit non-claim or
wording-to-avoid guidance; no active text describes classification as the primary
task.

## File-name migration

Created safely as new versions:

- `Singapore_PM25_Short_Horizon_Forecasting_Report_v0.4_A5.docx`
- `Singapore_PM25_Short_Horizon_Project_Proposal_v3.1_A5.docx`

Recommended for future outputs:

- `Singapore_PM25_Short_Horizon_Project_Presentation_v1.0.pptx`
- `Singapore_PM25_Short_Horizon_Project_Poster_v1.0.pptx`
- `Singapore_PM25_Short_Horizon_Forecasting_Dissertation_v1.0.docx`
- `Singapore_PM25_Short_Horizon_Forecasting_Demo_Script_v1.0.md`

The proposal successor uses v3.1, rather than resetting to v0.3, because the
source identifies itself internally as final reviewed v3. No frozen or
manifest-referenced filename was renamed.

## Recommended GitHub repository description

> Leakage-safe 1h/3h/6h regional PM2.5 concentration forecasting for Singapore using pooled XGBoost, rolling validation and availability-aware weather features.

This recommendation was also applied to the local `pyproject.toml` description.
Remote GitHub settings were not changed.

## Validation

| Check | Result |
|---|---|
| Tracked files audited | 591 |
| `pytest -q` | 198 passed in 17.36 s |
| `ruff check src scripts tests` | Passed |
| `compileall -q src` | Passed |
| `git diff --check` | Passed after removal of one Markdown trailing-space marker |
| Residual prohibited-term scan | No incorrect active project-title use; only explicit prohibition/non-claim/avoidance guidance remains in active text |
| Tracked `data/` diff | None |
| Tracked `models/` diff | None |
| Tracked `configs/` diff | None |
| Tracked `experiments/manifests/` diff | None |
| Existing tracked `reports/tables/` diff | None; the identity audit CSV is new |
| Original historical binary SHA-256 values | All four checked originals match their pre-migration hashes |
| Versioned DOCX text verification | Both outputs equal their source text plus only the declared terminology/version replacements |
| DOCX structural validation | Both outputs reopen successfully and contain the expected canonical metadata/text |
| Visual DOCX render | Not completed: the bundled renderer could not find LibreOffice and a hidden Microsoft Word PDF export timed out; no PDF/PNG output was produced |

The visual-render limitation concerns layout QA only. Exact extracted-text
comparison confirms that no scientific sentence, numerical result, citation,
table value or conclusion changed outside the declared terminology and document
version strings.

## Scientific-provenance confirmation

- Frozen identifiers including `FG0_PM25`, `FG_WIND`, Scenario B,
  `LATENCY_T_MINUS_2`, Phase 2/3/4 identifiers, configuration IDs and manifest
  keys were not renamed.
- No experiment manifest, hash, checkpoint, prediction, model artefact, raw
  official dataset, processed dataset or scientific result table was changed.
- No model was retrained and no experiment was rerun.
- The final holdout remained sealed and was not accessed.
- The migration stops here; no research or modelling phase was started.
