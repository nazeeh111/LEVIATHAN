# A better control can be worth every sensor in the tank

Two prepared seas require opposite decisions. Even an unlimited number of noisy elevation readings, at any locations and times, can be made identical in the two seas. The cheapest timing correction for an observer with perfect information fails this test. Changing **two** settings restores a common action. Six startup measurements then suffice across all 1,024 seas.

This is a result about a [constructed linear family](phase-twins.md), a specified measurement model and a fixed menu of permitted changes. The nonlinear tests below ask where those assumptions break. There is no ocean safety guarantee.

[Open the lab](../LEVIATHAN.html) and choose **Experiments → Sensor and control design**. Select **258 ms · three more sites**. Compare worlds 128 and 384. Then choose **162 ms · two pairs**. Open **Solve with noisy readings** to see which reports can select an action. The mathematical inputs and checks are linked below.

## What changed from the first experiment?

Keep the [two stored programs A and B](decisions.md) and allow a third choice of no change. The pilot begins 75 seconds before nominal focus. A new launch repeats the same hidden signs. In the second launch the chosen program changes the relative timing of the incident waves. We can revise one or two entries of the original programs **before** viewing any pilot. Each revision is added to the same entry in both A and B. An entry represents two directions sharing the same delay. Every programmed delay must remain within ±260 milliseconds. The size of a revision is the largest absolute change of any entry. A reversal can require a larger change than the cap on the final value.

The primary requirement stays unchanged. At every point in the 24 m square about (0,72) m, the full temporal range from −18 to +18 seconds must be strictly below 8 m. This measure takes the largest elevation minus the smallest at that same point. It can span more than one wave.

The [earlier wider test](secondary-risk.md) excluded six specific choices from selected cubic simulations. We now use a different, consistent **linear** comparison in every sea at every surveyed site. At a given location, the largest complete wave is the maximum crest-to-trough height between successive upward crossings of zero, taking only complete intervals inside the window. If that number was below 8 m without a change, it must stay below 8 m. This rule permits existing exceedances to remain, even to worsen. The sites cover neither every point nor every observer at risk.

### The cost of progressively stronger tests

| Wider endpoint | Pilot information | Number of changed pairs allowed | Smallest change on a 1 ms grid |
|---|---|---:|---:|
| 625 sites, 8 Hz samples | Perfect knowledge | 1 | +67 ms at index 35 |
| 625 sites, continuous time | Six readings at ±0.55 m | 1 | +68 ms at index 35 |
| 628 sites, continuous time | Perfect knowledge | 1 | +258 ms at index 35 |
| 628 sites, continuous time | Perfect knowledge | 2 | −133 ms at index 11 and +133 ms at index 35 |
| 628 sites, continuous time | Six readings at ±0.55 m | 1 | −413 ms at index 16 |
| 628 sites, continuous time | Same six readings | 2 | −162 ms at index 16 and +162 ms at index 35 |

Indices start at zero. Each displayed value is a feasible example attaining the stated minimum. The last two lower bounds allow **any** collection of scalar point elevations at any times during an unchanged linear pilot with componentwise errors of at most ±0.55 m. They continue to hold with adaptive selection. The last two upper bounds use just six readings. The first two lower bounds hold with perfect knowledge. The 625-site, 8 Hz case also admits a six-reading design. No row measures a warning time.

All of these conclusions depend on the reference motion, 96 incident components, ten grouped signs, exact repeatability and the fixed menu. We have not optimized all possible wave-making procedures. The added locations and timing revisions came from exploration. See [initial plan](full-survey-plan.md), [time refinement](continuous-survey-plan.md), [transfer amendment](adjustment-transfer-plan.md) and [joint design plan](actuation-plan.md).

## Why the first menu cannot work

The original survey covers −288 to +288 m on each axis with 24 m spacing. It has 625 sites. At the original 8 Hz cadence, programs A and B introduce new exceedances in 104 and 142 worlds respectively. These counts combine all eligible and ineligible uses. They do not measure the risk of a particular policy.

Exactly two worlds leave **no acceptable action** among A, B and unchanged. In world 5, the unchanged inner range exceeds 9.24 m, and A exceeds 8.33 m. B creates an 8.0105 m wave at (−72,72) m, up from 7.4042 m. In world 296, B and unchanged already fail inside. A creates an 8.0239 m wave at (288,−240) m, up from 7.8666 m. Even adding the earlier C and D programs cannot resolve world 5. An extra sensor cannot change these physical outcomes.

For the first two rows, isolate one wave in world 296 under A. Bound how much a proposed change can move its upward crossings. The two selected evaluations stay in one complete wave. At each proposed index their difference is a constant plus a sine and cosine of the added phase. The [harmonic minimum](../verification/retiming.py) bounds this expression throughout the allowed interval, including between tested timings.

