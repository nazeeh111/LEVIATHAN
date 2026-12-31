# Can we learn where to read an archive?

This is an exploratory follow-up to the [four-reading comparison](sampling-trial.md). A natural cubic spline won there. We have seen the scores on all five original files. The new retrieval test uses two additional wave records already used by LEVIATHAN for forecasting but never previously scored for this retrieval task. The files are disjoint in time from the development file. They supply no evidence about real-time alerts.

## Frozen questions

1. For each 101-row block, initially show positions 0, 4, 8, ..., 100. Recover four more actual readings. Each choice may depend on earlier answers in the same block. Can a design chosen on a single development day reduce mean absolute error in the measured maximum complete wave compared to the strongest previous method, the natural cubic spline? Keep exactly the previous upcrossing and complete-wave convention.
2. How does any gain change on a 1 Hz ultrasonic gauge, when the initial samples are four seconds apart? Count the blocks with no initially observed complete wave separately. Keep any failure under this change of instrument and cadence.
3. Are apparent gains due to a different strategy for selecting samples, or merely fitting a different curve? Retain the natural cubic spline, the no-request estimate, a covariance-based conditional mean, a variance-only policy, and an uncertainty-aware policy using the same conditional model.

## Development, selection and tests

Use the first 60% of the 1 February 2020 Brisbane displacement rows to estimate a stationary normalized covariance at lags 0 to 100. Use no later rows for estimating it. Select from a small, explicitly enumerated library of acquisition rules on complete disjoint blocks beginning at 70% of the development file. The gap between training and validation exceeds two hours. Rank by mean absolute height error with four reads. Break ties by the published order. Use the full validation population including failures, conditioning only on an initially visible complete wave. No learned estimate counts as a measured height. No test file will be read by the search.

Freeze the chosen procedure before running the following external retrieval tests. Score disjoint 101-row blocks beginning at the first sample, using only complete blocks with an initial positive complete wave. The primary comparison is the six-hour EWDM Spotter record sampled at 2.5 Hz. The stress test is the third Yura elevation channel, the reference used by the earlier 1 Hz study. Use the original heave and zero level, the original record order, and round elevations to nanometres. Use nominal cadences after existing timing checks. The learned predictor is a model of successive row indices. Do not resample the test records or estimate a covariance from hidden test readings.

Use the original natural cubic spline policy as reference. Report absolute errors in metres, fractions of blocks won, lost and tied and mean paired differences. Group contiguous blocks by their original index divided by 25, rounding down. Provide a paired interval by 10,000 ordinary resamples of these groups with seed 20261230. This is a sensitivity to these groups, with no claim of independence of gaps, weather or sea states. Also report the maximum-error tail, the signed measurement error and hits, false calls and misses at 5% above the initial estimate. Keep the other five records separate if revisited.

The trial is internal. The plan has no external timestamp. A simultaneous victory over scientific forecasting systems, a result about new storms or a physical precursor would require different evidence. All original observations, fitted input arrays, per-block labels and individual requests stay out of the public repository.
