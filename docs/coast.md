# Does the second buoy see something useful?

**Yes for sea-state prediction at Caloundra. The case for a new physical predictor is weaker.** At a one-hour report offset, root mean squared error fell from 6.774 to 6.527 cm against the best local model selected before the test. A regularized linear forecast using both histories came close at 6.552 cm. The extra information did little to control the cost of 4 m alerts.

[Study design](coast-plan.md) · [Forecast code](../leviathan/coast.py) · [Separate score reader](../verification/coast.py) · [Input manifest](../leviathan/coast-sources.json)

## How much information arrived from the other buoy?

The two stations lie about 13.46 km apart, based on the [historical locations](coast-plan.md). The target is the significant wave height, a summary of the sea. A forecast uses the preceding six hours of reports, including the latest timestamp. The primary forecast runs from North Moreton Bay toward Caloundra. Reverse the direction as a separate comparison.

The proposed predictor estimates how long a wave group near the spectral peak would take to travel the projected distance. It solves the finite-depth dispersion relation at the source. It interpolates earlier remote heights to a nominal departure time where possible and clips that time to the available history. It includes the remaining time discrepancy, alignment with propagation and contrasts with local height and growth. If direction is absent the directional weights vanish. It still gets remote heights and periods. The physical hypothesis here is modest. An earlier change elsewhere may carry information about a later local change. Shared weather or instrument processing could create a similar relationship.

The fitted correction to current height combines 70% regularized linear regression with 30% boosted trees. Competitors see either the local history or both stations directly. Each has all twelve lags plus summaries and measured direction when available. Two timing controls repeat training with older remote inputs. The latest remote sample in the primary comparison is assumed to arrive at the local report time. The historical records do not establish actual transmission latency or a common end time for the measurement intervals.

Fit from May 2013 through June 2014. Use July–December 2014 for model selection, probability calibration and thresholds. Reserve 2015 and 2016 for assessment. Four additional station files supplied these years. Other sites in the same region and later years at these sites had already contributed to other tests. Predictions and decision rules were saved before the scoring pass. Every issue history is available by its nominal issue time. Later issues may legally use what was a previous forecast's target. The sequence shares storms and is highly dependent.

## The primary test

Of 29,199 eligible issues, 29,067 had usable follow-up. The directional model's mean absolute error was 4.767 cm. Relative to the selected local ridge regression, root mean squared error fell by 3.65%, or about 2.47 mm. The corresponding errors were 6.211 versus 6.420 cm in 2015 and 6.845 versus 7.129 cm in 2016.

The table compares squared errors at identical issues. A positive difference favors the proposed model. The intervals resample whole time blocks, 2,500 times, and keep the paired predictions together. There are 105 seven-day and 27 twenty-eight-day blocks with data. These percentile intervals describe sensitivity to which blocks are represented. They assume exchangeability of blocks and do not cover all models and horizons simultaneously.

| Competitor | Reduction in mean squared error (cm²) | 95% interval, 7 days | 95% interval, 28 days |
|---|---:|---:|---:|
| Last report | 7.891 | 7.038 to 8.797 | 6.975 to 8.893 |
| Three-report mean | 12.159 | 9.623 to 14.907 | 9.619 to 15.000 |
| Local ridge | 3.290 | 2.722 to 3.908 | 2.760 to 3.939 |
| Local trees | 5.229 | 4.453 to 6.204 | 4.395 to 6.345 |
| Local blend | 3.324 | 2.801 to 3.944 | 2.832 to 3.969 |
| Remote inputs 6 hours old | 3.198 | 2.603 to 3.948 | 2.662 to 3.959 |
| Remote inputs 30 minutes old | 1.389 | 1.077 to 1.798 | 1.089 to 1.858 |
| Two-buoy trees | 4.575 | 3.883 to 5.454 | 3.800 to 5.639 |
| Two-buoy blend | 0.689 | 0.412 to 0.990 | 0.439 to 0.959 |
| **Two-buoy ridge** | **0.336** | **−0.033 to 0.740** | **0.012 to 0.711** |