- At 8 Hz, every correction of magnitude at most 66.81 ms leaves a height above 8.0000029 m. At 67 ms only index 35 can succeed. The [sampled checker](../verification/repair.py) verifies the reported construction over all 1,024 fields and 625 sites. It bounds all integer roundoff and enumerates both signs of any inconclusive zero in a candidate trace.
- In continuous time every change through 67.14 ms fails. At 68 ms the proof again excludes every index except 35. The [continuous checker](../verification/continuous_waves.py) proves the 67 ms version leaves a wave between **8.000052 and 8.000053 m** in world 296, while 68 ms brings it below 7.999695 m at this site. The [sampling experiment](between-samples.md) explains why three successive rates miss the failure.

### How to check the time between frames

Let $M$ bound the absolute second time derivative by summing the amplitude of each travelling mode times its squared angular frequency. Over a step $h$, the maximum departure from the chord is bounded by $Mh^2/8$. If the endpoint difference exceeds $Mh^2/2$ in magnitude then the derivative has a definite sign, since the maximum difference between a derivative and the secant slope is at most $Mh/2$.

First reject traces whose whole range plus the two chord errors is too small to reach the threshold. For each remaining trace, prove that every interval has constant sign or strictly monotone motion. Bisect unresolved intervals and repeat. This isolates complete waves. Endpoint values and zero bound the two monotone crossing fragments. Within the wave, subdivide near any extremum that can still affect the result. A classification that cannot be resolved terminates the checker. The [preliminary numerical test](../scripts/survey_resolution.py) independently recomputes the sampled classification and tests denser grids. It had found no blocked world at 16 Hz with 12 m spacing. The missed exceedance in time shows why that agreement was insufficient.

## How far can measurement precision go?

For the 625-site, continuous-time problem with the 68 ms change, the minimum at 55 cm error is **five or six** fixed startup sensors. The upper bound constructs a six-point layout. Two calculations establish the lower bound.

The first rules out three. Assign integer weights to 47 pairs of worlds that require disjoint choices. Their total weight is 3,069,715. A sensor can separate a pair only if the elevation difference exceeds 1.10 m. For each of 294,912 surface cells, the checker bounds the sum of weights of pairs that could be separated anywhere inside. It is at most 1,000,002. Three sensors have total capacity at most 3,000,006. The interpolation and rounding arguments follow the [original continuous covering calculation](secondary-risk.md). This counting proof alone leaves four and five open.

