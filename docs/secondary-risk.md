# The price of a wider safeguard

One sensor suffices to protect the centre in the [original model](startup.md). When a launch creates a high wave elsewhere, that sensor can become the wrong one to keep.

**In this example, two relocated probes suffice. Keeping the original probe requires three in total.** The lower bounds cover all possible point locations on the continuous periodic surface at initialization, including sites between the points used for design. The result is conditional on two stored commands, the option to leave the launch unchanged and six specified exclusions. The exclusions come from paired numerical experiments. They do not certify the broader ocean.

[First adverse case](secondary-risk-plan.md) · [Five-case extension](wider-design-plan.md) · [Wave model](phase-twins.md) · [Initial sign](startup.md) · [Independent covering check](../verification/cover.py) · [Repositioning check](../verification/redeploy.py)

## The task

The same pilot and repeat assumptions as the original tank apply. At time −75 s, observe surface elevation at any fixed set of points. Each observation has an independent unknown additive error bounded in absolute value by 0.55 m. A decision may use the full real values, even if the original instrument sent only a sign. The allowed actions are A, B or no adjustment. The positions do not adapt to the reports. A deterministic rule must meet two requirements.

1. Under linear evolution, the full temporal range in the original protected square must stay strictly below 8 m over the 36-second window in all 1,024 grouped worlds.
2. In five selected worlds, exclude any stored program that introduced a new 8 m complete wave at a surveyed point in a matched 96-grid cubic simulation. A new exceedance means the untreated maximum at that location was below 8 m and the controlled maximum reached or exceeded it.

The second requirement is an explicit restriction on decisions. We first saw the wider failures, then asked how to avoid those known failures. The under-threshold linear calculation and the secondary simulations are different kinds of evidence. No safeguard is assumed for the untested outcomes in the other 1,019 worlds. Leaving a pre-existing high wave in place is allowed under the second requirement.

## How much changes at one site?

World 152 gives the simplest illustration. Program B reduces the inner range but creates an exceedance at (168,72) m. Program A avoids this consequence in the two replays. The following are maxima in metres over the same sample window.

| Grid | Command | Inner range | Largest wider wave | Newly exceeding points |
|---|---|---:|---:|---:|
| 96 | Unchanged | 7.5761 | 7.6860 | — |
| 96 | A | 5.8003 | 7.4010 | 0 |
| 96 | B | 6.6641 | 8.0453 | 1 |
| 144 | Unchanged | 7.5409 | 7.7247 | — |
| 144 | A | 5.7487 | 7.4086 | 0 |
| 144 | B | 6.6128 | 8.0586 | 1 |

In the original 96-grid survey the wave at the newly exceeding point rises from 6.5884 to 8.0453 m. The untreated maximum in the table occurred somewhere else. Comparing only the two global maxima would miss some local threshold changes in other cases.

The original probe at (336,408) m has true elevations near −0.0898 m in world 152 and −0.5837 m in world 1. A report of −0.336751 m fits both at less than 0.247 m error. In world 1 the untreated and A ranges already exceed 8 m **under linear evolution**, so only B works. In 152 the second requirement forbids B. There is no common choice. A classifier with full precision has the same problem.

The distinction between propagation laws matters. In world 1, the sampled cubic inner range under A is only 7.6083 m and 7.6196 m at 96 and 144 points, respectively. Both are below 8 m. The obstruction above uses the linear guarantee. It does not show that the very same pair of worlds forces incompatible actions under cubic evolution alone.

## Resolving that one conflict

First forbid only B in world 152. Use two probes at (336,408) and (441,291) m. Call their reports $r$ and $s$. A simple rule is

$$
\text{choose A if } r \ge 0 \text{ or } s\le -1.2\,\mathrm{m}.
\quad \text{Otherwise choose B.}
$$

The [checker](../verification/redeploy-receipt.json) includes both choices at relevant equality boundaries. All 1,471 permitted combinations have continuous linear upper range at most 7.984794 m and 152 always uses A. This resolves the first observed failure. It still permits B in worlds 271 and 399 and chooses A in 778. Those choices introduced other surveyed exceedances.

What if only one instrument is affordable? A separate [search over 74,112 positions](../verification/first-placement.json) for the two-program menu, with just the 152 prohibition, finds (333,390) m. The [independent arithmetic](../verification/precision.py) covers all 136 conflicting pairs. A scalar reading at this position separates the choices at every error strictly below **0.501029 m**. Worlds 16 and 1 can already coincide at **0.501030 m**. That requires about 4.90 cm more precision than the 55 cm design allowed. This is the best numerical grid proposal. The continuous cover above supplies a separate impossibility result at 55 cm. If only the sign with the fixed positive-A convention is available, the best numerical margin on this grid is about 0.3961 m at (342,384) m.

## Matched cubic simulations

The five worlds comprise **every** world with a new exceedance in the 13 original 96-grid matched comparisons. We computed the counterfactual A and B fields for these same worlds, including commands missing from the first comparison. World 1 is an extra control. The [replay record](../verification/replays.json) stores sampled fields, without source observations.

| World | New under A | New under B | Exclude | What remains for the secondary objective |
|---|---:|---:|---|---|
| 152 | 0 | 1 | B | A or unchanged |
| 176 | 0 | 1 | B | A or unchanged |
| 271 | 0 | 1 | B | A or unchanged |
| 399 | 2 | 1 | A and B | Unchanged |
| 778 | 2 | 0 | A | B or unchanged |

