# Repository map

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**

The [Reviewer Quick Start](../README.md#reviewer-quick-start) and [demo walkthrough](DEMO_RUNBOOK.md) are the entry points for students and reviewers. The lockfile, runtime model manifests and launchers resolve resources from the checkout. The submission preserves the tested runtime paths from the accepted release.

| Area | Path | Role |
| --- | --- | --- |
| Release software | [`streamlit_app.py`](../streamlit_app.py), [`.streamlit/`](../.streamlit/), [`START_PM25.bat`](../START_PM25.bat), [`START_PM25.sh`](../START_PM25.sh), [`scripts/windows_launcher/`](../scripts/windows_launcher/) | Dashboard, loopback configuration, launchers and application preflight. [`pyproject.toml`](../pyproject.toml) and [`uv.lock`](../uv.lock) define the reviewer environment. |
| Runtime code | [`src/pm25_forecasting/dashboard/`](../src/pm25_forecasting/dashboard/), [`forecasting/`](../src/pm25_forecasting/forecasting/) and [`transport/`](../src/pm25_forecasting/transport/) | Dashboard views, model loading and prediction, and optional MQTT. Shared ingestion and features live in the same Python package. |
| Runtime models | [`models/deployment/`](../models/deployment/) and [`models/strict_replay/`](../models/strict_replay/) | Three live FG0 boosters, three strict Fold-06 FG0 boosters and six wind replay boosters, with manifests. The paired replay shares the three strict FG0 boosters. |
| Replay resources and visual assets | [`data/demo/`](../data/demo/), the [wind replay snapshot](../models/deployment/wind_momentum_replay_fold06_v1/replay_inputs.csv), [`configs/`](../configs/) and [`assets/`](../assets/) | Bundled observation and feature inputs, timing contracts, app configuration, artwork and CSS. The [asset checksum inventory](REVIEWER_ASSETS.sha256) identifies the verified files. |
| Examples and verification | [`examples/`](../examples/), [`tests/`](../tests/), [`tests/fixtures/`](../tests/fixtures/) and [`docs/screenshots/`](screenshots/) | Expected values, full-precision replay baselines, automated checks and actual browser captures. See the [fresh-clone verification](PEER_REVIEW_VERIFICATION.md). |
| Research implementation | [`src/pm25_forecasting/`](../src/pm25_forecasting/), [`scripts/`](../scripts/), [`experiments/`](../experiments/) and [`research_extensions/`](../research_extensions/) | Data acquisition, feature construction, evaluation, neural experiments, Wind Momentum, Ensemble and archived protocols. |
| Historical evidence and governance | [`reports/`](../reports/), [`paper/`](../paper/), [`PROGRESS.md`](../PROGRESS.md), [`KNOWN_LIMITATIONS.md`](../KNOWN_LIMITATIONS.md) and [P001 disclosure](P001_AUDIT_DISCLOSURE_EXISTING.txt) | Released aggregate findings, negative results and limitations, development history and access disclosures. |
| Legacy presentation helper | [`teacher_demo/`](../teacher_demo/) | Preserved Windows helper for earlier demonstrations. The reviewer workflow starts at the repository root. |

The reviewer checkout contains the software, resources and example fixtures used for scoring-day demonstrations. Research reproduction requires the authorised archive inputs described in the project governance. The [release scope](MSC_RELEASE_SCOPE.md#privacy-and-repository-history) identifies the materials in the private author archive and the access boundary.
