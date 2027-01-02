# Five gauges anywhere in the model tank

A laboratory already has five gauges. They separate enough cases to choose a launch. A more detailed simulation disqualifies four of the choices that the original model allowed. The operator can move one gauge, buy a sixth or start over. Which options still work?

**No single move repairs this layout.** Keeping all five and adding one near (−317.770, 58.995) m works. A different five-gauge layout also works. Four gauges fail even if the operator is free to place them anywhere and tolerate slightly less measurement error.

This is a computational result for a repeatable mathematical launch. It uses a larger action menu than the [six-gauge sequential experiment](adaptive.md). Nobody has demonstrated a way to repeat an ocean wave field and program its incident phases in this manner.

## What the operator can choose

Fix the 1,024 sign patterns in [the original family](phase-twins.md). Place all gauges before observing anything. Each measures one point elevation at the pilot start, 75 s before nominal focus. Each reading can independently err by up to 0.55 m in either direction. Errors may coincide and nothing is assumed about their distribution.

On the repeat launch the operator may leave the field unchanged or use **any of the four already prepared programs**. A1 and B1 include the one-pair change of −413 ms at index 16. A2 and B2 include the two-pair change of −162 ms at index 16 and +162 ms at index 35. Both program families must be available at decision time. This changes the choice set relative to a lab that commits to just one family before the pilot. Every final programmed delay remains within ±260 ms. The revision size measures a change from an earlier setting.

Use the [same linear requirements](combined-design.md). Keep the temporal range below 8 m at every point of the protected 24 m square for the full 36 s. Introduce no new complete wave of at least 8 m at any of 628 surveyed sites. Existing exceedances may remain or worsen. The two additional assumptions tested here are separate.

- **Linear.** Use the certified linear calculation alone.
- **With exclusions.** Keep those requirements and disallow every state and action combination that failed in either of the [two sampled cubic calculations](transfer-control.md). Four involve changed commands. They rule out B1 in state 5, A1 in 384 and B2 in 4 and 846. The rule includes failed untreated trials too. It cannot exclude failures that have never been simulated.

## The experiment to try

Open the [offline instrument](../LEVIATHAN.html) and choose **Sensors → Place gauges**. Compare the original and revised layouts. With the first layout, switch on the exclusions. Ask which readings the three highlighted states can share. Then move the proposed sixth gauge and watch the weakest of the seven separations. The map is a numerical preview. The proof below covers points between the map pixels.

| Gauge | Original east, north (m) | Revised east, north (m) |
|---|---:|---:|
| 1 | −44.563, 402.506 | −290.992, 435.001 |
| 2 | 322.765, 72.012 | −278.263, 242.492 |
| 3 | −282.437, 398.773 | −108.713, 421.582 |
| 4 | 440.994, 305.938 | 221.636, 405.146 |
| 5 | −467.849, 61.554 | 281.732, 389.094 |

The coordinates specify the mathematical design exactly. Distances, the choice of sites and the precision of these coordinates carry no deployment recommendation.

| Test at ±0.55 m | Smallest certified spread (m) | Groups that can defeat the decision |
|---|---:|---:|
| Original five, linear | 1.100095 | 0 |
| Original five, with exclusions | 0.801517 | 7 |
| Revised five, linear | 1.100137 | 0 |
| Revised five, with exclusions | 1.100137 | 0 |

The last layout clears the 1.10 m separation requirement by just **137 micrometres** in the weakest case. The exposure comparison is at 628 sites. It gives no protection at unexamined sites, no tolerance to errors in the phase model and no license to round the site coordinates arbitrarily.

## Why checking pairs misses the failure

List each state's acceptable actions. A conflict is a group of states with no common action. It is minimal if removing any one state restores a choice. Each member must uniquely block at least one action, so five actions require examining groups of at most five states. Two states with identical acceptable actions cannot both be needed in a minimal conflict.

The reported value at each gauge lies in the true value's closed error interval. A group can share a report precisely when all these intervals overlap at each gauge. For point values and error radius 0.55 m this means the largest minus smallest true elevation in the group is at most 1.10 m at **every** gauge. Equality fails to separate. A decision works for every possible report if and only if every minimal conflict is separated somewhere. To act, intersect the choices of the compatible states. If no state fits, decline to decide.

