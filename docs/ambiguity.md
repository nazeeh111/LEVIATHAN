# Which simulation should come next?

A command failed in world 4. Suppose six gauges have already reported their values and world 4 is still plausible. Which other possibilities must we test before recommending a replacement?

LEVIATHAN asks for every state that could look the same as the failed one **under any allowed observation**. That question is broader than replaying a single measured report. The [linear decision table](planner.md#test-control-under-wider-constraints) defines the possibilities. The [third-order solver](catalogue.md) challenges the replacement in each one.

## Try it

Open the [lab](../LEVIATHAN.html). In **Decide**, choose **Survey · Two pairs · exclude cubic failures**. Under **Test every possible report**, use worlds **4** and **846**. The answers cover thirteen possible seas. The only shared action is **A2**. Enter 846 on its own and leaving the launch unchanged becomes an option too. In **Experiments → Sensor and control design**, open the thirteen-world comparison for the measured outcomes.

With the package [installed](reproduce.md), run these commands from a source checkout.

~~~sh
leviathan example challenge.csv --scenario veto2
leviathan neighborhood challenge.csv --case 4 --case 846 --limit 8 --error 0.55 --by 0 --out coverage.json
python3 -B verification/neighborhood.py challenge.csv coverage.json
~~~

Use another [decision CSV](planner.md#bring-a-new-system) and repeat `--case` for each named state. A trigger is a state whose possible reports you want to cover. A model can use an arbitrary name, instrument and loss unit. All eligible sensors are assumed to be present, up to `--missing` known outages. The reported worst loss measures the consequence of an action. Sensor prices do not enter this calculation.

## Why the search is complete

For a given sensor, expand both worlds’ closed intervals by the error allowance at both ends. A common reading exists exactly when the intervals intersect. Count the sensors available by the deadline for which they do not. If that count is no more than the outage allowance, lose those sensors and take any point in the remaining intersections. That constructs a shared report. If more sensors disagree, some disagreement must be observed.

The rule uses independent componentwise bounds. Reports can differ across pairs. We need only states directly sharing a possible report with a trigger. Following a chain of overlaps could add states that no report from the original trigger could explain.

A fixed action works throughout these reports precisely when its upper loss is strictly below the limit in every world of this union, under the stated interval model. A single witness with lower loss at or above the limit disproves that action. If every fixed action is ruled out, the software says `no_fixed_action`. A policy adapting to the actual report might still work. If measurement or loss correlations are known, encode them by restricting the rows, or the box model can be conservative.

## The actual challenge

In the [transfer study](transfer-control.md), B2 created new exposure in worlds 4 and 846. We held the six startup probes and the two corrected schedules fixed. The trigger sets use the coarse exclusions. In this run both numerical resolutions veto the same four changed commands, even though one command causes an extra exposed site on the finer grid.

| Trigger | All states sharing at least one possible report | Common choices after coarse exclusions |
|---|---|---|
| 4 | 4, 12, 260, 268, 269 | A2 |
| 846 | 79, 86, 342, 582, 590, 838, 846, 972 | A2, unchanged |
| Either | The union of these two lists | A2 |

The [follow-up plan](ambiguity-plan.md) records the failed pre-run assertion that the second group also required intervention. This error was caught before simulating the new cases. We kept the originally proposed A2 and the matched untreated comparison. For the union, the largest conservative inner bound under A2 was 7.398561 m in the linear table. The outer criterion also passed. The separate [adaptive experiment](adaptive.md) changes which readings are queried. Here the report sets always use all six.

### What happened under nonlinear evolution?

The comparison required 52 fields. Ten already existed and 42 were computed for this follow-up. Nine worlds were outside the earlier transfer design. Earlier work had already explored the full linear family and a separate untreated catalogue. The nine cases are new for this paired control test.

| Measured result | 96 grid | 144 grid |
|---|---:|---:|
| Largest inner range, untreated | 8.3056 m | 8.3341 m |
| Largest inner range, A2 | 6.8745 m | 6.8009 m |
| Largest complete wave over the 628 survey sites, A2 | 7.8766 m | 7.8918 m |
| A2 passes both sampled requirements | 13 of 13 | 13 of 13 |
| Additional cases passing both | 9 of 9 | 9 of 9 |

All thirteen A2 runs on each grid passed the sampled criteria. In world 838 on the finer grid, the largest complete wave on the wider survey increased from 7.55618 to 7.59674 m. A pass allows subthreshold increases. The maximum may move between points, so this last comparison is a difference of survey maxima. The exposure test itself always compares matched locations.

The strongest defensible result is conditional. **If the linear pilot report is compatible with either trigger, and the true state is in the stated family, A2 passes the linear conditions for all states explaining that report.** At both tested numerical resolutions every such state also passed the sampled cubic replay. This does not establish a continuous nonlinear bound. The test assumes a linear pilot followed by a repeat launch and ignores the physical transformation from programmed delays to an actual sea. Arbitrary report errors, currents, breaking and observation drift remain outside the test.

### Reproduce the fields

First complete the [paired control calculation](transfer-control.md#reproduce) in `runs/local/guarded`. The additional study reads those inputs without altering them. It checks the plan, command inventory, original calculations and every reused fingerprint.

~~~sh
python -m leviathan.ambiguity --base runs/local/guarded --out runs/local/ambiguity
python3 -B verification/ambiguity.py --base runs/local/guarded --fields runs/local/ambiguity
~~~

The second command without paths uses the released [comparison](../verification/ambiguity.json), [original transfer](../verification/guarded.json), linear action tables, pilot intervals and associated program files. No local field files are needed for that check. It independently reconstructs the six-gauge decision table, both sets of possible states, the fixed alternative and every new exposure in the stored lists. With both paths it recomputes the comparison from the 628 numerical heights per field. An optional partitioned computation uses `--parts N --part I` for I from zero to N−1, followed by a single unpartitioned `--finish` after all partitions have completed.

[See the decision proof](combined-design.md) · [Check the measurement cost](adaptive.md) · [Study guide](index.md)
