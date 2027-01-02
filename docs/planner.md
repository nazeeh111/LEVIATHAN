# Design a measurement for a decision

A wave tank operator wants to select a launch. A structural engineer wants to avoid resonance. Each could invest in reconstructing the whole system. A cheaper question is often enough. **Which possibilities still require incompatible actions?**

The decision designer takes a table from an experiment, simulator or analyst. It finds a cheapest set of measurements that suffices by a deadline, including an allowance for lost instruments. It can return an explicit shared report that defeats every action. It can also test the rule on a second table of cases. This is a finite worst-case analysis, without a frequency model for the rows.

[How we posed the problem](decision-design-plan.md) · [Wave experiment](startup.md) · [Structural experiment](structure.md) · [Later field observations](panel-trial.md)

## First experiment

In the downloaded [laboratory](../LEVIATHAN.html), choose **Decide** or press **7**. Start with **One bit at launch**. The first report, 0.630110 m, is consistent with two very different untreated seas. The chart shows which actions remain defensible as the reading changes. Click a bar or type the reading. The exact numerical result takes precedence at a boundary finer than a pixel.

Change the study to **Three commands · changed pilot**, keep the extra error at 0.05 m and allow one lost sensor. Choose **Solve**. Clear the readings, then supply a subset. Change to **Structure · uncertain phase** with zero missing sensors. Test 1,000 unfamiliar drives. Allow one missing sensor and solve again. Inspect the common report and the action it rules out in each world.

Use **Use your own CSV** to paste a table or select a file. The input and results stay in the window. **Save CSV** and **Save check** are deliberate local downloads that may include your own values or row names. After a challenge, also save the test CSV. The general experiment export contains the reference study and excludes pasted tables and readings.

To reproduce the oscillator example from the repository with the [package installed](reproduce.md), run the following in a directory with fresh filenames.

~~~sh
leviathan example table.csv --scenario drift
leviathan example test.csv --scenario trials
leviathan decide table.csv --limit 1 --error 0.25 --by 6 --read Late=0.8 --test test.csv --out plan.json
python3 -B verification/panel.py table.csv plan.json --test test.csv
~~~

The [independent checker](../verification/panel.py) uses the standard library. It works on checks exported from either interface. Supply the exact CSV used in design. Omit the test argument for a design without a challenge. The checker recomputes the design claims and prints file digests. It cannot judge whether a simulator or a measurement is physically valid.

## Test control under wider constraints

The survey tables combine the same 1,024 pilot states with three possible actions. The score is the upper or lower range bound in metres, raised to at least 8 when a new 8 m complete wave occurs at a matched outside site. Choose limit 8. An encoded veto is a decision constraint. It does not claim to measure an 8 m wave inside the square.

| Example name | Meaning |
|---|---|
| `unavailable` | A world without an acceptable action before the corrections |
| `sampled`, `between` | The same 67 ms change with sampled or continuous outer comparisons |
| `adjusted`, `ceiling` | The 68 ms correction with two alternative pilot layouts |
| `perfect`, `oracle` | The best one- and two-pair corrections with perfect information at 628 sites. Noisy sensors can defeat them. |
| `veto1`, `veto2` | Add the observed failures of the sampled cubic solver to each corresponding linear menu |
| `single`, `dual` | The best corrections for componentwise pilot errors of 0.55 m at the same 628 sites |

See the [coupled design](combined-design.md) for what has been proved and the [transfer study](transfer-control.md) for where the model changes. The `ceiling` example uses 0.645939 m in the rounded table. The others use 0.55 m. Enter a table directly with `#design/dual` or choose a survey case in **Decide**.

## Compare five-gauge layouts

These tables let the operator choose **either** timing revision after the pilot. The five possible actions are A1, B1, A2, B2 and unchanged. Use limit 8, error 0.55 m, deadline 0 and no outages. An exclusion raises a score to at least 8. Each row in this comparison is a separate problem.

| Example | What to look for |
|---|---|
| `first-five` | The original five locations work in the linear model. |
| `screened-five` | The earlier cubic exclusions leave seven conflicting triples at those locations. All incompatible pairs are separated. |
| `add-sixth` | Keep those five locations and test G6 as a possible addition. |
| `revised-five` | A different five locations work with the earlier exclusions. Choose A1 under **Compulsory report**. States 26, 114 and 312 could all give this report. |
| `fault-five` | Excluding A1 in 114 leaves 114 and 312 with no common action despite a shared report. |
| `near-five`, `moved-five` | Two different moves of G1 resolve the conflict. The follow-up cubic replays use only `moved-five`. |

Open **Sensors → Place gauges** to try [other locations](placement.md) and compare [objectives for a new gauge](site-comparison.md). **Control → When control fails** shows [what happened to A1 in 114](repair-test.md). The five-gauge checks apply to the linear model and any listed exclusions. The nonlinear simulations challenge specific choices.

## Keep the installed sensors and add one

