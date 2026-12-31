# The crest that three sampling rates missed

At the same point in the same simulated sea, 8, 16 and 32 samples per second give exactly the same sampled maximum to the precision shown below. All three measurements miss an 8 m complete wave. A fourth rate catches it. The continuous calculation proves it.

**One additional observation suffices.** Two smooth histories agree at every one of the 289 initial measurements. One exceeds 8 m. The other stays below it. A rule that uses the shape of the measured crest chooses an extra observation at 6.76171875 s. Its actual value rules out *all* below-threshold histories consistent with the stated motion and error limits.

[Open the laboratory](../LEVIATHAN.html) and choose **Experiments → Between samples**. Try **Take this reading**. Switch to **Smooth alternative** to challenge the conclusion on another trajectory. Upload a CSV to use the same calculation on your own data.

## Where the example came from

The [control experiment](combined-design.md) uses paired travelling waves. In world 296 program A67 changes one pair's timing in a stored launch. At (288,−240) m, the largest complete wave between successive upward zero crossings in the 36-second test barely exceeds the limit. The original grid saw a crest at 6.75 s and a trough at 11.5 s. The true maximum is slightly later.

| Samples per second | Samples including endpoints | Maximum complete height (m) |
|---|---:|---:|
| 8 | 289 | 7.999935053 |
| 16 | 577 | 7.999935053 |
| 32 | 1,153 | 7.999935053 |
| 64 | 2,305 | 8.000021328 |
| 128 | 4,609 | 8.000032092 |
| 256 | 9,217 | 8.000051976 |
| 512 | 18,433 | 8.000051976 |
| Continuous time | All instants | 8.000052 to 8.000053 |

The first seven entries are midpoints of [enclosures](../verification/sampling-trace.json) with a two-nanometre allowance either way in the specified mathematical model. These digits make the difference between the claims inspectable. They say nothing about calibration precision in water. The [continuous reader](../verification/continuous_waves.py) encloses extrema between samples at every site independently of any assumed highest useful sampling rate.

## Why one reading is necessary and sufficient here

Write $z(t)$ for the original linear elevation at this point and $u=t-6.75$ in seconds. Consider the second trajectory

$$
z_2(t)=z(t)-0.0005\sin(8\pi u)\cos(4\pi u/19).
$$

The extra term is in metres. At every 8 Hz grid time the sine vanishes. Both trajectories satisfy the assumed acceleration bound $|z''|\le 4.2$ m/s². The first has a bound of 3.788940. For the second, expanding the product of sine and cosine bounds the extra acceleration by $0.0005\pi^2(64+16/361)$. The total is below 4.104987. The [two-history reader](../verification/between.py) encloses the second trajectory's maximum between 7.999959946 and 7.999959963 m.

This ambiguity concerns the class of **smooth scalar trajectories**. The second history need not be realizable by the 96 travelling waves, and it is not required to be a member of the 1,024-sea ensemble. Knowing the full launch equations would be additional information.

The tool has access to the sample times but initially only every 64th value of the 512 Hz record. With a ±1 nm rounding allowance in this numerical example, using the new level at 6.76171875 s together with the old level at 11.5 s gives a lower bound of **8.000040185 m**. The proof also checks that the two samples must belong to the same complete wave. This establishes a minimal extra count of one for the high trajectory under the common assumptions. It does not say every possible history is resolvable with one observation.

The turning-point rule was developed while inspecting this example. It selected that one reading. The bisection rule needed eight. A full 64 Hz sweep uses 2,016 extra readings. The [observation study](sampling-trial.md) found a different winner on real records.

## Bring a record from another instrument

Use increasing times in seconds and signed elevations in metres with respect to a fixed zero. The optional third column is an absolute uncertainty for each row. A gap in the instrument record is a longer interval between times. Omit missing observations. Do not replace them with zeros.

~~~csv
time_s,elevation_m,error_m
0,-0.7,0.005
0.5,0.0,0.005
1,0.7,0.005
1.5,1,0.005
~~~

The short fragment illustrates the format. It does not contain a complete wave. The reader accepts 2 to 65,537 rows and plain decimals with up to nine fractional digits. Files must fit within 5 MB. The time axis must be reliable. Elevation error cannot stand in for an unknown clock offset unless you first bound the induced elevation change.

