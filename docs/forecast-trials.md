# A warning is only useful before it is needed

## Main result

**The relative-height warning failed.** A compact symbolic model predicted one-hour-ahead risk in held-out buoy records at their observed event rate. On three new Queensland sites it lost to the selected logistic comparator, and at the weekly calibration budget it missed 4,238 of 4,261 positive windows. Its probability score improved relative to the logistic model in Ireland but its calibration broke there. It issued zero alerts at the same threshold.

This test concerns the maximum wave **in a future record** relative to that record's reported significant height. It does not identify a particular crest. A second test asks whether a wave reaches an absolute threshold of 4 m. That ranking problem was much easier, yet the model often alerted after the first high wave.

## Evidence boundary

Read the [original analysis plan](protocol.md), [data manifest](../leviathan/sources.json) and [archive notes](data.md). This was an internal retrospective study. The data come from independently collected field observations retrieved via public mirrors. We verified the bytes used, not the original calibration or every archive revision. Published sea-state methods often use a full spectrum, directional spread, radar or operational hindcasts. Those inputs are unavailable in the main comparison. These results establish no performance claim against operational systems.

| Role | Time | Windows | Relative extremes |
|---|---|---:|---:|
| Fit | 2005–2014 | 451,454 | 19,580 |
| Choose | 2015 | 33,598 | 1,348 |
| Calibrate | 2016 | 49,317 | 2,116 |
| Later years | 2017–2018 | 91,752 | 4,204 |
| New sites | 2017–2018 | 81,237 | 4,261 |
| Different archive | 2021–2022 | 22,962 | 183 |

Each issue uses twelve consecutive half-hour reports, with current significant height of at least 0.50 m. The future record must have finite, ordered heights. Four variables enter the candidate generator. They are the significant height Hs, maximum height Hmax, mean zero-upcrossing period Tz, and peak period Tp. A year boundary cannot be crossed by the feature history or target. Timing checks exclude histories with missing measurements. The pipeline never interpolates them. The two stations in 2015 are Gold Coast and Mooloolaba. Brisbane also contributes to the fit and to calibration. The three new sites are Caloundra, North Moreton Bay and Townsville. Their simultaneous reports can come from the same weather system.

The primary timestamp gap is 60 minutes. With consistently labelled 26.6-minute Queensland records this suggests a minimum separation near 33 minutes between the end of the source record and the beginning of the target, before telemetry and compute delays. It is not a measured warning time. Different reporting windows and quality-control procedures can change this relationship in Ireland. The primary label requires Hmax at least twice the concurrent Hs. The strict threshold is 2.2 times. Windows below 4 m can qualify in a modest sea.

## How the candidate was chosen

The engine combines six dimensionless quantities, six time operators, and selected pairwise products, for 531 expressions. Count per record is estimated as 1,596 seconds divided by Tz. Two expressions subtract or divide out the effect of more opportunities under a Rayleigh-tail approximation. The period ratio and slope scale approximate ideas used with spectra and cannot replace measured crest–trough correlation.

A greedy logistic search chooses up to ten terms by normalized training residual association. It screens 48,000 uniformly sampled fitting histories, fits weights on all fitting rows, and selects a prefix using 2015 log loss plus a penalty of 0.000002 per term. No balancing is applied. Each comparator and the selected formula receive a separate monotone log-odds recalibration on 2016. Reversal falls back to the calibration base rate. All 2017–2018 and Irish scores use frozen features, weights, calibration and cutoffs.

The selected equation used **two** terms. More variability in zero-crossing periods and a higher recent mean maximum-to-significant ratio both raised estimated odds. In approximate form the log odds are

~~~text
-3.13766 + 0.12660 × z(spread of log count) + 0.15537 × z(mean relative maximum)
~~~

The spread and mean are computed across the twelve reports. Each z subtracts the training mean and divides by the training standard deviation, then clips at five in either direction. The period term is unchanged if a fixed duration other than 1,596 s is used in the log count. These are conditional associations. They do not establish a physical mechanism.

## Comparators and proper scores

The reference baseline was chosen on 2015 probability loss before recalibration. Report all comparisons, including a better test-set model. Log loss is in natural-log units per eligible window. A smaller value means fewer overconfident mistakes. Brier score is the mean squared probability error. Average precision summarizes how well the highest risks rank actual events.

