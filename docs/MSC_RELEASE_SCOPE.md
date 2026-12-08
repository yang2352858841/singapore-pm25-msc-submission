# MSc release scope and verification

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**
**Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**
7 December 2026 (SGT)

## Source authority

| Component | Authority |
| --- | --- |
| Research conclusions | R6.4.1 dissertation and the released Phase 6, Phase 5B and six-fold wind-development aggregates |
| Graduation package | 22 November integration candidate, which binds R6.4.1 and the R3.1 Viva. ZIP SHA-256 `9f8bca23eeeba91a98ec5ceacf33997d5ef04c46b0801b68e48a4dd2cf3bc654` |
| Viva evidence | R3.1 presentation and its source mapping to the released dissertation tables |
| Application | The user confirmed that the **3 December Futuristic Demo Edition** was the penultimate build used at the Viva. The Command Center R2 successor was still in progress at the time. The verified Futuristic ZIP SHA-256 is `fac510783eaf86a2c6696827bc663a08d277e58d455ab7fe4ea8a6d16aa6c740`. |
| Research source | Full research tree from the remediated `origin/main` baseline, plus the reviewed launcher and live updates, Wind Momentum implementation and fixed ensemble analysis. The demonstration uses only its bounded configuration and research-runtime subset. |

The archive supplied the presentation source, original launcher, runtime tests, replay data, 12 UBJs and model contracts. The visible masthead uses the canonical project title. The historical source registry and research dependency files retain the full research configuration. The ZIP, package wheels, account state, local logs, signed coursework, supervision and ethics materials remain outside this release tree.

## Inference-only verification

For the reviewer dependency lock, the later clean-environment test and platform coverage, see [Reviewer environment and verification](REVIEWER_ENVIRONMENT.md).

- The Windows x64 launcher created its own Python 3.12 environment, installed the pinned CPU runtime, loaded all models and served the application on loopback.
- Twelve model SHA-256 values matched the Viva archive. The verified pack loaders checked 6 × 96, 3 × 114 and 3 × 118 inputs and the frozen feature order and pairing contracts. The Git attributes pin checksum-sensitive text byte layouts across clone settings.
- Edge obtained current official input and rendered five regional results for LIVE. With server network access blocked, the app reported source unavailability and both replay modes remained usable. The strict FG0 and Wind Momentum modes rendered and exported their development replays. The original accepted baselines and release execution agreed exactly for 15 strict FG0 and 90 matched three-model point forecasts.
- Local MQTT smoke received ten QoS 1 deliveries representing five unique regional messages. The duplicate delivery test and exact payload check passed.
- The focused suite passed 159 tests. One research integration check requires the local authorised Phase 3B checkpoint database and was skipped. The equivalent packaged strict-replay check uses all 15 accepted fixture predictions.

Run the inference regression in a Python environment with the project runtime and pytest installed. From the repository root in PowerShell:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
python -m pytest -q tests/test_viva_replay_baselines.py tests/test_wind_momentum_replay.py tests/test_streamlit_live_mode.py tests/test_streamlit_historical_replay.py tests/test_phase7d_demo_mqtt.py scripts/windows_launcher/test_launcher.py
```

The archived values in the regression fixtures come from the accepted development-replay baseline. The release work used published final aggregates as read-only evidence. Training, deployment refits, scientific rescoring and protected final prediction access were outside the release work.

## Privacy and repository history

The formal submission was prepared from accepted release commit `746abe73635a3536fa86cefb3349fc4e8b895e18`. It starts with an independent root commit. The runtime, 12 UBJ model files, locked environment, development replay fixtures, aggregate results and negative findings retain their accepted contents. The [P001 disclosure](P001_AUDIT_DISCLOSURE_EXISTING.txt) is preserved byte for byte. P001 remains **OPEN** for independent review.

Protected final prediction rows and final case excerpts, raw weather response captures, archived development checkpoints, signed coursework and administrative records remain in the author's restricted original repository or local MSc archive. The public source metadata, allowed replay inputs and released aggregate evidence are available here. Full archival research reproduction requires permission from the project owner and access to the applicable original inputs. The reviewer demo uses the bundled inputs.

The original repository had a period of public visibility before private access was restored on 8 December 2026 (SGT). Copies or caches created during that period could persist. Its scientific and Git records remain in the original archive. This exposure record is distinct from P001.