1. Supply a positive height limit. The event is a complete wave reaching or exceeding it. Select a nonnegative upper bound on absolute acceleration **from the physics or an independent calibration**. If no such bound is justified, treat the calculation as a sensitivity study.
2. Keep the stride at 1 to audit every available value. A larger stride starts with every nth value and the endpoints. The intervening values stay hidden from the selection rule until requested. The row times and the validity of the CSV are known. A high-rate record is necessary to replay adaptive requests. When it runs out, a suggested time is a request for another measurement.
3. **Turning points** estimates the vertex of a parabola fitted to three visible values and ranks plausible improvements. **Bisect a gap** prioritizes unresolved crossings, possible extrema and wide gaps. **Cubic spline** fits a natural spline and queries an estimated missing extremum of its largest complete wave. **Uniform spacing** takes a midpoint in the longest refinable gap. Only actual measurements update the bounds.
4. A **reached** result has a certified lower bound at the threshold or higher. **Below** has a strict upper bound below the limit. **Still open** means the enclosure straddles the limit. Failing to settle a case alone does not prove two opposing histories exist. **Inputs conflict** means at least one necessary condition on the readings fails. Recheck the file, clock, error budget and acceleration hypothesis.

Change the error budget to see how much precision the example consumes. Measurement uncertainty is added to the per-row allowance. Natural data usually have much larger uncertainties than this example. A precisely estimated maximum on an unverified model is still a model result.

### Save and replay

The browser works locally. The general experiment export omits local traces and their settings. **Save CSV** exports the complete trace, including any withheld readings. **Save check** includes the design parameters, selected indices and derived bounds. Keep both files private if they describe sensitive measurements.

~~~sh
leviathan example hidden.csv --scenario hidden-wave
leviathan inspect hidden.csv --threshold 8 --curvature 4.2 --stride 64 --budget 1 --out check.json
leviathan inspect hidden.csv --check check.json
python -B verification/sampling_trace.py
python -B verification/between.py
~~~

Use `--strategy spline`, `--strategy bisect` or `--strategy uniform` to change the default turning-point rule. The replay recomputes the report and prints the SHA-256 of the supplied file. Equal reports need not identify the entire file. In particular, changing an unused hidden value can leave a report identical. The two independent mathematical readers reconstruct the prepared example without importing the sampling policy. They do not certify an arbitrary input file.

## How the bounds work

The [Python reader](../leviathan/sampling.py) and [offline implementation](../leviathan/web/sampling.js) use integer nanoseconds and nanometres, with outward rounding. For adjacent timestamps a distance $h$ apart, write $u$ for the fractional position from left to right. The error of the chord between two true levels is bounded by

$$
\frac{Mh^2}{2}u(1-u).
$$

Adding this quadratic to the chord between upper measurement endpoints gives an upper envelope. Subtracting it from the chord between lower endpoints gives a lower envelope. Both extremal values are available analytically. If an endpoint difference remains larger than $Mh^2/2$ after including uncertainty, the derivative has a fixed sign in the gap. This follows by bounding the derivative's difference from its own average with the integral of $M$ times the distance. This test can also bridge a run of uncertain signs.

Every proved upcrossing splits the record. In a zone with no unresolved crossings between two consecutive proved upcrossings, the largest guaranteed measured rise contributes a lower bound. Bounds on the highest and lowest levels give an upper bound. When crossings are uncertain the entire zone, including zero, bounds any complete wave it can contain. An incomplete edge segment with no possible further crossing is excluded. The algorithm counts a wave only within the observed interval.

To challenge the hypothesis, both $Mt^2/2+z(t)$ and $Mt^2/2-z(t)$ must be convex. A sample's lower limit above the chord of two compatible upper limits is impossible. A lower convex hull of all upper endpoints checks every such triple in linear time and returns conflicting times. A second local check tests the intersection of possible adjacent derivatives. Passing these necessary tests does not establish global consistency. All reported bounds are **conditional on existence of a compatible signal**.

If you can obtain a second measurement in a different location, the [decision designer](planner.md) addresses the distinct question of which sensors would actually change the available action.