The [construction reader](../verification/five_gauges.py) rounds true levels outwards to millionths of a metre. A lower bound on a group's spread is the largest lower endpoint minus the smallest upper endpoint. Reverse the endpoints for an upper bound. For a positive result grant an action only when its upper loss clears the threshold. For an exclusion grant even an uncertain action when its lower loss could pass. The two passes need not examine the same family of groups.

With exclusions the conservative calculation checks 3,868 pairs, 275,678 triples, 200,080 groups of four and 43,680 groups of five. The first layout separates **all the pairs**. Exactly seven triples remain, even in the optimistic calculation. All contain state 384. The other two members are 128 with one of 665, 669, 913, 921 and 925, or 136 with 665 or 921.

## Why four fixed gauges cannot work

The [witness](../verification/placement-witness.json) names 355 pairs with no common action even under optimistic treatment of the loss bounds and with **no** cubic exclusions. They also have no common choice under the earlier 68 ms design at 625 sites. Removing options cannot fix a conflicting pair. This lower bound therefore applies to each of the two 628-site menus separately, their union, and those choices with exclusions. It also applies separately to the 625-site design.

1. Divide the 1,152 m by 576 m half-period into 294,912 cells. Reflection changes the sign of each difference and leaves its magnitude unchanged. The [integer surface calculation](../verification/cover.py) bounds the maximum absolute difference in a cell by the largest of four corner magnitudes plus rounding and interpolation allowances. For bilinear interpolation with side length $h$, the latter is bounded by $h^2/8$ times the sum of bounds on the two pure second derivatives. Groups with identical signs cancel.
2. For each pair, retain every cell where the upper bound exceeds **1.06 m**. This gives the controller the easier task of tolerating 0.53 m error. Treat each cell as if it could make all its possible separations simultaneously, even when they require different positions inside it.
3. Give each of four slots the full set of cells. Read the next pair from the proof. For every slot that could separate it, intersect that slot's remaining set with the pair's cell set and follow that branch. Unused slots are interchangeable. When no slot can take the pair, the branch fails. If any open branch remains at the end, reject the proof.

The [reader](../verification/placement.py) closes 23,898 leaves in 81,258 nodes. It does not have to trust the search that chose each split. A covered assignment would survive at least one branch at every step. Together with the construction, this proves that **exactly five fixed positions** are required for the combined menu at every common error radius from 0.53 m through 0.55 m, with or without the exclusions. For each individual **linear** menu the proven interval is now **five to six**. With the measured exclusions the one-pair menu is impossible even with perfect information. In [state 5](transfer-control.md#can-we-avoid-a-failure-by-changing-only-the-decision), only B2 survives in the combined menu. The two-pair menu with exclusions still permits a six-gauge solution. A strategy that selects arbitrary new locations after earlier readings is a different question.

## When the original five have already been installed

**Moving one.** For each choice of gauge to remove, the witness supplies four to seven conflicting groups. The other four installed gauges cannot separate those groups, even with favorable interval endpoints. The replacement must separate every group by itself. For four choices of removed gauge the initial cell bounds rule out every position. For gauge 4 only three cells survive. Testing their four subdivisions closes all three. Moving two or more is a separate optimization problem.

**Adding one.** The extra gauge needs to separate only the seven surviving triples. At a location, take each triple's largest difference and then the smallest of those seven differences. Call this score $D$. An additional error radius $e$ works exactly when $2e < D$. The original five retain their ±0.55 m allowance.

At (−317.770, 58.995) m the reader bounds $D$ below by 2.921531 m. Over **all** positions it bounds $D$ above by 2.921532 m. Twelve original cells needed refinement, with 336 boxes checked including those roots. Thus the supremum of the added gauge's tolerated error lies between 1.4607655 and 1.460766 m. For example ±1.46 m works at the displayed point. Equal endpoints are ambiguous, so rounding this allowance up to ±1.461 m would fail.

## How to check the result

From a checkout with NumPy installed, run the two independent calculations in order. They write JSON to standard output. Compare with the [construction](../verification/five-gauges.json) and [placement](../verification/placement.json) records. The second calculation uses the supplied first record, which must match the first calculation. The full proof command in the [reproduction guide](reproduce.md) checks both and their upstream surveys.

~~~sh
python3 -B verification/five_gauges.py
python3 -B verification/placement.py
~~~

The development search used relaxed cell covers, proposed layouts on a grid, counterexamples to those layouts and continuous local optimization. It used the same 1,024 states to find and check a design. The checks are exhaustive under the stated model. They are not a forecast test on unseen events. The [field trials](forecast-trials.md) ask a different question.