The planned sensor test passes. The planned representation test requires both lower endpoints to be positive against every direct two-station method. The seven-day comparison against paired ridge fails that test. The means favor the directional model even at the shorter offset, but this dataset cannot isolate the hypothesized mechanism.

## Other offsets and the reverse direction

All errors below are root mean square in centimetres. The local column uses the model selected separately for each task on the 2014 calibration period. The same scored issues are used within each row. Local choices at Caloundra are ridge for 0.5 and 1 hour, then the blend. North Moreton Bay uses trees throughout.

| Receiver | Offset | Scored | Local | Directional | Paired ridge | Paired blend | Remote 6 h old |
|---|---:|---:|---:|---:|---:|---:|---:|
| Caloundra | 0.5 h | 29,102 | 5.698 | 5.548 | 5.560 | 5.599 | 5.712 |
| Caloundra | 1 h | 29,067 | 6.774 | 6.527 | 6.552 | 6.579 | 6.767 |
| Caloundra | 2 h | 29,040 | 8.941 | 8.631 | 8.669 | 8.666 | 8.937 |
| Caloundra | 3 h | 29,022 | 10.839 | 10.530 | 10.620 | 10.568 | 10.857 |
| North Moreton Bay | 0.5 h | 29,179 | 5.933 | 5.661 | 5.681 | 5.677 | 5.760 |
| North Moreton Bay | 1 h | 29,160 | 7.138 | 6.882 | 6.871 | 6.839 | 7.001 |
| North Moreton Bay | 2 h | 29,154 | 9.690 | 9.336 | 9.265 | 9.189 | 9.555 |
| North Moreton Bay | 3 h | 29,148 | 11.964 | 11.534 | 11.408 | 11.305 | 11.872 |

The direct blend wins the reverse 1, 2 and 3 hour comparisons. All eight tests reuse two records. Their 232,872 scored outputs do not represent that many independent forecasts.

## Did the signal buy a warning?

The secondary question is whether the **maximum** in the target report reaches 4 m. An absolute 4 m wave need not be a rogue wave relative to its sea state. The 2014 calibration period had just two positive reports at Caloundra and 15 at North Moreton Bay. Each method chose a cutoff allowing at most one false report alarm per 336 scored half-hour issues in calibration. For the test we divide false plus unresolved alerts by all eligible issues and multiply by 336. An eligible week is a count of opportunities. Calendar coverage has gaps.

| One-hour forecast | Hits | False | Unresolved | Burden per 336 | First reports hit |
|---|---:|---:|---:|---:|---:|
| Caloundra, directional | 94 / 95 | 384 | 7 | 4.50 | 10 / 11 |
| Caloundra, local ridge | 94 / 95 | 370 | 7 | 4.34 | 10 / 11 |
| Caloundra, paired ridge | 94 / 95 | 377 | 6 | 4.41 | 10 / 11 |
| North Moreton Bay, directional | 103 / 111 | 140 | 1 | 1.62 | 7 / 13 |
| North Moreton Bay, local trees | 108 / 111 | 457 | 1 | 5.27 | 10 / 13 |
| North Moreton Bay, paired ridge | 97 / 111 | 66 | 1 | 0.77 | 4 / 13 |

Only 19.7% of resolved Caloundra directional alerts were correct. All 15 Caloundra rules exceeded the illustrative budget. Grouping scored positive targets less than or equal to six hours apart gives eleven clusters. “First” means the first *observed eligible positive target* per cluster. A high sea can already be present at issue, and missing reports can hide earlier exceedances. For a stricter problem with a required quiet history see [the onset trial](forecast-trials.md).

## Check the result

~~~sh
python -m leviathan fetch coast --raw work/raw
python -m leviathan run coast --raw work/raw --out runs/local
python -m leviathan verify coast --raw work/raw --out runs/local --proofs
~~~

The paired [checker](../verification/coast.py) rebuilds eligible times from the four original files, validates the saved predictions against the run manifest and recomputes errors, alert counts and probability scores. The [receipt](../verification/coast-receipt.json) records support sizes and event counts. The independent calculation shares the source records. A genuine external test should fix operating costs with an operator, record message arrival times, include wind and spectral baselines and reserve different storms and geography.
