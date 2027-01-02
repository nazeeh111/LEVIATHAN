# What if the gauges are slightly out of place?

Moving the first gauge by 6.182 m [repairs a decision in a linear model](repair-test.md). Could you actually set the instruments up accurately enough? A 4 mm error at a **different** gauge defeats that proof. An improvement in measurement accuracy can save two instruments in this model.

**Use the [updated tolerances](#the-new-simulation-changes-the-required-calibration) for the last decision table.** The earlier designs below show how the test selection changed. Each bound is conditional on the exclusions in force at that step.

## A trade between calibration and hardware

Use the demonstration layout in the [post-failure study](relocation-plan.md). The first five positions stay fixed. Impose the earlier exclusions, remove A1 in 114 and also remove A2 in 112 because of the [denser outside survey](patch-plan.md). One decision rule must work for all 1,024 states, every allowed combination of errors, and every report they can produce. Position and timing errors affect the pilot measurement only. The repeated launch uses the same hidden signs and the prescribed timing. Nothing here compensates for a change in those signs or the wave dynamics.

| Example in Decide | Reading error | East and north error, each | Sample time error | Minimum separation bound | Required spread |
|---|---:|---:|---:|---:|---:|
| Installation · five at ±53 cm | ±0.53 m | ±20 cm | ±10 ms | 1.064377 m | >1.06 m |
| Installation · five at ±54 cm | ±0.54 m | ±10 cm | ±5 ms | 1.083440 m | >1.08 m |
| Installation · seven at ±55 cm | ±0.55 m | ±5 cm | ±5 ms | 1.103961 m | >1.10 m |

For the last row add sites (−126, 468) and (468, 66) m. The comparison with the middle row holds if the middle row uses the same smaller ±5 cm position allowance. A one-centimetre improvement in reading accuracy then saves **two additional instruments**. This is an exact count when keeping the five specified sites. We have no such lower bound for redesigning the entire layout at ±55 cm. At ±53 and ±54 cm even a complete redesign cannot reduce the count below five, since the [four-gauge exclusion](placement.md#why-four-fixed-gauges-cannot-work) already holds in the more permissive model.

Open the [lab](../LEVIATHAN.html) and choose **Control → When control fails** from Experiments. Select a reading error to load the corresponding table in Decide. Its intervals already include setup uncertainty. Changing the additional reading allowance leaves the setup bounds fixed. A failure of a conservative interval table alone need not be physically attainable.

## How little change can matter

At ±0.55 m reading error the following changes, taken one at a time, produce conflicts even with favorable loss bounds. The first two defeat the demonstration layout. The last defeats the shorter 5.683 m move. The clock shift changes the instant the pilot is measured while leaving the repeat launch unchanged.

| Change | States sharing the report | Example G1 through G5, in metres |
|---|---|---|
| G2 4 mm west | 48 and 824 | −2.049377, 1.242353, −0.620764, 0.975930, −2.105768 |
| All readings 250 microseconds late | 48 and 824 | −2.049394, 1.242355, −0.620686, 0.976053, −2.105778 |
| G1 1 mm south, shorter move | 129, 261 and 518 | −1.688590, −2.200635, 1.739596, 1.117432, −0.564286 |

At the demonstration positions, even moving one gauge to an arbitrary new position cannot restore the full guarantee with ±1 cm uncertainty in each retained coordinate. For each possible removal the [reader](../verification/setup_error.py) identifies three or four groups with no common action. For each group the remaining instruments admit a shared report for some permitted installation. All offsets within each example are the same across its states. A replacement must separate every such group. Even with the new instrument positioned exactly, the continuous cell bounds exclude all locations. This concerns a **second** repair after the original move, with new assumptions.

## Why one more gauge anywhere cannot suffice

Suppose instead all five remain. Give the existing gauges just ±1 cm per axis and ±1 ms each. Their actual offsets are unknown to the controller. The following six conflicts are unavoidable by the old gauges alone.

| States | Upper bound on remaining gap across all old gauges (m) |
|---|---:|
| 128, 388 | 1.098859 |
| 136, 396 | 1.098828 |
| 48, 824 | 1.098810 |
| 312, 824 | 1.097975 |
| 7, 549 | 1.098356 |
| 12, 137, 180 | 1.099430 |

For each gauge and state, evaluate all eight corners of its position and time box using outward integer arithmetic. Between two corners the elevation varies continuously. The smaller upper endpoint through the larger lower endpoint therefore gives an **inner** interval of achievable readings. Each column of each conflict has a common value after allowing ±0.55 m readout error. This construction permits different hidden installation offsets in different possible realities. It does not apply if a calibration tells the operator which offsets occurred.

For the extra instrument grant exact placement and time, which the allowed setup includes. The extra reading alone must separate all six conflicts. As in the [placement proof](placement.md), upper bounds for all pair differences eliminate every position. Four 1.5 m cells require subdivision. Their 16 children close the search. This lower bound uses optimistic choices even before excluding A2 in 112. The two-site construction works after that exclusion and with ±5 cm and ±5 ms on every instrument.

## Why the working examples cover continuous errors

For a given state and site write the pilot level as a sum of cosine waves. Enclose its nominal value and the three first derivatives with respect to east, north and time. If each position coordinate can err by $r$ and time by $s$, the first-order allowance is

$$r(|\eta_x|+|\eta_y|)+s|\eta_t|.$$

A wave of amplitude $a$, spatial frequencies $k_x,k_y$ and angular frequency $\omega$ changes phase by at most $(|k_x|+|k_y|)r+\omega s$. The absolute second derivative of cosine is at most one, so add half the amplitude times the square of that phase allowance, summed over every travelling wave. Apply the linear allowance **after** summing the derivatives of the waves. This retains cancellation within a state. Round the resulting intervals out to whole micrometres.

For every minimal group of states with no common action, at each gauge take the largest lower endpoint minus the smallest upper endpoint. Maximize over the gauges, then minimize across groups. A strict excess over twice the reading error suffices. The table uses conservative losses. The first two layouts have exactly the same candidate state sets for the two triggers as the original 17 and 11 cases, using these enlarged pilot intervals. Once we exclude A2 in state 112, A1 is the only common choice across each layout’s 312 candidate set. The alternate program and model tests remain separate from this guarantee.

The sites were found numerically by screening a 3 m grid against unresolved conflicts, then checking complementary pairs. No optimality of those two coordinates is needed. This [independent reader](../verification/setup_error.py) relies on the original mode numbers and interval primitives, the earlier action surveys and the specified coordinates. It recomputes every bound without using the search output.

~~~sh
python3 -B verification/setup_error.py > checked-setup.json
leviathan example installed.csv --scenario balanced-five
leviathan decide installed.csv --limit 8 --error .54 --by 0 --out installed.json
python3 -B verification/panel.py installed.csv installed.json
~~~

Compare the first output with the [released bounds](../verification/setup-error.json). The other pre-test scenarios are `precise-five` and `extended-seven`.

## The new simulation changes the required calibration

The tables above were chosen before the [new A1 simulations](retest-plan.md). Once the clocks and positions are uncertain, a different state can force a command. The four versions of the post-patch test require A1 in 23 distinct states altogether. We tested every one on both grids with matched untreated fields. The two five-site installation examples fail once on grid 96, in state **920**. The nominal five and the seven-site example have no such failure among their compulsory A1 cases. Grid 144 introduces no new failures in any of those four lists.

At site 394, or (168, 72) m, the result depends on the rule for a newly high wave.

| Grid | Unchanged | A1 | New crossing from below 8 m |
|---|---:|---:|---|
| 96 | 7.996316 m | 8.210061 m | Yes |
| 144 | 8.041968 m | 8.240598 m | No |

Both models show worsening. They disagree about whether the point was already high. The conservative screen rejects a command if either grid fails. This is a stress test of an explicit loss function. It does not establish that the finer solver converges or that the coarser classification is physically correct. The distinction matters for real decision design. A rule about new crossings can ignore a large increase above a threshold that was already crossed.

### Which adjustment is necessary?

Remove A1 in state 920 and keep all earlier exclusions, including 112/A2. State 144 needs a change, while 920 permits only an unchanged launch. Before the new veto the only common action was A1, even with the optimistic loss bounds. The two states can give the same readings at G1, G3, G4 and G5 even with exact placement and clocks. Tightening only any of those gauges' position tolerances cannot solve the problem.

Keep all clock and readout allowances, all coordinates and the other four position bounds unchanged. The [new interval reader](../verification/calibration.py) gives these adjacent whole-millimetre boundaries for the symmetric G2 allowance per coordinate. Each passing bound covers the entire updated table.

| Reading | Clock | Other gauges | G2 passes | G2 fails | Certified separation at pass |
|---|---:|---:|---:|---:|---:|
| ±54 cm | ±5 ms | ±100 mm | ±80 mm | ±81 mm | 1.080053 m |
| ±53 cm | ±10 ms | ±200 mm | ±159 mm | ±160 mm | 1.060123 m |

For example, at 81 mm a shared report in metres is (−0.553411, 0.378580, 0.707683, 2.218728, −1.970870). In state 144 move G2 east and south by 81 mm and read 5 ms early. In 920 move it west and north by 81 mm and read 5 ms late. No other gauge needs to be off its nominal site or time. Add permitted readout errors to obtain the same report. The two setups are alternatives unknown to a single decision rule. A separately surveyed and calibrated system has more information.

To certify the full continuum, the program bounds changes in each first derivative by summing the frequency-weighted phase variations of all travelling waves. The derivative signs cannot change over the allowed box in either state. The extreme G2 readings thus occur at opposite corners. We use their outward bounds in just these two rows. The other 1,022 rows retain their earlier wider enclosures, which remain valid after tightening. Then we repeat the entire conflicting-group calculation. The proof does not need to assume that a rounded interval endpoint is attainable.

The seven-site design retains its 1.103961 m separation bound. The two-instrument saving at matched 50 mm and 5 ms still holds because the tighter five-gauge layout passes at 80 mm for G2 and 100 mm for the other sites. [Recheck the proof](../verification/calibration.json) and the [test list](../verification/retest-check.json). There are 15, 14 and 13 compulsory A1 states in the corrected 54 cm, 53 cm and seven-gauge tables. Each of these lists is contained in the tested cases, with no A1 failures on either grid under the original 628-site rule. No comparable claim follows for all remaining commands or intermediate points in space.

In **Control → When control fails**, use **First failing mm** and **Last passing mm**. In **Decide**, compare **New failure · G2 at 100 mm** with **Calibration · G2 at 80 mm**. Generate your own copies using `leviathan example` with `--scenario loose-54`, `tight-54`, `tight-53` or `checked-seven`. The [study plan](calibration-plan.md) states what the search already knew.