The [second calculation](placement.md#why-four-fixed-gauges-cannot-work) rules out four. It tracks 355 pairs that require disjoint actions here and in the combined 628-site menu. Each branch assigns a pair to one of four gauges and restricts that gauge to the cells in which the pair might be distinguishable. Every branch closes even at 53 cm error. It remains open whether five suffice for this 68 ms design.

There is also a limit even with arbitrary numbers of startup sensors. Worlds 0 and 1 require different actions. Let $D$ be half the largest absolute difference between their initial surfaces at any one position. The [array checker](../verification/array_limit.py) gives

$$
0.645940044 < D < 0.645940045\ \mathrm{m}.
$$

The continuous periodic surface attains its maximum. At error $D$ or higher, taking pointwise midpoints makes the two seas indistinguishable. Conversely, the upper-bound action table has 6,462 minimal conflicting pairs and 212,544 triples. In 321 of these conflicts, two worlds differ only in the first sign group. Their absolute separation is the same as that of worlds 0 and 1. Put a sensor at an exact maximizer. Eight additional sites separate every remaining conflict with a gap of at least 1.292520 m. This proves that **every error strictly smaller than $D$** is achievable. Equality fails.

The printed first site (338.7275,397.0332) m is near the maximizer. It certifies 0.645940044 m with exact readings. Rounding the full table out to millionths of a metre reduces the open tolerance to 0.6459395 m. The number of digits describes a computational distinction, with no claim of physical positioning accuracy. Treating an upper bound as a measured loss would also be incorrect. Eight worlds have some individual choices unresolved by the inner bounds. Every world retains a certified choice.

## Two centimetres expose a different problem

The 68 ms setting gives a new exceedance just 13 millimetres south of the measured site in world 296. At a shift of 12 mm the maximum is below 7.999982 m. At 13 mm it exceeds 8.000005 m. The [position reader](../verification/position.py) treats both times and extrema continuously at these discrete sites. These are distinct evaluated locations, without a claim about a whole safe radius. At (288,−240.02) m the largest wave rises from about 7.86706 m to more than 8.000172 m. At (288,−246) m it exceeds 8.069727 m. A third location, (−69,75) m, exposes a failure in world 5. We added exactly these three adverse locations for every sea and both programs.

The [628-site calculation](../verification/sites.py) checks each of those additions continuously in time. The two values of A in world 296 at the second new site still differ by at least 8.0000720661 m for every single change through 257 ms. B and unchanged already fail the inner requirement. A +258 ms correction at index 35 leaves at least one action in every world. That construction assumes we can tell which world we are in.

## The most useful change removes the need to distinguish two worlds

With perfect knowledge and two edits, all 1,128 possible index pairs fail at magnitudes up to 132.561 ms. The two mandatory outside comparisons alone suffice for the exclusion. The [133 ms construction](../verification/perfect_pair.py) works in all 1,024 worlds. It leaves the same information problem as the 258 ms design.

In world 128, under the 258 ms revision only B is allowed. In world 384 the launch must stay unchanged. They differ only in the four constituent pairs of group eight. The triangle inequality gives an absolute difference below **1.071076 m** everywhere and at every time in the linear pilot. For one pair of amplitude $a$ and transverse wavenumber $k_y$, exchanging its phases changes elevation by at most $4a|\sin(72k_y)|$. Summing this expression over the four pairs gives the bound. A midpoint report needs less than 0.536 m of error on either side. Following the same midpoint history also defeats **adaptive** placement. A new measurement selected from previous reports is the same request in both worlds, with the same possible answer. Here errors are independently bounded per measurement, with no probabilistic independence or averaging assumption.

Now allow two revisions. Lower the delay at index 16 by 162 ms and raise the one at 35 by 162 ms. B2 is acceptable in both worlds. Six startup readings suffice at positions (−276,231), (−405,318), (−45,402), (−495,510), (174,132) and (279,372) m. The [joint reader](../verification/joint.py) tests every minimal conflicting collection. There are 5,518 pairs and 230,338 triples for the two-pair solution. The smallest separating gap is 1.123027 m, above the 1.10 m needed at 55 cm error.

An alternative is to revise only index 16 by −413 ms. The resulting A delay there is −153 ms, within its cap. The same six sites work. Across 4,134 pairs and 297,330 triples the smallest gap is 1.124204 m. A1 and B1 are both acceptable for the two hard worlds.

### Why smaller changes fail

The [lower-bound reader](../verification/authority.py) uses the actual permitted interval at each affected index. At a fixed point, the signed elevation difference between two specified times is separable in the changes to individual delays. Enclose each sinusoidal contribution separately over a box of possible changes. Sum its lower bounds. Larger ranges can only make the exclusion stronger.

For a wider-site exclusion the two times must be in one complete wave. First prove the signs away from the crossing brackets and a uniform derivative sign within each bracket. Bound the direct perturbations in elevation and slope using the total magnitude of the edits, at most 0.52 seconds in all lower-bound tests. A lower bound at the inner square needs only a difference at one location.

Three reasons can reject a whole box.

1. A new outside exceedance in 296 or 5 blocks its only remaining command.
2. An inner difference reaches the limit under the only possible command in one of four other worlds.
3. No common action remains for 128 and 384. Unchanged fails in 128. B is excluded in 384. A is excluded in at least one of the two.

Subdivide otherwise. For one edit up to 412.320 ms, 48 supports yield 50 terminal boxes. For two edits up to 161.375 ms each, 1,128 supports yield 1,136 boxes, of which 1,133 fail the outside check, two fail inside and one requires the impossible identification. This is a finite proof over real corrections within the excluded ranges. The sharp minima stated above are for corrections quantized in milliseconds. A larger redesign, an actuator that can change amplitudes, a better error bound or a different sensor type changes the question.

### Access cost and placement

At ±0.55 m, the answer depends on which choices the operator makes before seeing the pilot.

| Choices fixed before the pilot | What the proof establishes |
|---|---|
| One linear 628-site menu and the six sites listed above | All six readings are needed if the subset is fixed. [Sequential requests](adaptive.md) need exactly five in the worst case. |
| One linear 628-site menu, with the freedom to install gauges anywhere | [Four positions fail](placement.md#why-four-fixed-gauges-cannot-work). Six work. The minimum for each menu is five or six. |
| Both menus prepared, so the operator can choose A1, B1, A2, B2 or unchanged after the pilot | [Exactly five fixed positions](placement.md) are needed. The conclusion holds with or without the earlier exclusions from sampled cubic replays. |

The last design allows a wider choice of actions than the timing minimization above. The exclusions matter. With just the one-pair menu and those exclusions, [state 5 has no allowed action](transfer-control.md#can-we-avoid-a-failure-by-changing-only-the-decision) even with perfect information. A [later test of the combined menu](repair-test.md) found a further failure in state 114.

## Reproduce or falsify the calculation

Run these readers from the repository root after [installation](reproduce.md). Each reader prints JSON. The combined verification command compares the reconstructed records to the shipped ones.

~~~sh
python -B verification/repair.py
python -B verification/continuous_waves.py
python -B verification/array_limit.py
python -B verification/refined_menu.py
python -B verification/sites.py
python -B verification/position.py
python -B verification/authority.py
python -B verification/perfect_pair.py
python -B verification/co_design.py
python -B verification/single_pair.py
python -B verification/joint.py
python -B verification/five_gauges.py
python -B verification/placement.py
leviathan example dual.csv --scenario dual
leviathan decide dual.csv --limit 8 --error 0.55 --by 0 --out decision.json
python -B verification/panel.py dual.csv decision.json
~~~

The public [witness](../verification/array-witness.json) gives the weights and sites. Numerical searches helped propose the witnesses. The interval and combinatorial checks need no optimizer. The [decision designer](planner.md) uses conservative action losses for guarantees and optimistic losses for impossibility. An added exposure is encoded by raising the score to at least 8. Keep the score threshold fixed at 8. A score of 8 need not be a measured 8 m wave.

[Challenge the linear decisions with nonlinear propagation](transfer-control.md) · [Inspect the timing failure](between-samples.md) · [Study map](index.md)
