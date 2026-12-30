# The last observation sets the clock

**A five-second row shift can point into the past.** In two specific public example bursts, 306 of 408 such targets precede the latest heave supplied to the array reconstruction. Clock alignment also changes the scientific question. Once every method gets information only through a common time, how much do the other buoys help?

## Scope

This is a reproducible analysis of the [SWIFT example files at revision 40dfbaa](https://github.com/SASlabgroup/TheNextWave/tree/40dfbaa22df000e56b558c2512d09d52c35f64ad), downloaded as ten [pinned inputs](../leviathan/array-sources.json). These are two short September 2022 recordings from a four-buoy array off Portugal. The data support a finding about **these examples**. They do not establish how any paper was scored, how an operational service works, whether the time shifts helped or hurt performance, or which observations were influential. A later observation in the calculation is enough to invalidate a strict forward interpretation, regardless of influence.

The [original loading code](https://github.com/SASlabgroup/TheNextWave/blob/40dfbaa22df000e56b558c2512d09d52c35f64ad/loadSWIFTTemporalData.m) uses the elapsed time attached to heave samples. The [example script](https://github.com/SASlabgroup/TheNextWave/blob/40dfbaa22df000e56b558c2512d09d52c35f64ad/example3DPredictionAlgorithm.m) forms windows using common row indices. Our audit concerns the actual stored inputs and measured verification targets. It does not infer hidden deliveries or assume the common prediction time column is absolute UTC.

## Reconstructing time twice

A device's microsecond counter starts when that device powers up. SBG's [time guide](https://support.sbg-systems.com/sc/hp/latest/operating-handbooks/general-configuration/time-synchronization) and [message definitions](https://developer.sbg-systems.com/sbgECom/5.4/binary_messages.html) document the UTC correspondence, ship motion and GPS message times. The device uptime is useful within a record. Sharing its origin across devices requires evidence.

1. The [production reader](../leviathan/clocks.py) uses the last UTC correspondence at or before each local heave tick and adds the tick difference. It compares the answer to the GPS velocity message time of week corrected by the local tick difference. The conversion uses the [18 s GPS minus UTC offset](https://www.cnmoc.usff.navy.mil/Our-Commands/United-States-Naval-Observatory/Precise-Time-Department/Global-Positioning-System/GPS-Timing-Data-and-Information/) in September 2022. The two reconstructions differed by at most 1.01 ms in the examples. These channels share hardware.
2. The [independent checker](../verification/clocks.py) ignores both the UTC messages and the archive's window indices. It matches each last 16-sample sequence uniquely in the corresponding raw device heave, then checks the entire measured input and verification sequence. For each device it bounds the counter-to-week-time offset by the range across valid GPS **position** fixes plus a 2 ms padding on each side. No leap second is needed to compare times in the same GPS week. This arithmetic check assumes the heave timestamps share their instrument's counter and lie within those observed offset bands.

The production reader matches all 20,008 heave samples in the two 2,501-row, four-channel arrays to the sign-corrected instrument data. Both calculations verify the heave used in each stored window. A future study can overturn the timing interpretation with evidence for a different clock convention or alignment applied to those exact samples. The observed clock agreement supports the conversion. It cannot verify a physical sensor delay.

For a target at station $j$, let $T_{j,k}$ be the absolute time of row $k$. At the last input row $i$ the available lead based on heave alone is

$$
L_{j,i}(h) = T_{j,i+5h} - \max_b T_{b,i}.
$$

This is an upper bound on useful lead if a calculation needs all heave channels. Other inputs, delivery and processing can only move the issue later. The 25-row gap spans five seconds on each device in every tested window. Each example's last heave input is from device 25. Each window contributes four verification targets.

| Burst | Windows | Maximum same-row heave skew | Five-second targets earlier than an input | After warm-up |
|---|---:|---:|---:|---:|
| 12 September | 44 | 8.20 s | 132 / 176 | 93 / 124 |
| 8 September | 58 | 8.40 s | 174 / 232 | 126 / 168 |

Median five-second leads in device order 22, 23, 24, 25 were **−2.790, −3.200, −3.195, +5.000 s** on 12 September and **−2.205, −3.400, −2.590, +5.000 s** on 8 September. The signs persist under a hypothetical independent ±0.25 s error on each timestamp. Requiring stabilized heave and a converged clock across the entire input and verification window leaves 219 negative leads out of 292. At ten seconds all heave leads were positive, though one was only about 1.6 s. These fractions concern channel-window pairs. The windows overlap.

## A forward replay

The clock issue motivated a [new protocol](array-plan.md). Select a UTC issue every 2 s from second 282 to 520 of each recording hour. Use 120 s of preceding data on a 2 Hz grid, ending half a second before issue. Every interpolation bracket used for prediction, including velocity and past position, must be available by issue time. The check uses measurement timestamps. There is no allowance for a network or delayed telemetry. The largest velocity interpolation gap was 1.0 s on 12 September and 0.201 s on 8 September. No final velocity value needed to be held. All these histories are past the heave settling flag.

We predict upward heave at the buoys. Instrument filtering, a moving surface float, missing GPS fixes and linear interpolation all limit the interpretation. There are 120 origins times four targets in each burst. The temporal sample rate and shared wave field make neighboring errors dependent.

### The physical projection

On each history, estimate a distribution of incoming directions and frequencies. Apply three 60 s Hann windows with 50% overlap. At each frequency, sum the real cross-products of complex heave with east and north velocity across windows and buoys. This gives a direction vector. Divide its norm by the geometric mean of heave and total horizontal velocity power to get $r$. Fit a circular density proportional to $\exp(\kappa\cos(\theta-\bar\theta))$, with $\kappa=r(2-r^2)/(1-r^2)$ capped at 25. Retain 3% uniform angular weight. Assign frequency weights in proportion to measured heave power. Use 72 frequencies from 0.045 through 0.400 Hz and 36 directions.

For each frequency and direction, solve $\omega^2=g k\tanh(kd)$ with $d=95$ m. The linear response vector for heave and horizontal velocity at the surface is $(1,\omega n_x/\tanh(kd),\omega n_y/\tanh(kd))$ for propagation direction $n$. For each pair of channels, multiply the corresponding responses by the cosine of their space-time phase difference. Integrate those products with the weights above. Normalize the resulting covariance to unit variance. Positions are trailing averages. This stationary model ignores currents, mooring response, variable depth and evolving direction.

The model takes 32 lags per channel. Let $G$ be the covariance of the stacked history $X$, and $C$ the cross-covariance with future heave. The estimate for standardized heave is $C^T(G+0.15I)^{-1}X$. Restore each heave channel's trailing scale and mean. The empirical comparison estimates both matrices directly on 178 prior history-to-future pairs at each issue. The hybrid uses 75% physical and 25% empirical moments before the solve. Coefficients, prior, support and lead definitions are in [the implementation](../leviathan/transport.py).

### Results in metres of root mean squared error

| Five-second predictor | 12 September | 8 September |
|---|---:|---:|
| Last grid heave (issue minus 0.5 s) | 1.245 | 0.708 |
| Zero | 0.676 | 0.443 |
| Direct local heave | 0.543 | 0.447 |
| Direct local heave and velocity | 0.560 | 0.486 |
| Direct array heave | 0.585 | 0.620 |
| Direct full array | 0.581 | 0.530 |
| Local physical projection | 0.478 | 0.412 |
| Array physical projection | 0.443 | **0.334** |
| Array hybrid | **0.434** | 0.337 |
| Hybrid with an uncorrected eight-second delay on 25 | 0.553 | 0.356 |

**The hybrid did not pass.** Relative to the full physical predictor the 30 s block intervals for reduced squared error ran from −0.0051 to +0.0222 m² and −0.0064 to +0.0044 m². Sixty-second blocks also gave both signs. Only eight or four blocks are available per burst.

The hybrid did improve on the local physical predictor in aggregate with positive lower endpoints at each block length on both recordings. This is consistent with useful spatial information. It did worse than local physics at devices 22 and 23 on 12 September. At 10 and 15 s the physical array model had lower overall error than the hybrid on both bursts. The delay control degraded aggregate five-second scores. Much of the change was on device 25 itself. It is no estimate of the effect of fixing the original archive. No performance claim against the original reconstruction software follows.

## Does knowing the age of a sample help?

In the first control, buoy 25 supplies its history eight seconds late. The model still treats it as current, including the paired empirical targets. Buoy 25 itself accounts for 98.6% and 89.7% of the squared-error penalty relative to the original current hybrid across all four prediction targets. The [review](review.md) identified this distinction. The following [extension](latency-plan.md) was planned after a first reanalysis of device 25 showed a difference.

Align the physical covariance at each actual acquisition time. For example, an input acquired eight seconds late in the reporting pipeline is eight seconds older when predicting a target at a fixed UTC time. Use the corresponding 16-sample forward shift of its empirical training labels. Both changes are required. Retain only 162 training pairs per method and 117 common issue times per burst to accommodate the longest history and warm-up. Independently delay each device. Every number below is a five-second error in metres, averaged over all four verification locations before taking the square root.

| Recording | Older device | No delay | Age ignored | Age known |
|---|---:|---:|---:|---:|
| 12 September | 22 | 0.420 | 0.554 | 0.465 |
| 12 September | 23 | 0.420 | 0.632 | 0.455 |
| 12 September | 24 | 0.420 | 0.560 | 0.438 |
| 12 September | 25 | 0.420 | 0.534 | 0.424 |
| 8 September | 22 | 0.338 | 0.384 | 0.350 |
| 8 September | 23 | 0.338 | 0.395 | 0.351 |
| 8 September | 24 | 0.338 | 0.361 | 0.344 |
| 8 September | 25 | 0.338 | 0.358 | 0.353 |

Using the correct age reduced aggregate error in all eight comparisons. The matched undelayed history was still better in all eight. These comparisons use the same two bursts. They overlap heavily. For example, if device 25 is held back on 8 September, the 30 s interval for the squared-error reduction extends from −0.0077 to +0.0144 m². Four of the eight neighbor-only intervals at that block length include zero. At device 25 on the original 120 origins the corrected array errors were 0.443 and 0.355 m, consistent with the reviewer's separate calculation.

This finding concerns the value of correct acquisition times for the tested algorithm under a *synthetic delivery delay*. The new processing does not retrofit the archived algorithm. The replay covers a steady age, with no random network loss, reordering or nonlinear transfer calibration.

### Reproduction

~~~sh
leviathan fetch swift --raw work/raw
leviathan run swift latency --raw work/raw --out runs/utc
leviathan verify swift latency --out runs/utc
python3 -B verification/clocks.py work/raw
~~~

The [clock receipt](../verification/clock-receipt.json) is small enough to check by eye. The replay saves every target, forecast and input timing diagnostic. The [tests](../tests/test_transport.py) independently sum selected covariance entries, check spatial translation and buoy permutation, and replace all future heave, velocity and positions. The latter must change the targets while leaving the histories unchanged.