| New-site method | Log loss | Average precision | Hits | False alerts |
|---|---:|---:|---:|---:|
| Gradient-boosted history | 0.20330 | 7.12% | 31 | 369 |
| Logistic history | 0.20344 | 7.11% | 36 | 390 |
| Calibrated Rayleigh maximum | 0.20382 | 7.54% | 789 | 7,639 |
| Generated equation | 0.20538 | 6.30% | 23 | 223 |
| Persistence of the last ratio | 0.20648 | 5.51% | 17 | 262 |
| Constant rate | 0.20671 | 5.25% | 0 | 0 |

Thresholds were fitted separately in 2016 to allow at most one false alert per 336 eligible opportunities. Ties at the first inadmissible risk are excluded. The same budget is **not** enforced in the test sets. Different counts of false alarms make the hit totals unsuitable for a fixed-cost ranking. In particular, calibrated Rayleigh issues over 4.5 false alerts per eligible day at those new sites. The instrument also reports one-per-day and one-per-30-days nominal settings and uncalibrated Rayleigh probabilities.

With a positive number meaning lower loss for the equation, the paired gain against logistic regression was −0.001935, with a 95% seven-day block interval of −0.002283 to −0.001587. The later-year interval crossed zero. Irish gain was +0.005225 with an interval of +0.004505 to +0.005978, yet mean predicted risk there was 3.25% against 0.80% observed. The Irish test is a transport stress test with different instrumentation and height conventions. It cannot rescue the primary test.

Intervals use 2,500 resamples of whole clock blocks, grouping all sites in a block together and recomputing ratios of summed differences to summed window counts. The output includes 14- and 28-day sensitivity intervals. These are conditional on the fitted model, locations and archived periods. They do not account for uncertainty from refitting or support inference to an ocean of independent sites. In a 399-draw within-site-year shift diagnostic, all surrogate associations fell below the original on the main split. Shifts are over eligible reports, which can have gaps. Seasonality can violate exchangeability. A measurable association can still have negligible decision value.

## Fronts, repeated detections and first warnings

Counting every flagged window makes a long storm look like many successes. Under the original plan, a new cluster starts after more than six hours without another **positive eligible** target at that station. A hit must forecast a positive slot. A first-slot hit must forecast the first such target. Missing reports can alter these groupings.

- The relative-height equation caught 19 of 2,241 clusters at some point and eight first slots. A high proportion of missed windows remains even after grouping.
- On the separate absolute 4 m target, boosted trees flagged 148 of 406 positive windows with 38 false alerts. They intersected 11 of 53 clusters. They hit **zero** first slots. One successful alert for a later slot was issued half an hour before its cluster's first positive report, three at the first positive time and 144 later. The generated equation hit 140 windows, 12 clusters and also zero first slots.
- This motivates the [separate onset protocol](onsets-plan.md), which requires a documented calm interval and asks for an alarm one to three hours before the first exceeding report. Cluster starts under the original definition and onsets under that protocol differ.

## A first-exceedance test

We fixed a new candidate and tested it on an earlier archive that the first protocol excluded. This reverses the direction of time. These predictions could not have been available in 2001–2004. The held-out period tests transport across years at the original locations. The other three partitions were already known from the previous study.

The new predictor uses a simple identity. After six calm hours, a first exceedance at offsets two through six requires **both** a quiet next report and a maximum of at least 4 m within six reports. Subtract the probability that all six stay below threshold from the probability that the first stays below. Divide both maxima and the threshold by the current significant wave height. Extra-randomized trees learn partitions from one set of training years and estimate the two cumulative distributions together on disjoint years. Reverse the sets and average. A small smoothing count avoids exact zero probabilities.

Use 382,360 complete fitting histories, recalibrate on 2015 and fix alert thresholds on 2016. An alert locks out a station for six hours. Each method gets its own threshold. An onset requires a first 4 m report after 12 complete subthreshold reports. An alert for which the first exceedance occurs in half an hour is too late. An unresolved gap costs a false alert. Measured lead runs to a report timestamp, without an assumed transmission time. Scores use complete follow-up. Warnings also count where follow-up was lost.