In **Which extra measurement would help?**, mark every candidate, enter the error on the new sensor and choose **Compare candidates**. All unmarked readings available by the deadline stay installed. The comparison tests each candidate separately. A lost response may include the new instrument. Check **Allowed error** carefully. Exactly at the displayed limit, conflicting states can share a reading.

For `add-sixth`, select only G6 and try 1.46 m, then 1.461 m. The result changes even though the error on the installed sensors stays at 0.55 m. The ordinary panel solver applies a common error to every sensor. Use the [one-addition check](augmentation.md) for different allowances and its [independent reader](../verification/augmentation.py) for the saved result.

## Let the answer choose the next test

**Ask one question at a time** searches for the lowest possible worst-case query cost using the sensors available by the deadline. Choose **Find a sequential strategy** on your own table or open `#design/veto2` for a checked example. Select **My readings** to answer only the queries requested. The cost includes lost responses. This assumes that reading an instrument takes no extra time and that the available sensors are already installed. [Check both the strategy and its lower bound](adaptive.md).

**Test every possible report** works in the opposite direction. Give a world name, and optionally a second one, to find every state that could look like either of them. The lab searches for one action permitted across that whole union. It uses every available sensor and any allowed outages. [See the independent calculation and the paired simulations](ambiguity.md).

For a different way to choose experiments, [find indispensable actions](indispensable.md) in your own table. Look for a report that leaves only one action and check which states could generate it. These cases give a simulator a precise target. A failure can invalidate a decision even if most states give the operator several options.

## Bring a new system

Write one row per possible world. A world can be a latent state, a bounded cell of a continuous family or a particular model under one set of initial conditions. Use decimal numbers, including signs, or a closed interval written with two dots.

~~~csv
world,read:Near:1:0,read:Far:3:4,loss:Hold,loss:Shift
West,1,2,5,9
East,1,3,8..9,6
South,0,3,4,5
~~~

Save the example as a CSV. Require loss strictly below 8 with 0.1 additional error and a deadline of 4. The Near sensor cannot tell West from East. Far can. A Far reading of 3 leaves East and South. Shift has worst loss 6 across those two. Set the deadline to 3. The earliest conflicting worlds now admit a common report, and there is no timely guarantee.

| Field | Meaning |
|---|---|
| `world` | A distinct, nonempty identifier. Start with an ASCII letter or digit. Spaces, dots, hyphens, slashes and underscores are allowed. Maximum length 48. |
| `read:name:cost:time` | One scalar reading. Cost is a positive integer and ready time is a nonnegative integer. Omit both for cost one and time zero. Omit time alone for immediate availability. Include processing and transmission time in the ready time. |
| `loss:name` | Consequence of a stored action under the world on this row. All losses share one scale. Lower is better. Include a do-nothing action if that is an option. Encode multiple hard constraints by the largest normalized violation. |
| `--limit` | Every allowed action must have loss **strictly below** this number in every compatible world. Equality fails. |
| `--error` | Extra nonnegative allowance added on each side of each sensor interval. If sensors use different units, put their own uncertainty into their cells and leave the extra error at zero, or normalize first. |
| `--missing` | Maximum number of selected readings that may be absent. Missing identities are visible. A wrong value pretending to be a valid reading is a different problem. |
| `--by` | Latest acceptable ready time, inclusive. Default 1,000,000. The rule can use only those readings available by that deadline. |
| `--read` | Supply once per known reading, such as `--read Far=3`. A partial report is evaluated on its own merits, even if the overall design fails. |
| `--test` | Separate file with the same header, new world names, actual **point** reports and measured or bounded losses. All selected readings are present for this test. The training rule stays fixed. |

Place all reading columns before losses. Use plain or individually quoted cells without embedded commas or newlines. Use up to six decimal places and absolute values at most one million in a design table. The tool accepts individual measured readings and test readings up to two million in magnitude so every endpoint remains representable after adding the error allowance. Clocks and costs also have an upper bound of one million. Identifiers are unique ignoring case within the set of rows and within the set of headers. Supplied reading keys match the original capitalization. Cells cannot be blank. For an unknown quantity supply a defensible bound. Do not use a future measurement in a reading column.

There are limits of 4,096 rows, 12 candidate sensors, eight actions, two million characters, 400,000 pattern-search steps and 1,000,000 minimal conflicts for menus with three or more actions. For two actions the maximum bipartite comparison of 2,048 by 2,048 is supported. If a search reaches its limit it stops without a conclusion. A large table can occupy the browser during an exact search. The command line is preferable for large batches.

## Find what would make a failed design work

Select **Find a workable change** or add the `--alternatives` flag to a `decide` command. The designer keeps the loss requirement fixed. It calculates the largest tolerable extra error, earliest later deadline and highest achievable outage allowance, changing only one at a time. This is an engineering requirement for a different instrument or operating condition. Changing an input does not improve a real sensor.

Each proposed design is checked along with its failure one tick, one millionth of extra error or one outage beyond the proposed setting. If no change to that variable alone can certify the task, the check includes the failed extreme. Feasibility is monotone in each of these three allowances. Save the check **before** applying a suggestion to include those boundary records. The independent checker tests both sides.

