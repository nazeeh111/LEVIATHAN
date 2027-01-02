# Which extra reading would change the decision?

Suppose a new measurement is expensive. Its usefulness depends on the decisions still in doubt, the readings already available and the errors they can all make. LEVIATHAN compares one addition at a time. It reports how precise each would have to be, which states set that limit and which working option costs least.

Open **Decide** in the [offline lab](../LEVIATHAN.html), choose **Five gauges · one addition** and look under **Which extra measurement would help?** G6 is the candidate. The other five gauges are already installed. Set the new error to 1.46 m, then try 1.461 m. Only the first works. Use **Save check** and the design CSV to reproduce the result. All processing is local.

~~~sh
leviathan example tank.csv --scenario add-sixth
leviathan augment tank.csv --candidate G6 --limit 8 --error .55 --extra-error 1.46 --by 0 --out choice.json
python3 -B verification/augmentation.py tank.csv choice.json
~~~

## Bring a different problem

Use the [decision table format](planner.md#bring-a-new-system). Name one or more proposed additions. All other on-time measurements form the installed panel. The same table can model measured quantities, simulated responses or conservative enclosures of a continuous family. Every loss and observation must be in the units you intend. The tool checks the supplied assumptions. It cannot calibrate them.

Here are three possible states of an illustrative system. A zero loss means the corresponding action is allowed. Each pair agrees on a choice. All three together do not.

~~~csv
world,read:Local,read:Quick:3,read:Quiet:2:4,read:Broad:1,loss:A,loss:B,loss:C
X,1,0,0,1..2,0,0,2
Y,1,1,2,1..3,0,2,0
Z,1,2,4,2..4,2,0,0
~~~

Save as `trial.csv` or paste into **Decide → Your decision table**. Use loss below 1. Mark Quick, Quiet and Broad as candidates.

~~~sh
leviathan augment trial.csv --candidate Quick --candidate Quiet --candidate Broad --limit 1 --by 3 --extra-error .9
~~~

Quick works with error strictly less than 1. Quiet tolerates error strictly less than 2 but arrives at tick 4. Broad can report 2 in all three states even without additional error. Moving the deadline to 4 makes Quiet the cheapest working choice. Allowing a lost response makes any one extra instrument insufficient here.

## Read the comparison

- `--error` expands every installed reading interval on each side. `--extra-error` does the same for the candidate, defaulting to the installed allowance. The input columns can already include different measurement errors. The extra allowance is added once.
- `--by` is an inclusive deadline. Late installed readings are unavailable. A proposed late sensor is marked `late`.
- `--missing` allows any subset of up to that many responses to be lost, including the proposed addition. These are identified outages. A silent bad reading outside its interval is a different problem.
- `residual_by_size` counts groups the installed panel cannot resolve. The first entry counts singletons, the second pairs, the third triples and so on.
- `twice_open_radius` is the exact limiting gap in observation units. Divide by two and stay strictly below it. The JSON preserves the gap itself so a half-millionth tie need never be rounded. The highlighted group is one that attains it.
- `overlap` means even an exact candidate can return a shared value. `outage` means too many existing separators can disappear. `too_noisy` means tighter precision would help. `unneeded` means the current on-time panel already suffices.
- A guarantee uses upper losses. If no single addition suffices, the calculation repeats with every uncertain loss resolved in the controller's favor. An optimistic success leaves an unresolved design. Failure even then rules out all listed single additions under those assumptions. Search limits return an error without a conclusion.

Costs are incremental. Among candidates satisfying the upper-loss requirement, ties go to earlier readiness, then header order. Cost does not include installation or latency unless captured by the supplied fields. A successful design can still require more hardware than is physically realistic.

## Why the threshold is exact for the table

A minimal conflict is a group with no acceptable action in common whose every proper subset has one. For each gauge take the largest lower endpoint minus the smallest upper endpoint across the group. Call the difference its gap. For a nonnegative error radius $e$, the group can share a reported reading exactly when that gap is at most $2e$.

Count how many installed, on-time gauges exceed their doubled error. Suppose up to $m$ responses can be lost.

1. More than $m$ separating gauges already protect this group.
2. Fewer than $m$ leave a group that can survive even if the new sensor is perfect. An adversary can remove it and all the existing separators.
3. Exactly $m$ require the candidate to distinguish this group. Its error must be less than half its gap.

Take the smallest qualifying gap over all groups in the third case. Every conflicting set contains a minimal one, so passing these tests suffices. Necessity follows by withholding the separators and choosing a common reading independently in each surviving interval. This argument assumes a Cartesian product of possible readings and a decision after receipt of the measurements.

Compare the [search](../leviathan/augment.py) with the [independent reader](../verification/augmentation.py), which enumerates covers of denied actions and works in decimal arithmetic. The [tests](../tests/test_augmentation.py) also enumerate every subset of states in 128 small tables.

## When an extra reading hurts

We retested the tool on two [Irish buoy archives](data.md). This is a retrospective extension of an [earlier study](panel-trial.md). The later results were already known when we wrote the [plan](augmentation-plan.md). Normal is a mistake at a later significant height of at least 4 m. Precaution is a mistake at most 3 m. Either is allowed between them. This is an illustrative decision, with no maritime recommendation.

Keep the latest local reading at ±5 cm. Add the last three reports' mean, a partner reading or a partner reading available after five minutes. The mean is derived from local history. Each addition has a ±5 cm allowance. The outcome is about one hour after the original issue time. All rows require both partner histories for the comparison.

| January–February 2022 | Berth A | Berth B |
|---|---:|---:|
| Scored design histories | 2,244 | 2,253 |
| Conflicting pairs before using Local | 532,475 | 633,881 |
| Pairs left after Local | 5 | 30 |
| Required extra error on Mean | <19.2 cm | <0.85 cm |
| Required extra error on Remote or Wait | <19.5 cm | <0.5 cm |
| Cheapest successful addition at 5 cm | Mean | None |

The design calculation knows nothing about March through August other than the study protocol. These are fixed historical examples. They do not enclose an entire future season. Among later records with a known outcome, 7,288 qualified at A and 7,232 at B. The rule issues a decision only when supported by compatible earlier rows.

| Later test | Issued | Missed high | Unneeded precaution | High while abstaining | Persistence misses on same issues |
|---|---:|---:|---:|---:|---:|
| A · Local | 5,278 | 3 | 3 | 2 | 3 |
| A · Local + Mean | 4,943 | 31 | 1 | 57 | 3 |
| A · Local + Remote | 4,656 | 34 | 1 | 115 | 3 |
| A · Local + Wait | 4,656 | 34 | 1 | 115 | 3 |
| B · Local | 5,446 | 3 | 0 | 3 | 3 |
| B · Local + Mean | 5,010 | 15 | 0 | 21 | 4 |
| B · Local + Remote | 4,709 | 11 | 0 | 58 | 4 |
| B · Local + Wait | 4,709 | 11 | 0 | 59 | 4 |

At A, Local + Mean had 2,345 unsupported issues and no ambiguous reports. Even **on the 4,943 cases where it decided**, it missed 31 highs versus three for the matched 3.5 m persistence rule. It made one unnecessary precaution versus five. Resolving training conflicts can reduce support and change the balance of costs. No later cases were removed to improve this comparison.

~~~sh
leviathan fetch amets --raw work/raw
python -m leviathan.field_addition --raw work/raw --out addition.json
python3 -B verification/field_augmentation.py work/raw
~~~

The [aggregate record](../verification/field-addition.json) contains no row-level observations. The second program rebuilds the histories, deadlines, labels, qualifying pairs and all later counts from the two source files. See the [regeneration instructions](reproduce.md).
