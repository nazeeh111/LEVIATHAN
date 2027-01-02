# Five requests, six installed gauges

On three wave-control tables, every fixed subset of five available gauges fails somewhere. Choosing which reading to request next reduces the worst case from **six to five**. No ordering or branching strategy can guarantee the decision with four requests. This minimum counts requests from six installed sensors. The [placement experiment](placement.md) asks how many gauges to install if their positions are free.

The action depends on the pilot. The next question can too.

![Three paths through the same sequential strategy and the number of states left after each answer](figures/questions.png)

## Run the experiment

Open [LEVIATHAN.html](../LEVIATHAN.html) and choose **Decide → Survey · Two pairs · exclude cubic failures**. Under **Ask one question at a time**, reveal a difficult reply. Each row shows the remaining possibilities. Choose **Run to decision**, then try **Choose a world** and compare how soon the strategy can stop. With **My readings**, a report outside the listed states stops the decision.

| Step | Gauge | Possible reply (m) | Worlds still compatible |
|---:|---|---:|---:|
| 0 | — | — | 1,024 |
| 1 | P1 | −1.325891 | 215 |
| 2 | P4 | 0.320893 | 73 |
| 3 | P6 | −0.301550 | 26 |
| 4 | P2 | −2.346209 | 3 |
| 5 | P3 | −2.387421 | 1 |

