# Review and controlled reproduction

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**
**Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**

This package records one exploratory extension authorised on 2026-11-04. It does not authorise another experiment, a final evaluation, publication or a paper revision. Review the existing results first. Do not rerun merely to check that files open.

## Files and evidence

- `PROTOCOL_LOCK.json`: single definition and experiment budget, created before candidate fits.
- `wind_momentum_proxy.py`: four deterministic appended features; no file I/O.
- `test_wind_momentum_proxy.py`: synthetic physics/missingness/leakage-boundary tests.
- `run_development.py`: isolated allowlisted runner; original SQLite immutable read-only; development inputs hash-bound; original raw-data validator never invoked.
- `finalize_review.py`: aggregate/coverage QA and plot, no fitting.
- `prepare_review_pack.py`: explicit review-file whitelist; excludes all row-level datasets, checkpoints, model binaries and caches.
- CSV/JSON results: all horizons, outer folds and regions, selection decisions, input identities, fit/prediction hashes and preservation proof.

The runner imports unchanged project functions from `src/pm25_forecasting/`; this ZIP is **not** a standalone training dataset or complete repository. It requires the original frozen repository code and the two already-audited development CSVs named in `PRESERVATION_BEFORE.json`, plus the original development checkpoint database and safe aggregate/control files. Those inputs are deliberately not redistributed here. Never replace them with raw/mixed-period PM2.5 or final prediction files.

## Commands used (from project root)

Synthetic tests, with no data loading or model fitting:

```powershell
& '.\.venv\Scripts\python.exe' -B -X utf8 -m pytest research_extensions/wind_momentum/test_wind_momentum_proxy.py -q -p no:cacheprovider
```

Recorded authorised experiment invocation:

```powershell
& '.\.venv\Scripts\python.exe' -B -X utf8 research_extensions/wind_momentum/run_development.py --run
```

This performs a mandatory gated preflight, one original FG_WIND runtime witness and exactly 54 candidate inner / 18 candidate outer fits. Existing candidate checkpoints are reused only when their input/parameter hashes agree. Omitting `--run` still reads the development tables and verifies original cached development predictions, but performs no fitting. A fresh run is **not** required for review and remains subject to the user's current authority.

The selected critical Ruff check (`E9,F63,F7,F82`) checks syntax/name errors; no claim of full style or repository-wide test coverage is made. No original scientific pipeline, launcher or full-repository test suite was run: those could invoke data routes outside this scope.

## Interpretation rules

Results are the mean of six equal-region fold macro metrics, with paired candidate-minus-reference deltas. Original FG_WIND and FG0 are cached historical development predictions; they are not refitted scientific replacements. A single witness fit validates the current execution path despite disclosed Python/SciPy patch drift. More feature columns also affect tree split/column-sampling choices; this comparison does not isolate a causal physical mechanism.

No bootstrap, significance test, per-prediction interval, future-wind forecast, extra seeds, SHAP, event evaluation, mapping sensitivity or protected final evaluation was added. All such omissions must remain visible in any later dissertation discussion.

## Local-only outputs

`local_only/candidate_checkpoints.sqlite` contains development row predictions for resumability and fit integrity. It is excluded from the review ZIP, together with any local plotting cache. Keep the local file under the same research-data controls as other development artefacts. This experiment provides no Git staging, push or redistribution authorisation.

R3, the original final FG0 scores, original Wind/Ensemble results and model identities remain frozen. P001 is OPEN. Institutional approval/signatures, RS01 and Git historical remnants are separate unresolved matters. The next action is independent review, not an automatic R4 or Viva revision.
