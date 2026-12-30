# An onset trial after the window forecasts

A model can rank 4 m windows well while recognizing storms that are underway. In the first unseen-site benchmark the tree model found 148 positive windows under the nominal weekly budget and no first positive in 53 six-hour-separated clusters. This motivated a separate fixed test.

## Scope before fitting this extension

Keep a drop in information and a drop in forecast performance distinct. Use Queensland observations from 2005–2014 to train, 2015 to recalibrate probabilities and select a statistical comparator, and 2016 to set thresholds. Do not optimize on later years. Assess on a previously excluded, earlier archive from 2001–2004 at the same three stations. Its cadence and continuity counts were checked, and isolated file boundary values may have been seen. This is a reverse-time test of transport to a held-out historical period. The model could not have run then. Also describe the forward 2017–2018 records and the Irish archive. Those were already used in the previous study. This internal plan does not constitute prospective registration.

## Event and clock

- An onset is a report with a wave of 4 m or higher following 12 consecutive subthreshold reports. Count every such onset in the year with a complete prior height record. An opportunity requires 12 reports including now with complete valid heights and periods, no such exceedance, and current Hs of at least 0.50 m.
- Warn for the first onset at an offset of 2 through 6 half hours. A hit at offset 1 is too late for the promise and counts against the rule. Report nominal offset (1–3 h). Report timestamps measure neither telemetry delay nor time to individual crest.
- Evaluate within calendar years. Omit the last six potential issues of the year by clock, independently of the values. A warning suppresses further warnings at the station for six hours. A later data gap never vetoes an issue. Treat unscorable alerts as false in a conservative cost tally. Use only complete follow-up for scoring probabilities.
- Measure coverage, distinct onsets, hit count, recall, false alerts per seven days of eligible half-hour opportunities, precision and lead distribution. Separate all counted onsets from those with at least one eligible warning time. Choose the threshold with the most hits in 2016 at no more than one false alert per eligible week, then fewer false alerts, then the higher threshold. Evaluate the same frozen policies everywhere.

## Hypothesis and baselines

Learn two normalized maxima per training sample. Let U be next report's maximum divided by today's Hs and V the maximum over all six following reports divided by today's Hs. At threshold a = 4 m divided by today's Hs, the desired probability is the conditional CDF of U at a minus the conditional CDF of V there, using strict less-than in both. V is always at least U. A single model can borrow information from non-events without a parametric tail assumption. Estimate conditional distributions in honest tree leaves. Learn partitions and distributions on disjoint sets of whole fit years and reverse the roles.

Compare to present Hs, an independent-wave Rayleigh maximum with persistent sea state, direct regularized logistic regression and gradient boosting on the six-hour history. Choose the benchmark with the lowest calibrated 2015 log loss. Use paired differences in log loss with seven- and 28-day common time blocks. Report stronger alternatives even if not selected. Require positive lower interval endpoints on the earlier holdout and no decline in onset recall or breach of the false alert budget there before claiming an advantage. This is a model exercise with no agreed operational cost or authorization to issue warnings.