This is a constructed worst-case interaction on the [updated decision table](transfer-control.md#can-we-avoid-a-failure-by-changing-only-the-decision). It ends with A2. A single sequence can demonstrate the cost of this policy. To rule out *all* four-request policies, the checker needs the branching adversary described below.

| Prepared decision table | Best fixed cost | Best sequential cost | Strategy nodes | Adversary nodes |
|---|---:|---:|---:|---:|
| One timing revision, `single` | 6 | 5 | 4,699 | 411 |
| Two timing revisions, `dual` | 6 | 5 | 5,002 | 394 |
| Two revisions with measured exclusions, `veto2` | 6 | 5 | 5,255 | 392 |
| One revision with measured exclusions, `veto1` | Impossible | Impossible | — | 64 |

Each request costs one, all six readings are available at startup and each has a ±0.55 m error in addition to the table's outward rounding. The threshold is 8 m. An error anywhere inside its allowed interval is possible. The strategy need not identify the state when compatible states share an action. In the last row, even knowing world 5 exactly leaves no allowed action.

## A different problem in five lines

Suppose a zone report costs one unit. Inspecting a western component costs three units and inspecting an eastern component costs two. The inactive component can give any reading from 0 to 4. One of two actions must be chosen with loss strictly below 1. Here is an illustrative engineering table, with no calibration to equipment.

~~~csv
world,read:Zone,read:West:3,read:East:2,loss:Open,loss:Close
W1,0,0,0..4,0,2
W2,0,4,0..4,2,0
E1,4,0..4,0,0,2
E2,4,0..4,4,2,0
~~~

Paste the table in **Decide**. Use limit 1, error 1, no lost sensors and deadline 0. Choosing every sensor in advance costs six. Choose **Find a sequential strategy**. Read Zone, then only the active component. The worst cost is four. Set error to 2. At the touching endpoints, all four worlds can share a report. No choice of order can fix that ambiguity.

## Use the command line

After [installing the project](reproduce.md), select an example or supply another [decision CSV](planner.md#bring-a-new-system). The compact response gives the next sensor, compatible world count and minimum remaining cost. The optional file contains the full branching evidence. Use a fresh filename for each check.

~~~sh
leviathan example cases.csv --scenario veto2
leviathan adaptive cases.csv --limit 8 --error .55 --by 0 --worst --out policy.json
python3 -B verification/adaptive.py cases.csv policy.json
leviathan adaptive cases.csv --limit 8 --error .55 --by 0 --read P1=-1.325891
~~~

The last command recomputes an optimum conditional on one known answer. Alternative optima can choose different sensors. Repeat `--read` for every earlier answer. A lost response uses `--read P1=lost` and requires a sufficient original `--missing` allowance. Previously requested sensors have already incurred their costs. A prefix given by the user need not follow the original policy. A guarantee after a prefix does not establish a guarantee for every possible prefix.

The browser's **Save policy** exports the strategy under the initial settings, without subsequent test replies. The command line stores any supplied prefix with the strategy. For a browser download, also save the CSV and run the same [independent checker](../verification/adaptive.py) on both files. To verify the three positive wave designs and the failed control without regenerating the policies, run `python3 -B verification/strategies.py`.

## Why the proof covers a continuum of replies

A state consists of the currently compatible rows, the unused sensors available by the cutoff, the remaining outage allowance and a remaining cost budget. All retained responses must fit one underlying row. Each sensor can be requested once. The adversary can return any allowed value for that row or consume an outage. All observation errors are bounded componentwise, with no distribution or cross-sensor constraints.

- Stop when one action has upper loss strictly below the limit in every compatible row. A row on which every action works cannot obstruct a decision. The solver can omit such rows when constructing the proof. They stay in the live compatibility and outside-support checks.
- A request is affordable when its price fits the remaining budget. It works only if the lower budget suffices for **every possible answer**, including a missing reply when permitted. An outage still costs the listed price. Its effect is to remove that query without learning a value.
- For any reply, take the smallest upper endpoint of its compatible intervals. All of those closed intervals contain that endpoint. The endpoint may fit even more rows. A strategy that works on this larger set works on the subset. It is therefore enough to check maximal overlapping sets. The implementation processes starts before ends at a tie so that a single shared point counts.
- The search tests attainable sums of sensor prices. The proof at the lowest working cost gives the chosen sensor and its unresolved branches recursively. For the lower bound, at one unit less, the adversary supplies a possible reply for **every** affordable choice. Each branch keeps a nonempty consistent set until no affordable question remains and every action fails somewhere. Every resulting path could have arisen from a single hidden world. The order of requests itself reveals no further information.
- The verifier computes its own intervals using decimal arithmetic. For each node it checks all right endpoints on the remaining rows, containment in the claimed strategy branches, outage accounting, affordability and every adversarial response. Exact comparison of the lower and upper bounds establishes the minimum in the finite table. See the [search](../leviathan/adaptive.py), [policy interpreter](../leviathan/replies.py), [test games](../tests/test_adaptive.py) and [initial questions](adaptive-plan.md).

Action bounds can also leave the result unresolved. If the upper-loss game is impossible the solver repeats with lower losses. Failure even under those optimistic outcomes establishes impossibility in this model. A gap between the two games requires tighter information. Search limits terminate without a conclusion. Sensor deadlines refer to measurements already available. The game ignores wall time for choosing, communicating and processing successive requests.

## Does numerical rounding decide the minimum?

Some entries in the loss table straddle the threshold. The conservative calculation rejects those commands. A second [adversary](../verification/lower-strategies.json) gives them the benefit of the doubt. It also makes the pilot observations harder for the adversary to imitate. The true computed reading lies in an interval no wider than one micrometre. The new test uses a reply allowance of 0.549999 m around that interval. Any chosen reply must then lie within 0.55 m of **every possible true value** in the enclosure.

Even under these favorable conditions four requests fail for `single`, `dual` and `veto2`. Dropping any of the six gauges in advance also leaves a pair of states with incompatible actions that the other five cannot distinguish. For `veto2`, omitting P1 leaves states 4 and 68. Omitting P3 leaves 0 and 1. The [second reader](../verification/strategy_floor.py) checks every omission and every affordable adversarial reply. Run `python3 -B verification/strategy_floor.py` to check these stronger exclusions.

## What if we move the gauges?

A separate bound covers **any fixed positions on the continuous startup surface**. It works for the 68 ms design with 625 wider sites and for both revised 628-site menus. Each of 34 weighted pairs in a menu requires disjoint actions. Their sign differences are identical across the three lists even when the pairs of world numbers differ. A sensor can separate a pair only if its true levels differ by more than 1.10 m. Every required pair needs at least one separating sensor.

The [integer reader](../verification/common_packing.py) divides the periodic half-surface into 294,912 cells, using reflection for the other half. For every difference, the common sign groups cancel. The curvature and rounding errors include only the remaining groups. The bilinear interpolation of the four corners lies between their extrema. Adding the bounds for pure curvature along both axes and the corner uncertainty gives a conservative test of whether one position in a cell could possibly separate the pair.

The [weights](../verification/common-weights.json) sum to 3,053,521. In any cell, the combined weight of all possibly separated pairs is at most 1,000,001. Even three such cells cannot cover all requirements. This counting argument alone excludes three fixed positions.

The [stronger placement proof](placement.md#why-four-fixed-gauges-cannot-work) follows 355 incompatible pairs through every possible assignment of four fixed positions. Even allowing only ±0.53 m error, no assignment survives. Together with the six-gauge constructions this leaves **five or six fixed positions** at ±0.55 m for the 68 ms design and each individual linear 628-site menu.

If the operator may choose **either** timing revision after the pilot, [five fixed gauges suffice](placement.md) in the combined 628-site problem, even with the earlier measured exclusions. Four remain impossible. This changes the action menu. The [later failure](repair-test.md) tests the model behind those choices. Whether a strategy can select new physical positions from earlier replies at lower cost remains a separate question.

[Inspect timing costs](combined-design.md) · [Challenge a replacement on compatible states](ambiguity.md) · [Study guide](index.md)
