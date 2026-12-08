# Peer review verification

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**

7 December 2026 (SGT). Full browser acceptance was performed against commit `cf83c19f573c3d498b31aa88e710aeffc4b84355`. The following documentation update records that run and publishes its screenshots. The runnable files and lock are identical across the two commits.

## First-time setup from GitHub

The README commands were run on Windows 11 x64 from a new directory. GitHub supplied one shallow release commit. The checkout started with an empty uv cache and no virtual environment. The test cleared the API key and Python environment overrides. uv 0.12.18 selected CPython 3.12.10.

| Check | Observed result |
| --- | --- |
| `git clone` and `cd` | The README at the time of the test checked out the private release branch from the original repository. The current Quick Start targets the independent submission repository. The clone reported shallow history and one reachable commit. |
| `uv sync --locked` | Resolved 66 packages in 0.99 ms, prepared 44 in 2.72 s and installed 44 in 686 ms into `.venv`. |
| Dependency checks | `uv lock --check` passed. `uv pip check` found all 44 installed packages compatible. The direct versions matched the lock. |
| `uv run --locked python -m streamlit run streamlit_app.py` | Local health endpoint returned `ok` on the documented port 8501. Edge loaded the dashboard and its bundled artwork. |
| Resource integrity | All 23 SHA-256 checks passed. There were 12 actual UBJ files. The launcher preflight verified the model packs and the initial app view. |
| Focused regression | 48 tests passed in a separate locked test environment. |

## Browser walkthrough

| Mode | Observed result |
| --- | --- |
| Wind Momentum Replay | Both 14:00 and 17:00 SGT on 15 October 2024 rendered. All 18 West-region displayed values and all 90 exported predictions matched the baseline. [14:00 screenshot](screenshots/wind-momentum-replay-1400.png) · [17:00 screenshot](screenshots/wind-momentum-replay.png) |
| Historical Replay | The 14:00 SGT run rendered the five-region table. All 15 exported predictions matched the strict FG0 fixture. [Screenshot](screenshots/historical-replay.png) |
| Live / Current | The official feed produced a five-region FG0 forecast without a configured API key. [Screenshot](screenshots/live-current.png) |

Edge reported zero external browser requests and zero uncaught page errors. The browser accessed the local server. In LIVE mode, the local server made the official data request.

In the offline test, uv used its offline mode and the server's official HTTP route was blocked. The LIVE diagnostic displayed `OFFICIAL_API_UNAVAILABLE` with zero live forecast cards. Edge rendered both replay modes and exported all 90 paired values exactly. The first offline browser automation pass timed out at the time selector. The export-focused rerun completed both times and all comparisons. [Offline source screenshot](screenshots/live-source-unavailable.png)

See the [walkthrough](DEMO_RUNBOOK.md), [expected results](../examples/README.md), [resource checksums](REVIEWER_ASSETS.sha256) and [installed dependency versions](reviewer-install-windows.txt). Native macOS and Linux execution remains untested. The [reviewer environment](REVIEWER_ENVIRONMENT.md#platform-verification-on-7-december-2026) records the platform checks.
