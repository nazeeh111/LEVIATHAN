# Field protocol, version 1

This is an internal analysis plan. It precedes scoring and model fitting. Archive headers, a few endpoint records and sampling cadence were inspected during source selection. The K14 and Yura diagnostics were already explored. There is no external preregistration.

## Primary test

At each half-hourly report, use its values and a contiguous past spanning 12 reports to estimate the probability that the single highest wave of the future report reaches twice that future report's significant wave height. In symbols, **Hmax ≥ 2 Hs**. The label uses the future denominator. An equivalent formula using today's denominator changes the task. Queensland defines Hs as the average of the highest third in a 26.6-minute record. This is a sea-state risk test. The individual crest time, spatial extent, damage and cause are unknown.

The primary target timestamp is one hour after the issue timestamp. One entire half-hour slot lies between reports. Count from observation time, assuming aligned nonoverlapping half-hour records. Subtract ingestion and decision latency before interpreting any useful lead. No real-time feed is used. Also test three- and six-hour offsets as secondary endpoints. No interpolation. Issue eligibility requires Hs at least 0.50 m at the issue time, plausible finite past wave height and period values, and one continuous 6-hour block on the clock grid. Target quality requires finite ordered heights only. Do not exclude an event for having an inconveniently high ratio.

| Partition | Stations | Years | Permitted use |
|---|---|---|---|
| Fit | Mooloolaba, Gold Coast, Brisbane | 2005–2014 where available | Learn weights, generate and screen expressions |
| Select | Same where available | 2015 | Compare expressions, combinations and baselines |
| Calibrate | Same | 2016 | Probability recalibration and alert thresholds |
| Later | Same | 2017–2018 where available | Secondary chronological check |
| New coast sites | Caloundra, North Moreton Bay, Townsville | 2017–2018 | **Primary transfer test** |
| External | SmartBay, Bantry Bay, Brandon Bay, Ireland | 2021–2022 where available | Secondary check of transport under measurement shift |

A history and its target must stay inside one calendar year. Reserve development results separately from test results. Do not use target-site statistics for normalization, tuning, quantile cutoffs or calibration. All locations at a common time share the same uncertainty block. The number of unseen stations limits any geographic generalization.

## Comparisons

Include constant climatology, a narrow-band Rayleigh maximum given the expected wave count, simple persistence of the relative maximum, regularized logistic regression and nonlinear gradient-boosted trees with access to the history. Compare a generated, interpretable tail model against the baseline chosen by development log loss. Report all baselines, including any that beat the selected one on test. Directional spectra needed for published spectral formulas and a co-located operational forecast feed are unavailable in these summaries. Do not claim leaderboard or state-of-the-art performance.

Report mean log loss as primary, Brier score, calibration, precision–recall and false alerts in units of 48 eligible reports. Use paired time-block uncertainty, main length seven days, with sensitivity to longer blocks. A positive gain means the candidate lowered loss. Require a positive lower 95% endpoint on the primary split, robustness to blocking, and replication in Ireland before claiming transfer. Other comparisons are descriptive. Include a dependence-preserving null test, event grouping, a stricter relative threshold and an absolute maximum threshold of 4 m as checks. Distinguish independent storm risk from repeated detections.

Before looking at test labels, choose thresholds on 2016 for at most one false positive per seven days of eligible half-hour opportunities, with one per day and one per 30 days as sensitivity settings. Count every alert, including consecutive ones. Report precision, recall, false positives and misses. These budgets illustrate costs. No operator has approved them. A quiet model that misses most extremes has failed as a warning service.

## Other evidence

- K14 has no per-row timestamps in the selected release. Compare random-row and purged contiguous splits to expose target dependence. Never count the overlapping rows as independent warnings or equate row offsets with clock time.
- Test phase-resolved forecasting separately on synchronized Japanese gauges. The pilot uses the southern gauge as forecast target, previous 60% for training, next 15% for selecting lags or penalties and last 25% for testing after purging history and leads. Include a single-gauge baseline, direct multi-sensor prediction and a control with misaligned upstream signals. This is one day at one site.
- Simulation results are conditional on stated equations and sensing assumptions. Use randomized phases, controlled changes in nonlinearity and a held-out mechanism challenge. Never mix their scores into the observational totals.