The counts and newly crossing positions agree on both grids. At 96 points the first survey supplied all five untreated fields, both commands for 271, B for 152, 176 and 399, and A for 778. We added the missing commands. At 144 points the original refinement supplied the untreated and B fields for 176. A separate post-selection comparison supplied those two fields for 152. A for both worlds and all three fields for 271, 399 and 778 were additional. The world 1 comparison was assembled separately at both resolutions. Agreement does not establish a bound on an unobserved point.

At 96 points A adds no new crossing in 176 or 271 yet still leaves wider maxima of 8.17086 and 8.10919 m. A wave already above the limit can also increase without being counted. In particular, **leaving the launch unchanged is the only acceptable choice in world 399**. Both stored changes introduce newly exposed locations. Leaving the field unchanged still leaves a wider wave above 8 m.

## Why a continuous lower bound is possible

The initial amplitudes and centre phases are fixed. Exchanging signs within a group changes only the odd transverse component. The difference between the startup elevations of two worlds at $(x,y)$ is a sum of at most 48 terms. Each includes the difference between two cosines with opposite phase shifts. It is odd in $y$, so absolute differences are unchanged at $-y$. Periodicity and this symmetry reduce the location domain to $[-576,576]\times[0,576]$ m.

Consider first the single prohibition in 152. Fifteen other worlds exclude B and no change from **lower** bounds on the linear range. Eight exclude A and no change. Together with 152 this gives 16 by 8 disjoint-action pairs. To defeat any one sensor it is enough to show that at every possible position, some pair differs by at most 1.10 m. Then the midpoint is an admissible common reading. The pair need not be the same everywhere.

The [cover calculation](../verification/cover.py) divides the half-domain into 768 by 384 squares of side 1.5 m. For each square and pair, take the largest absolute elevation difference at its four corners. Bilinear interpolation is a convex combination of these four samples. The deviation from it is at most the sum of the two one-dimensional interpolation errors. Each is bounded by the square of the spacing times the maximum absolute second derivative in that coordinate, divided by eight. If $a$ is the amplitude of a single travelling component and $k_x,k_y$ are each pair's wavenumbers, a bound for the sum is

$$
\frac{(1.5\,\mathrm{m})^2}{8}\sum_j 4a(k_{xj}^2+k_{yj}^2)
\le 0.016157822\,\mathrm{m}.
$$

For the corner calculation, the two factors of a difference term are bounded by one and two. Rounding each to an integer grid of scale $10^7$ with error at most two grid units costs at most seven grid units per product. The total allowance is 0.000033600 m. The checker verifies a signed 64-bit bound, uses integer enclosures for trigonometric inputs and restarts phase rotation every 24 samples. These allowances include spatial interpolation and rounding only.

Choose the pair giving the smallest upper bound independently in each cell. Even the largest of those bounds is at most **1.055297825 m**. This proves that every scalar point measurement fails somewhere at ±0.55 m. It also rules out any single probe under the stronger five-world objective. The [two-probe separation check](../verification/cover-receipt.json) and the simple rule above proves the exact minimum for the one-prohibition case.

## Why keeping a good instrument can cost another

For the five-world objective, include unchanged as a third possible action. Two worlds may share an action pairwise even when a larger set shares none. The [general design test](planner.md#why-it-works) considers all minimal conflicts of up to three worlds. A conflict admits a common reading at a sensor when the spread of the world's true readings is at most 1.10 m.

1. **Keep the original site.** Use lower loss bounds to avoid mistaking uncertainty for a prohibition. Of 390 minimal conflicts, 71 have a provably common report at the original site. The [second covering calculation](../verification/redeploy.py) considers only those 71. For a triple it takes the largest pairwise spread. Every possible location for a second probe admits at least one of these groups with spread at most **0.964139419 m**. Both sensors can therefore return reports consistent with the whole group. No added single site suffices.
2. **Construct a working triple.** Retain the original, add (441,291) and (−54,411) m. Use upper loss bounds in every world. There are 420 minimal conflicts, including 171 triples. At least one of the three readings separates each group. The rounded table guarantees the objective for every error strictly below **0.607403 m**.
3. **Relocate.** Instead use (−45,408) and (270,420) m. The same upper-bound calculation gives an open radius of **0.6044675 m**. Two relocated sensors therefore suffice at 0.55 m. Step 1 and the one-sensor obstruction give the respective matching lower bounds.

This is an exact minimum **number of sensors** for a defined decision problem. It is not a statement about the optimum price or precision of every possible installation. The two positions came from a [numerical search](../scripts/reposition.py) over 74,112 grid points, maximizing the smallest rounded separation. A pair must contain a separator for the hardest conflict. For each eligible first position, the search intersects the sets of second positions separating all remaining conflicts. The optimality of the number of instruments is independent of the floating search.

## Try to break it

Open **Decide**. Choose **Wider risk · original probe** and inspect the shared report. Switch to **Wider risk · move the probes**, load world 399, and inspect why the tool leaves it unchanged. Try allowing a missing reading. The **keep the original** option instead exposes the successful three-instrument panel. A prohibited action receives a score of at least 8 for that world. This is a constraint encoding, not a measurement of a wave.

~~~sh
python -B verification/cover.py
python -B verification/redeploy.py
python -m scripts.reposition --first
python -B verification/precision.py
python -m scripts.reposition
leviathan example guarded.csv --scenario relocate
leviathan decide guarded.csv --limit 8 --error 0.55 --out guarded.json
python3 -B verification/panel.py guarded.csv guarded.json
~~~

The first two commands rebuild the mathematical checks with NumPy and the supplied range table. The separate [wider challenge](policy-stress.md) supplies the numerical evidence behind the exclusions. Run the controls and paired replays in [the reproduction guide](reproduce.md#supplemental-experiments) to test those assumptions independently.
