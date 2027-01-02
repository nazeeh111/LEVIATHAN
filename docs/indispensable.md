# Which simulations could overturn the decision?

Suppose you can afford only a few high-resolution simulations. In one wave model, a single failed launch in state 114 was enough to defeat a five-gauge design. Replaying only that launch after moving a gauge would miss **every state in which the same program is now compulsory**.

LEVIATHAN can identify every individual permission on which the design depends. A permission means that a particular action is allowed in a particular world. The test asks whether withdrawing just that permission leaves some complete sensor report with no acceptable action. This is a way to prioritize expensive attempts to falsify a claim. It assigns no probability to the failures.

## Run the search

Use a clean working directory in the repository and the [installed package](reproduce.md).

~~~sh
leviathan example pilot.csv --scenario revised-five
python -m leviathan.indispensable pilot.csv --limit 8 --error .55 --by 0 --out tests.json
python3 -B verification/indispensable.py pilot.csv tests.json
~~~

Change the scenario to `moved-five` and use fresh filenames to repeat the search after the move. Or start with a [decision CSV of your own](planner.md#bring-a-new-system). The calculation takes **all** sensors ready by the deadline, without outages. Remove columns you will not use. It applies the same extra error to each reading and requires each allowed action’s upper loss to be strictly below the limit. A conservative failure can reflect uncertain losses.

- With a sufficient panel, `cells` lists every indispensable permission in action order, then row order. Each entry includes the world to test, the action to apply, one possible report forcing that action and a small group of worlds called the `core`. Together those worlds rule out every other action. Removing any core member restores an alternative within the group. There may be other cores or reports.
- With an insufficient panel, `witness` gives a shared report and a core eliminating every action. There is no baseline guarantee to stress, so `counts` is null and `cells` is empty.
- The checker rebuilds the claim given the supplied CSV and recorded options. Keep the table and result together. The result can contain sensitive row names and readings.

## One move changes the tests

These are exact counts **in the supplied tables**. Each table has 1,024 pilot states. Intervals include outward rounding, and the common extra allowance is 0.55 m. A1 and B1 are one-pair timing changes. A2 and B2 use two pairs. Unchanged means repeating the original launch.

| Scenario | A1 | B1 | A2 | B2 | Unchanged | Total indispensable |
|---|---:|---:|---:|---:|---:|---:|
| `revised-five` | 5 | 49 | 25 | 11 | 522 | 612 |
| `near-five` | 4 | 47 | 24 | 10 | 497 | 582 |
| `moved-five` | 4 | 47 | 24 | 10 | 505 | 590 |

Before the [failure](repair-test.md), 612 of the 4,551 permissions were individually indispensable. Five states could force the use of A1 under some report compatible with each state. States **18, 26, 114, 312 and 360** all admit such a report. The pair 114 and 312 suffices to rule out the other actions. The earlier fixed report used to test A1 admitted only 26, 114 and 312. The complete search identifies two more states by considering other reports.

Disallow A1 in 114. At the former gauge locations (`fault-five`), 114 and 312 now share a report without any common action. Moving G1 restores the table guarantee. In the demonstration layout, 50 former obligations disappear and 28 new ones appear. **All four A1 obligations are new**, in states **72, 348, 372 and 664**. The pair 72 and 664 can force A1. This is why the core and the world to simulate are separate fields.

The two follow-up branches in the [repair experiment](relocation-plan.md) cover only certain reports. For example, the rule uses A2 in state 112 for some reports. Losing A2 in 112 alone leaves the moved table sufficient because alternatives remain. Two individually dispensable permissions may still be indispensable together. Even a single world allowing either of two actions illustrates this distinction.

For a coverage check, take the union of state and command pairs in the [initial comparison](../verification/guarded.json), [ambiguity test](../verification/ambiguity.json), [five reports](../verification/forced.json) and [two branches](../verification/after-move.json), matching `untreated` to `Unchanged`. These four records contain 45 of the 590 moved-panel permissions on at least one grid and 34 on both. They include matched untreated fields. This count describes coverage in those files only. An indispensable permission is a candidate for a new test, never proof of a physical outcome.

## Why the list is complete

A world permits a box of reports. Each coordinate is a closed measurement interval enlarged by the error. All combinations inside that box are assumed possible. For any collection of worlds, a common report exists exactly when every pair of boxes intersects. In one coordinate, compare the largest lower endpoint with the smallest upper endpoint. Pairwise intersection puts them in the right order. Repeat this independently for every coordinate. Equality counts as intersection.

At a particular report the available actions are the intersection of the permissions of every compatible world. A permission can be indispensable only if that report occurs in its world and leaves its action as the sole choice. Conversely that report witnesses failure after deleting the permission. It is enough to find a group containing the world that admits a common report and leaves only that action. On a sufficient panel, further worlds admitting the same report cannot remove the last choice.

The [search](../leviathan/indispensable.py) builds pairwise overlap sets by sweeping the endpoints. It starts with every action and no selected worlds.

1. With at least two actions remaining, choose two with the fewest possible blockers. Any group leaving one or zero actions must block at least one of the two. Branch on the first such blocker in row order. Retain only worlds that overlap it and the earlier selected boxes. Every branch removes an action, so the depth is bounded by the size of the menu.
2. With one action remaining, check whether a compatible extension blocks it. If so the panel fails. Otherwise every remaining candidate can join the selected group individually and force that action. The candidates need not admit a report together.
3. With zero actions, return the conflict. For each witness discard redundant blockers, then take an interior or boundary point of the shared intervals, including the tested world when applicable.

The primary search stops without a conclusion after 400,000 nodes. The [standard-library verifier](../verification/indispensable.py) instead deletes each permission in turn and searches for a failure containing the affected world, using exact decimal arithmetic and a separate two-million-step limit. The [tests](../tests/test_indispensable.py) enumerate every subset and deletion on 192 small tables and challenge the checker with altered outputs.

## Check the method on real observations

Using the January and February 2022 [AMETS tables](augmentation.md#when-an-extra-reading-hurts), keep every channel available at the deadline. For Berth A, 2,244 scored histories yield 464 indispensable Normal permissions and 1,622 Precaution permissions, at both zero and five minutes. Berth B already fails at both deadlines. Recreate the calculation in memory after `leviathan fetch amets --raw work/raw`.

~~~python
from pathlib import Path
from leviathan import field_addition, indispensable, paneltrial, planner
from verification.indispensable import verify

tables = paneltrial.load(Path("work/raw"))
for name in paneltrial.SITES:
    _, readings, heights, _ = paneltrial.aligned(tables, name, 1)
    text = field_addition.encode(readings, heights)
    for deadline in (0, 5):
        result = indispensable.analyze(planner.parse(text), 1, ".05", deadline)
        print(name, deadline, verify(text, result), result["counts"])
~~~

These are historical constraints on a table. They give no estimate of how often an action will be needed in a later season. The [later buoy comparison](augmentation.md#when-an-extra-reading-hurts) shows why that distinction matters.
