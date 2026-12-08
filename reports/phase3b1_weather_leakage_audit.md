# Phase 3.3B-1 Weather Leakage Audit

## Result

**PASS.** All generated hour-end checks have zero violations; all executable feature groups use identical PM2.5 issue/target row hashes; two exhaustive raw builds are byte-identical; 108 pytest and 108 unittest tests plus Ruff, compilation, dependency, and Git-diff checks pass.

- Hour convention: Asia/Singapore, left-labelled `[H,H+1)`.
- Hour end must satisfy `weather_hour_end <= issue_time - 2h`.
- Every contributing native timestamp must satisfy `observation_time <= issue_time - 2h`.
- Every contributing update must be nonnegative and `<= issue_time`.
- Missing, malformed, negative, and post-issue updates fail closed.
- Latest eligible duplicate version is chosen as of issue time; unresolved latest conflicts become NaN.
- Of 171 source conflict groups, 166 had an eligible as-of value and 5 were unavailable at issue time; 10 post-issue correction candidates were rejected and no physical row-order rule was used.
- Station-hour minimum: 30 eligible native readings/pairs.
- Region-hour minimum: two valid stations.
- Weather missingness does not change PM2.5 issue/target rows.
- Inner and outer horizons use a shared six-hour embargo; outer validation is not used for parameter selection.
- Folds are restricted to validation_fold_01 through validation_fold_06.
- Raw weather remains ignored/untracked and the final PM2.5 holdout is sealed.
- The raw PM2.5 SHA-256 remains `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.

Machine-readable evidence is in the feature and nested-split manifests plus the hour-boundary, duplicate, lineage, coverage, and group-specification tables.