## How to read a result

- **Guaranteed** means the proposed panel is sufficient in the stated uncertainty boxes. The upper bounds suffice.
- **Impossible** means even the lower loss bounds force a conflict for every available panel. The witness gives a set of worlds, a possible sensor outage, one common measurement and the world blocking each action. A box may be an overestimate of what nature permits. Check the witness against the physics.
- **Unresolved** means the upper bounds preclude a guarantee and the lower bounds permit one. Sharpen the loss bounds or subdivide the uncertain cells.
- **Outside model** means no listed world admits the supplied report. The tool withholds a decision and shows the smallest extra uniform error needed to touch any world. Enlarging error after seeing a surprise changes the problem.

The returned frontier retains a representative of every nondominated cost and time pair. Lower cost wins, then earlier availability, then fewer readings, then the smaller binary mask with the first column as its least significant bit. Equal-cost alternatives can have different error tolerance. The margin applies to the selected panel. For a given report the designer ranks permissible actions by the largest loss upper bound among remaining worlds, breaking ties in column order. This rule can differ from a particular fixed threshold implementation.

In a challenge the software never uses the test losses to select the action. It counts how often the chosen action passes, fails or straddles the loss limit and how often it abstains. An **escaped bound** occurs when the measured lower loss exceeds the predicted upper loss. This diagnostic overlaps the other counts. A missed bound can matter even when all actions taken satisfy the limit. Distinct world names are a simple guard. They do not establish a genuinely independent test.

## Why it works

For world $i$, let $A_i$ be the set of actions whose upper losses are below the limit. Call a set of worlds $C$ a conflict if their acceptable action sets have empty intersection. It is minimal if removing any member restores a common choice. A minimal conflict has at most as many members as there are actions. Each member must rule out some action that all the others would accept. Two members cannot use the same action for this argument.

For a reading $j$, let $[l_{ij},u_{ij}]$ be its interval before the extra error $e$. Define the gap

$$
g_j(C)=\max_{i\in C} l_{ij} - \min_{i\in C}u_{ij}.
$$

A common measurement is possible precisely when $g_j(C)\leq 2e$. Equality counts as overlap. Sensor $j$ separates the conflict when $g_j(C)>2e$. If up to $k$ readings can be lost, a panel works **if and only if** every minimal conflict is separated by at least $k+1$ distinct selected sensors.

For necessity, lose all the separators of a deficient conflict. In each remaining interval intersection pick one value. The product of these values is a report shared by the whole conflict. No common action works. For sufficiency, suppose there were a report with no acceptable action. Its compatible worlds would contain a minimal conflict. One separator of that conflict must have survived, contradicting the common report. This argument assumes Cartesian products of intervals. Correlated measurement constraints can make the necessity direction too pessimistic.

The open error radius for the selected working panel is half the smallest, over all minimal conflicts, of the $(k+1)$-st largest gap among selected sensors. At that radius an adversarial report first exists. With no conflicts, a constant command suffices. No amount of lost information hurts it.

The [solver](../leviathan/planner.py) groups worlds by acceptable actions, keeps only minimal conflicting combinations and takes their Cartesian products. It eliminates redundant measurement constraints, checks all available panels and records the active witnesses. The [browser implementation](../leviathan/web/planner.js) follows the same specification. The [checker](../verification/panel.py) separately covers denied actions by recursion, tests the supporting witnesses and enumerates sensor subsets. The [small-system tests](../tests/test_planner.py) instead enumerate the endpoints of actual possible reports and all losses of instruments.

## When a conflict is an artifact of the model

The [refinement routine](../leviathan/refinement.py) can turn a solver witness into a new experiment. It works with a physical interval evaluator that encloses all sensor values and losses over a specified range of parameters. It cannot infer trustworthy bounds by subdividing a CSV of samples. Start with a candidate panel and a set of rational parameter cells. For every world in a blocking report, try halving each of its parameter ranges in turn. Score the two descendants by whether they still block the decision, then by the worst residual overlap and the sum of overlaps. Prefer the split that does best by those criteria. Check that the children's bounds nest inside the parent's. Replace the parent with both children and repeat until the design succeeds or the search reaches its budget.

The [worked adapter](../scripts/refine.py) uses the Middle instrument and its physical oscillator model. Its [separate checker](../verification/continuum.py) reconstructs the full partition from the split log and checks the final rule with interval arithmetic. A new adapter must justify its own bounds. The refinement can return unresolved even if a tighter model would succeed.

## Where to stop trusting a table

A finite guarantee extends to an unfamiliar physical state only if the state belongs to a covered world and all the measurement and outcome bounds remain valid. If uncertainty is correlated, measurements are biased, the available controls change or observations arrive late, update the table. Where possible, derive outer bounds from governing equations and then test with a separate model. The [steady oscillator](structure.md) shows how to do that. The [Irish test](panel-trial.md) and its [one-addition follow-up](augmentation.md#when-an-extra-reading-hurts) show how badly a historical table can mislead.
