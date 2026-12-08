# Reviewer environment and verification

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**

## Install and run

Use the [Reviewer Quick Start](../README.md#reviewer-quick-start). The default package set provides CPU inference, charts and MQTT support. `uv.lock` records the direct and indirect versions and their distribution hashes. `.python-version` selects Python 3.12. The Windows test used CPython 3.12.10 and uv 0.12.18. `requirements.txt` is an export of the locked runtime for pip.

| Package group | Installation |
| --- | --- |
| Reviewer inference | `uv sync --locked` installs Streamlit 1.63.0, XGBoost 3.1.2, NumPy 2.2.6, pandas 2.3.3 and their locked dependencies. Windows and Linux use `xgboost-cpu`. The macOS distribution uses the same XGBoost version. |
| Verification | `uv sync --locked --group dev` adds pytest 8.4.2 and Ruff 0.14.3. |
| Classical research and explanation | `uv sync --locked --group research` adds matplotlib 3.10.7 and SHAP 0.52.0. This group requires Python 3.12. |
| Archived TCN/GRU training | [`requirements-neural.txt`](../requirements-neural.txt) records the Windows CUDA route for a separate environment. The dashboard uses none of these training dependencies. |

## Pip fallback on Windows

If uv is unavailable and 64-bit Python 3.12 is installed, run these commands from the repository root in PowerShell. Use a fresh `.venv` for the fallback.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

## Verify the bundled resources

The [SHA-256 inventory](REVIEWER_ASSETS.sha256) covers 23 files, including the 12 UBJs, replay inputs and provenance, ordered-feature contracts, local artwork and CSS, `.streamlit/config.toml` and `uv.lock`. The hashes matched a new Windows Git checkout. The model files are ordinary Git blobs. The application and tests find the resources relative to the repository.

From the repository root, run the model and app preflight without internet after syncing:

```sh
uv run --locked --offline --no-sync python scripts/windows_launcher/probe.py app
```

Run both exact replay comparisons with the optional test environment:

```sh
uv run --locked --group dev python -m pytest -q tests/test_viva_replay_baselines.py
```

The expected outputs cover 15 strict FG0 forecasts and 90 Wind Momentum comparison forecasts. The paired replay covers 14:00 and 17:00 SGT on 15 October 2024, all five regions, three model variants and all three horizons. Both replay routes use development-period inputs. The published final scientific results and models retain their frozen identities.

## Platform verification on 7 December 2026

| Platform | What was checked |
| --- | --- |
| Windows 11 x64 | A fresh staged Git checkout with an empty virtual environment and uv cache passed `uv lock --check`, `uv sync --locked` and `uv pip check`. The README launch command and `START_PM25.bat` served the app on loopback. Edge exercised all three modes. A separate test environment passed the offline inference regressions. |
| Linux x86-64 and ARM64 | Verified that the exported lock resolves to binary wheels for Python 3.12 on glibc 2.28 targets. Checked the shell wrapper syntax and launched it through Git Bash on Windows. Native Linux execution remains untested. |
| macOS Intel and Apple Silicon | Verified that the exported lock resolves to binary wheels for Python 3.12 for both architectures. Native macOS execution remains untested. If XGBoost reports a missing `libomp.dylib`, install Homebrew `libomp`. |

The default Windows environment installed 44 packages, including the editable project. A separate clean pip fallback also passed model and app preflight. With the official source blocked, Edge showed `OFFICIAL_API_UNAVAILABLE` and both replay modes worked. The browser exports matched all 90 frozen paired forecasts at full precision, and the local artwork and charts rendered without external browser requests. The focused suite passed 159 tests, with one local-checkpoint test skipped.

The [Windows installation record](reviewer-install-windows.txt) includes the cleaned installation transcript and all installed package versions. The later [peer review verification](PEER_REVIEW_VERIFICATION.md) repeats acceptance from a fresh GitHub clone, using the exact README launch command. The [release scope](MSC_RELEASE_SCOPE.md) records the remaining history and access boundaries.
