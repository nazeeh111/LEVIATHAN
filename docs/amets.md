# The price of a fresher reading

**Five minutes changed the forecast in one direction only.** When forecasting significant wave height at AMETS Berth B an hour after a local report, waiting five minutes for the other station reduced root mean square error from 17.020 to 16.764 cm. At Berth A the wait changed no input and no prediction. In an exploratory warning test at B, waiting caught one more onset but moved the rule outside its illustrative false-alert budget.

[Study plan](amets-plan.md) · [Two archived sources](../leviathan/amets-sources.json) · [Experiment](../leviathan/amets.py) · [Independent reader](../verification/amets.py) · [Timing rule](../leviathan/deadline.py)

## What changed?

The Atlantic Marine Energy Test Site has [two areas](https://www.oceanenergyireland.com/test-facilities/atlantic-marine-energy-test-site/) off Ireland in about 100 and 50 m of water. The archived buoy coordinates are about 11 km apart. Through most of March 2022, the outer station A reported around minutes 22 and 52, while B reported at 02 and 32. A then changed to around 05 and 35. When B issued a report, the latest A observation went from about 10 minutes old to about 27 minutes old. Waiting just five minutes could now bring in A's **next** observation.

The two [Marine Institute](https://erddap.marine.ie/erddap/tabledap/IWaveBNetwork30Min.html) station files report UTC times. They contain no usable maximum wave height. The target is a sea-state summary, the reported significant wave height, at the closest timestamp within two minutes of one hour after the local reference. No clock information here establishes reception time, processing delay, averaging-window boundaries or lead to a particular wave. We simulate ordered availability at archive timestamps.

## Fixed comparison

Train through December 2021. Choose the local and paired predictors on January and February 2022 using the immediate cutoff. Freeze their coefficients. Two rules predict the same target with identical local information. One issues at the reference time. The other issues five minutes later, using remote reports through that later deadline. The forecast horizon to the nominal target falls from 60 to 55 minutes. A missing remote history triggers the frozen local fallback. A gap in the *future* does not veto an issue. The [checker](../verification/amets.py) reconstructs local and remote history support, including gaps and split boundaries, from the two raw files. It reproduces 78,350 remote deadlines and 36 forecast settings for each receiver.

Two details qualify the original plan. The regressions fit **change** from current local height and add the height back, which centers the regularization on persistence. Travel features use the observed age of the remote input and the **nominal** target at 60 minutes. The true target timestamp is unknown at issue. Seven scored A targets and 35 B targets differ from nominal by one or two minutes. The direct-height sensitivity test below retains the same split and fallback.

Both calibrations picked the mean of three local heights and a paired ridge regression with direction and propagation features. These use the approximate finite-depth group speed at the source, the component of separation along the incident direction and height differences. At a one-hour horizon a nominal departure is often after the latest available measurement, in which case the last measured height is used. A comparison with both raw histories guards against interpreting a shared signal as a measured wave travelling between the two stations.

| March–August 2022 | B, the primary receiver | A, reverse direction |
|---|---:|---:|
| Eligible issues | 8,272 | 7,398 |
| Scored reports | 8,243 | 7,310 |
| Remote histories changed at +5 min | 6,134 | 0 |
| Local fallback, immediate → +5 min | 1,024 → 959 | 26 → 26 |
| Median remote time, immediate → +5 min | −27 → +3 min | −3 → −3 min |
| Immediate error | 17.020 cm | 18.961 cm |
| Error after five minutes | **16.764 cm** | **18.961 cm** |
| Mean absolute error after five minutes | 11.954 cm | 13.198 cm |
| March error, immediate → +5 min | 22.807 → 22.753 cm | 27.489 → 27.489 cm |
| April–August error, immediate → +5 min | 15.561 → 15.240 cm | 16.320 → 16.320 cm |

Medians use available remote histories and are signed relative to the local reference. Errors are root mean squares unless stated otherwise. The primary reduction is 1.50%, about 2.56 mm. Season, timing, instrument changes and storm population are confounded across months. The claim rests on the same-issue comparison.

## The stronger alternatives matter

Positive entries below favor the five-minute paired rule at B. The unit is cm² of reduced mean squared error. The intervals use 2,500 paired time-block bootstrap draws. There are only 27 nonempty seven-day blocks and seven 28-day blocks. These describe block sensitivity, without adjustment for multiple secondary comparisons.

| Comparator | Mean | 95% interval, 7 days | 95% interval, 28 days |
|---|---:|---:|---:|
| Same model issued immediately | 8.63 | 5.53 to 12.13 | 5.72 to 10.87 |
| Remote data held back 30 minutes | 16.69 | 10.87 to 23.04 | 12.94 to 20.31 |
| Selected local three-report mean | 44.73 | 26.28 to 63.44 | 24.99 to 68.93 |
| Local blend | 9.40 | −1.54 to 20.33 | −2.93 to 23.20 |

The primary waiting criterion passes. The distinct requirement to beat **every** local method and the stale control fails at B because the comparison with the local blend is inconclusive. At A, the two-site strategy passed that secondary criterion, while no waiting gain was possible. The best observed five-minute model at B was the blend of ridge and trees using both raw histories at 16.5895 cm. The directional blend reached 16.5910 cm. Both were stronger than the model selected on winter calibration. The full methods table is in **Forecast trials → Irish timing**.

An important post-test comparison changes the decision. At B the **immediate two-buoy blend** reached 16.7673 cm, nearly the same as the selected delayed rule at 16.7642 cm. The delayed rule's mean squared advantage of 0.102 cm² has a 28-day paired interval from −5.71 to 6.54 cm². Waiting improved the selected method on this archive. The evidence does not establish that an operator should wait instead of changing models.

## A signal is not automatically a useful alert

After twelve local records with significant height below 3 m, count a hit if the next half-hour report stays below 3 m and the one-hour report reaches at least 3 m. An exceedance at the intervening report is too early for that promise. The chance to act before a large *individual wave* is unknown. Thresholds allow one false or unresolved call per 336 eligible issues in calibration. Calibration had only six eligible starts in 377 opportunities at B and five in 265 at A. That allowed one false calibration alert at B and zero at A.

| B at the one-hour target | Hits | Misses | False or unresolved | Burden per 336 |
|---|---:|---:|---:|---:|
| Selected paired rule, immediate | 5 | 22 | 17 | 0.920 |
| Same rule, +5 min | 6 | 21 | 20 | 1.082 |
| Directional blend, immediate | 6 | 21 | 17 | 0.920 |
| Raw-history blend, +5 min | 5 | 22 | 15 | 0.811 |
| Raw-history ridge, +5 min | 5 | 22 | 14 | 0.757 |

Compared with immediate directional ridge at B, waiting added one correct call and six false calls, and removed three false calls. The immediate directional blend matched the delayed rule's six hits for fewer false alerts. There were 6,211 eligible issues at B with 6,177 verified outcomes. At A the chosen method made no calls in either condition and missed all 32 eligible starts. Comparisons based on a few events can change sharply with individual storms. This is an engineering cost example. It has no authority to trigger warnings.

## Follow-up after the test

### Which signal is doing the work?

Of 6,134 changed histories at B, 6,069 replaced an older usable history. The 6,059 such issues with measured outcomes contributed 8.378 cm² of the 8.633 cm² total improvement. Regaining a missing remote history contributed only 0.255 cm². In 7,310 of the 7,313 usable delayed histories the plane-group feature simply took the latest height. At A this happened every time. The nominal departure time usually lies beyond the available observations.

The [ablation](../leviathan/ablate.py) refits a set of simpler models with the same training periods, ridge penalty and fallback. All rows retain the entire local design. Root mean square errors below are in centimetres at B.

| Paired model | Immediate | Five-minute wait |
|---|---:|---:|
| Original directional ridge | 17.0198 | 16.7642 |
| Same features, fit future height directly | 17.2053 | 16.9622 |
| Only the latest remote height added | 17.0186 | 16.9363 |
| Remote heights, periods and trends without remote direction or travel time | 16.9493 | 16.7091 |

The simpler model without remote direction gained 8.08 cm² from waiting. Its seven-day interval is 5.09 to 11.64 cm² and its 28-day interval is 5.24 to 10.38 cm². The direct comparison between this model and the original directional ridge at five minutes is inconclusive under seven-day resampling. This revisits the same observations and supplies no evidence that the estimated travel direction or time is essential. See the [complete ablation](../verification/ablate.json).

### A three-minute transmission lag removes most of the gain

In the data, 6,095 changed histories at B ended exactly three minutes after the reference report. Assuming a constant delivery lag on remote reports only, choose the most recent available history at the immediate or delayed deadline. Measure the maximum allowed age from that deadline. All required histories are already in the sealed comparisons or use the same local fallback. No prediction or threshold was refitted. The [replay](../leviathan/delivery.py) refuses a missing history. See the [record of both directions](../verification/delivery.json).

| Assumed delivery lag at B | Changed histories vs original immediate | Delayed error (cm) | Reduction vs same-lag immediate (cm²) | Hits / false |
|---|---:|---:|---:|---:|
| 0, 1 or 2 minutes | 6,134 | 16.7642 | 8.633 | 6 / 20 |
| 3 minutes | 39 | 17.0127 | 0.239 | 5 / 16 |
| 4 minutes | 2 | 17.0202 | −0.015 | 5 / 17 |
| 5 minutes | 0 | 17.0198 | 0 | 5 / 17 |

The immediate B forecast is unchanged across these scenarios. At three minutes the seven-day interval for the gain spans −0.018 to 0.643 cm². A small timing change can erase the practical reason to wait. The archive has no delivery logs to support a choice among these scenarios.

### Release as soon as the input is known

The five-minute forecast needs the identity of the latest remote report at the deadline. That identity can sometimes be determined earlier. Assume ordered, immediate delivery at integer clock ticks and an enforceable minimum gap of $g$ ticks between consecutive remote reports. Fix deadline $d$. At each tick, process arrivals before deciding. If the last received timestamp is $r$ and $r+g>d$, issue immediately with that report. Otherwise wait for an arrival or the deadline. A report at exactly the deadline counts.

This is the earliest universally correct rule for identifying the last report under these assumptions. If $r+g>d$, a later report by the deadline is impossible. If $r+g\le d$ and the current tick is earlier than $d$, silence through the deadline and one more arrival exactly at $d$ are both compatible with the observed prefix. With no prior observation the same two continuations are possible. A particular model might have an unchanged prediction even when the report identity differs. The optimality argument concerns identity alone.

Use the final cutoff when testing history age, even for early releases. At a **hypothetical 20-minute minimum gap**, the [replay](../verification/waiting.py) returned the same history or fallback on all 15,670 issues.

| Receiver | Release immediately | Wait 1 or 2 min | Wait 3 min | Wait 5 min | Mean wait |
|---|---:|---:|---:|---:|---:|
| B | 1,143 | 40 | 6,918 | 171 | 2.62 min |
| A | 6,267 | 0 | 0 | 1,131 | 0.76 min |

The observed minimum gaps of the contributing remote feeds were 28 and 27 minutes respectively in the test period. An observed gap does not guarantee future spacing or delivery. This result reuses the original test period after inspection. The full-cutoff predictions are unchanged, so the same scores apply. A live decision would also have to account for network delay, delayed or out-of-order arrivals, future changes of cadence and the recipient's cost of waiting. The [finite-stream test](../tests/test_deadline.py) exhausts short possible continuations, including the equality boundary.

## Verify

~~~sh
python -m leviathan fetch amets --raw work/raw
python -m leviathan run amets --out runs/local --raw work/raw
python -m leviathan verify amets --out runs/local --raw work/raw --proofs
~~~

For a separate seal and score pass use the two commands below in a fresh local study folder.

~~~sh
python -m leviathan.amets seal --out runs/irish --raw work/raw
python -m leviathan.amets score --out runs/irish --raw work/raw
python -B verification/amets.py runs/irish work/raw
python -B verification/waiting.py runs/irish work/raw
python -m leviathan.delivery runs/irish work/raw
python -m leviathan.ablate runs/irish work/raw
~~~

The [scoring receipt](../verification/amets-receipt.json) covers 78,350 deadlines and 36 forecast settings per receiver. The [release receipt](../verification/waiting-receipt.json) checks report selection. Neither is a new set of observations.
