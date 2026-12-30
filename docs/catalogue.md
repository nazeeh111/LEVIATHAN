# A correct reconstruction can still give the wrong warning

At one extra gauge, matching a nonlinear history to the closest of 1,024 linear templates identifies every hidden launch in the finer simulation. **Eleven of the resulting warnings are wrong.** In ten cases the linear model predicts a wave that never crosses 8 m in the simulation. In one it misses a crossing. Getting the initial phases right does not settle how those phases evolve.

[Original nonlinear test](nonlinear-plan.md) · [Refinement plan](refinement-plan.md) · [Sensor plan](sensor-budget-plan.md) · [Census](../leviathan/census.py) · [Refinement](../leviathan/resolution.py)

## What was varied

The [construction](phase-twins.md) fixes the amplitudes and centre phases of 48 pairs of travelling waves. Ten binary choices swap the phases within each pair in cyclic groups. These give 1,024 worlds. The event is a complete upward-crossing wave at least 8 m high at $(0,72)$ m during the window from −18 to +18 s. This is twice the fixed initial spatial reference height. No catalogue count here estimates an ocean probability.

A [spectral free-surface solver](../leviathan/euler.py) evolves every assignment from $-75$ s through $+18$ s. It retains terms through order three and removes high modes before evaluating nonlinear products. Reflection reduces each complete experiment to 512 independent evolutions. Reading the reflected output at negative offsets supplies the complementary ten-bit assignment. A reflected pair has equal elevation everywhere on the central line by symmetry. Different grouped words need not all have the same nonlinear line history.

| Experiment | Grid | Time step | Positive worlds | Correct phase matches | False calls / misses |
|---|---:|---:|---:|---:|---:|
| Linear reference | Analytical | 0.125 s samples | 37 | Template library | — |
| Cubic, coarse | 64 × 64 | 0.25 s | 29 | 1,024 | 8 / 0 |
| Cubic, finer | 96 × 96 | 0.125 s | 28 | 1,024 | 10 / 1 |

The gauge is at $(-96,138)$ m and provides one sample per second from −75 to −30 s. Compare the entire 46-value history to each ideal linear history by the maximum absolute discrepancy. Use the nearest linear template’s precomputed event label. This is the original fixed reconstruction test. Giving the classifier a library of nonlinear outcomes changes the task.

Refining the spatial grid and time step together changes labels in worlds 5, 296 and 513. The root mean square change in maximum wave height is 0.123 m, with a largest change of 0.566 m. Subsampling the finer trace at the coarser times changes no labels. Maximum absolute relative energy drift falls from 0.00013545 to 0.00000481. A further 144 × 144 grid check uses the same 0.125 s step on ten deliberately selected pairs, including the three switches. No label changes in those 20 cases. One 8.040 m result becomes about 8.007 m. This is a sensitivity check, with no bound on discretization error for the complete catalogue.

## If the library is known

Choose gauges on $x=-96$ m at offsets 0, 6, …, 144 m. For each opposite-label pair, calculate its largest absolute difference over all available times and selected gauges. The smallest such separation, divided by two, is the open error radius. Independent bounded errors below this radius cannot make two opposite outcomes agree. At equality, their midpoint is a common report. The quantities below are from numerical histories. Display rounding can change a comparison at a boundary.

| Allowed worlds | Best one, offset (m) | Radius, one (cm) | Best two, offsets (m) | Radius, two (cm) | Radius, all 25 (cm) |
|---|---:|---:|---|---:|---:|
| Linear | 138 | 25.42 | 42, 126 | 34.85 | 34.85 |
| Cubic 64 | 138 | 25.23 | 48, 120 | 35.09 | 35.23 |
| Cubic 96 | 138 | 24.72 | 54, 120 | 34.73 | 34.73 |
| Linear and cubic 64 | 72 | 12.88 | 72, 78 | 12.88 | 12.88 |
| Linear and cubic 96 | 78 | 17.05 | 0, 78 | 17.05 | 17.05 |
| All three | 90 | 7.74 | 30, 96 | 8.11 | 8.11 |

The combined libraries treat the same word under different propagation rules as different possibilities. The two cubic grids are numerical approximations to one set of equations. Treating them as separate outcomes is an intentionally conservative stress test. At an error allowance of 10 cm, no panel from these 25 gauges resolves every entry in the three-library test. One limiting pair is word 296 at the two resolutions. A limitation of numerical resolution can masquerade as a fundamental information limit.

In the linear-only library, two probes match the full panel’s final radius. At 3 cm allowance, all 25 gauges already separate the labels at −75 s. The best final pair first does so at −74 s. The best single gauge first does so at −70 s. Across all three libraries those first times are −67, −46 and −36 s. Subtract the first identification time from the window start, −18 s, to obtain the actual lead to the start of the window. The last observation at −30 s is only 12 s before it. No processing or reception lag is included.

## How errors are counted

- For a fixed sensor and error budget, join opposite-label worlds whose measurement boxes intersect. A rule that never falsely warns can guarantee detection only for positive worlds with no edge. Permitting one negative world to be sacrificed additionally releases the positive worlds whose sole neighbor is that world.
- At least one endpoint of each edge must lose its guarantee. A set of disjoint edges therefore gives a lower bound on the number of worlds that must be sacrificed. The [graph calculation](../leviathan/observability.py) constructs an equally small set of vertices hitting every edge and checks both witnesses. Removing these worlds leaves separable classes. The resulting minimum counts worlds that can suffer an error under some allowed perturbation. It is not an expected count or a temporal alert rate.
- Each sensor separates a subset of opposite-label pairs. A layout must hit every pair’s separator set. The [layout search](../leviathan/layout.py) compares every single and pair layout, then recursively branches on remaining separation requirements when needed. A pair with an empty separator set proves infeasibility.
- A constant unknown gauge bias changes the problem. For one record, subtracting an optimally chosen constant from a difference trace replaces the largest absolute discrepancy by half the trace’s range. This is distinct from independent noise at every sample.

Try **Sensors → Limits** to change the library, allowance and panel. **Decide** replaces the requirement to identify an event with the requirement to select a satisfactory action. A common choice can work when a common forecast cannot.

[Operational timing](array-clocks.md) · [Unknown amplitudes](observability.md) · [Run the calculations](reproduce.md)