| 2001–2004 | Hits out of 437 | False or unresolved | False per eligible week | Log loss |
|---|---:|---:|---:|---:|
| Paired distributions | 201 | 381 | 0.920 | 0.04525 |
| Boosted history | 194 | 389 | 0.939 | 0.04480 |
| Direct logistic | 187 | 391 | 0.944 | 0.04552 |
| Current significant height | 178 | 398 | 0.961 | 0.04812 |
| Persistent Rayleigh sea | 190 | 398 | 0.961 | 0.04885 |

Of 139,151 possible issues, 122,154 had complete follow-up. There were 412 onsets with any eligible issue time. The paired model caught 46.0% of all onsets with 34.5% precision. Its 201 hits divide into 56, 47, 45, 29 and 24 at nominal offsets of 1, 1.5, 2, 2.5 and 3 hours. The cost count includes 47 late and 35 unresolved alerts. Log-loss gain against the selected tree baseline was −0.000444. The seven-day interval ran from −0.001018 to +0.000097 and the 28-day interval from −0.000910 to +0.000018. **The candidate failed its test.** Seven more observed hits do not establish a reproducible advantage.

On later years at known locations it reached 115 of 255 starts with 1.05 false alerts per eligible week. At the three new Queensland sites both the candidate and boosted history reached 21 of 51 with 58 false calls. In Ireland the paired model caught 29 of 58 at 1.85 false alerts per eligible week. This drift matters for any proposed operating point. The one-per-week calibration criterion was an illustration.

An [independent threshold checker](../verification/alerts.py) enumerates every 2016 cutoff, updating the earliest permissible alert schedule after each insertion. The primary implementation stops only when even a hit on every reachable onset cannot offset the number of alerts already scheduled. The number of accepted alerts is monotone under adding candidates because earliest-first scheduling maximizes the cardinality of equal-length non-overlapping intervals. The false count alone can fall.

## The overlap trap

The K14 release contains 1,048,575 rows of rolling predictors and ten-minute targets. Adjacent targets correlate at 0.9922. The 18,008 positive rows form 295 contiguous runs. A run can split or merge physical events. The release lacks the timestamps needed to turn a row gap into a known lead.

For the same 20,000 queries in the final fifth, a ten-neighbor estimator achieved 0.9549 average precision with random donors from outside the query set. Using only earlier donors, separated from the final fifth by 4,096 rows, gave 0.0185. Both arms use 200,000 donors. A logistic model of crest–trough correlation alone scored 0.0377 in this purged comparison. Distribution drift and proximity can both affect that contrast.

A second test uses query islands in 128 equal row strata distributed across the whole release. Removing neighborhoods from each stratum dropped average precision from 0.8813 to 0.0201. The smallest ordinal distance to a selected donor rose from 1 to 1,542. This strengthens the proximity explanation. Neither donor experiment is a deployment forecast, and it does not demonstrate a flaw in any named published method.

## A second hypothesis and its failure

A [follow-up experiment](followup.md) tested whether sharing information across seven thresholds would stabilize the tail. Models learned on 2017, calibrated on 2018 and were compared on 44,473 reports from known Queensland sites in 2019. Log loss was 0.20121 for the pooled model against 0.20107 for the direct fit, 0.20168 for boosted trees and 0.20412 for the original frozen equation. Pooling lost to the matched direct fit with both seven- and 28-day blocks. The site-aware refit also uses newer data, so the comparison cannot identify which change helped. Pooling failed its test.

## Minimum information for an alert

Let p denote prevalence, r the desired recall and f the conditional false-positive rate. For a binary decision, the mutual information with the event is the binary entropy of the overall alert rate, less the average entropy left at each event state. With h denoting binary entropy in bits, this equals

~~~text
h(p r + (1−p) f) − p h(r) − (1−p) h(f).
~~~

For a target minimum recall and a false-positive ceiling below that recall, the least information occurs at the minimum recall and maximum permitted false-positive rate. Otherwise an independent alert can meet the constraint and the minimum is zero. The instrument evaluates this requirement at the empirical prevalence. By data processing, the measurements must contain at least this much relevant information for such a rule to exist. No fitted model score is an upper bound on that available information. The calculation treats each report as a single opportunity and ignores clustered costs.

Full definitions, including tests at 3 and 6 hours, are in the exported study. Each model record contains thresholds, calibration coefficients and a synthetic example evaluated with the fitted equation. Native replay inputs remain with the local study. Source methods and context are listed in [the frontier notes](frontier.md).
