# Follow a failed decision through two repairs

A laboratory can rarely afford every simulation at its highest fidelity. A natural place to start is a decision that depends on a single permission. Remove it, and there is at least one sensor report for which no remaining launch works. This test can find failures without a probability model or a trained classifier.

In the [offline instrument](../LEVIATHAN.html), open **Experiments → When control fails**. Pick the middle site, switch between linear, quadratic and cubic propagation, then try the 3 m move and the denser survey. The [essential-test selector](indispensable.md) applies the same question to a new decision table.

This is a sequence of model challenges. Each new investigation used information from earlier failures. The plans were kept separately so that the outcome of one experiment could not silently change the criteria of an earlier one.

## 1. Force a decision

Use the [revised five fixed gauges](placement.md), ±0.55 m error and the original numerical exclusions. A pilot report of (−1.477779, 1.512047, −1.371497, 0.743158, −2.376606) m fits just states 26, 114 and 312. Across them, **only A1** clears the pooled decision table. Even giving the controller the most favorable endpoint of every loss interval, 114 and 312 suffice to force this action.

The [first protocol](forced-plan.md) selected one such report per command using single states and pairs. The [reader](../verification/obligations.py) selects afresh, includes all compatible states, checks both ends of the loss intervals and matches the unchanged runs. Sixteen state and action combinations per grid require 54 fields across grids 96 and 144. Fourteen fields repeat earlier calculations. The grid numbers count spectral grid points along each side of the periodic tank.

For a changed command, the protected square must have a sampled elevation range below 8 m at every measured location. At each of 628 survey points, a complete wave of at least 8 m is allowed only if the original field already had one at the same point. Existing exceedances can remain or get worse. Each point is compared with its own baseline. A complete wave runs between consecutive upward zero crossings. The wave height is its largest elevation minus its smallest. The pilot stays linear at 75 s before nominal focus, including when the repeat launch is propagated under the cubic equations.

**One decision failed on both grids.** At 144, A1 in state 114 reduced the sampled inner range from 5.0922 to 4.2720 m while introducing three new outside exceedances. All three lie 72 m south of the origin. The [earlier linear guarantee](placement.md) holds under its assumptions.

## 2. Trace the physics at the three sites

The [matched trace study](outside-plan.md) retains the same phases and launch delays. At grid 144, the quadratic and cubic equations use the same strict mode cutoff. The table gives A1 wave heights in metres. Every corresponding unchanged height is below 8 m.

| Model | East 168 m | East 192 m | East 216 m |
|---|---:|---:|---:|
| Linear, 8 Hz | 7.879055 | 7.981325 | 7.876655 |
| Quadratic, 144 at 8 Hz | 8.060664 | 8.090555 | 7.862620 |
| Cubic, 96 at 8 Hz | 8.076303 | 8.195528 | 8.019016 |
| Cubic, 144 at 8 Hz | 8.122291 | 8.227638 | 8.030511 |
| Cubic, 144 at 16 Hz, alternate samples | 8.122329 | 8.227705 | 8.030578 |
| Cubic, 144 at 16 Hz, all samples | 8.123877 | 8.228992 | 8.031500 |

At 192 m east the **linear** response to A1 is already +0.509186 m. The cubic response at 144 and 8 Hz is +0.519653 m. The untreated wave itself rises by 0.235846 m between these models. Most of the difference in the final height comes from the change in the baseline. In the cubic pair the selected crest and trough occur at the same instants before and after the command, −7.375 and −2.750 s from focus. The crest rises about 0.331 m and the trough deepens about 0.188 m.

Quadratic propagation suffices to cross at two sites. At the third, only the cubic calculations cross. Between the 8 Hz calculation and alternate 16 Hz samples at 144, the largest height difference over the six traces is under 0.08 mm. Restoring all samples changes a height by up to 1.55 mm. These checks separate two numerical effects and do not establish convergence of the underlying physical law. Read [the sampled traces](../verification/outside-wave.json) or [check every crossing](../verification/outside_check.py). The replay does not isolate a specific resonance.

## 3. Move a gauge and watch a different conflict appear

Disallow A1 in 114 in addition to the original exclusions. At the former sites only the pair 114 and 312 can still defeat the entire menu. Among single-gauge changes, only G1 can work. The other four gauges leave 434 conflicts that G1 must separate, comprising 125 pairs, 308 triples and one group of four. Merely separating the offending pair can undo a previous distinction.

Start from (−290.992, 435.001) m and head toward (−289.500, 441.000) m. After 3 m the G1 spread of 114 and 312 is about 1.112199 m, enough to distinguish them. The spread of 129, 261 and 518 has fallen to 1.057830 m. The other four gauges also let that triple share a report. This is a numerical illustration on the line of travel.

The [interval proof](../verification/relocation.py) excludes **every move of at most 5.682 m**. For G1 it covers a 12 m square around the old location and tests each box against the disk and the unavoidable conflicts. It visits 1,320 boxes. For each other possible removal the continuous site calculation rules out the whole tank. At G1 position (−289.682, 440.531) m, 5.683045 m away, a conservative separation lower bound is 1.100004 m. The longer demonstration move of 6.181753 m raises this bound to 1.100137 m. The [installation study](installation.md) shows why neither margin is a physical positioning allowance.

## 4. Test all states around the changed decision

The [two-branch plan](relocation-plan.md) uses the longer move. If 114 can produce a report, leave the launch unchanged. If 312 can produce it, use A2. A1 also passed the old table throughout that second neighborhood. Some other states can produce either kind of report, depending on the errors. No single report can activate both branches.

| Trigger | Launch | Compatible states | Max inner 96 (m) | Max inner 144 (m) | New sites on either grid |
|---|---|---:|---:|---:|---:|
| 114 | Unchanged | 17 | 7.49847 | 7.52035 | 0 |
| 312 | A2 | 11 | 7.54653 | 7.53020 | 0 |

All 28 cases passed these criteria on both grids. Four states occur in both branches. The 24 distinct states require [70 fields](../verification/after-move.json) including controls, with 13 exact overlaps. Seven existing outside exceedances remain in the unchanged branch on each grid. The pilot and these two cases do not cover every possible report.

## 5. Ask what the old survey missed

The worst A2 wave in the second branch occurred in state 112 at (168, −72) m. The change from grid 96 to 144 was 27.9 mm, larger than its remaining 19.7 mm margin. This prompted a [targeted search](patch-plan.md) over the surrounding 24 m square. We evaluate the Fourier surface at 625 sites spaced 1 m apart. Every value below is a height measured at one point over time. No interpolation of previously sampled heights is used.

| Cubic grid and observation rate | Original site, A2 (m) | Patch maximum, A2 (m) | New sites, A2 | Patch maximum, A1 (m) |
|---|---:|---:|---:|---:|
| 96 at 8 Hz | 7.952417 | 8.017097 | 24 | 7.879231 |
| 144 at 8 Hz | 7.980280 | 8.045559 | 69 | 7.907630 |
| 192 at 8 Hz | 7.979777 | 8.045102 | 69 | 7.907304 |
| 192 at 16 Hz, alternate samples | 7.979837 | 8.045157 | 69 | 7.907351 |
| 192 at 16 Hz, all samples | 7.979837 | 8.046943 | 73 | 7.909716 |

At (156, −69) m the 192-grid 8 Hz wave changed from 7.519749 to 8.045102 m under A2. This site is on the patch edge. Of the **24 sites that newly cross in all five views, 18 are strictly inside**. The counts refer to locations, many of which can sample the same passing wave. A1 adds none in this patch. Even the location maximizing the smaller height across both commands and all five views only reaches a minimum of 7.879231 m. The search found no common crossing.

### Two ways to miss the same hazard

An additional [linear calculation](../verification/spatial.py) at 8 Hz never exceeds 7.776623 m anywhere on this patch under A2. At the original site changing the model from linear to cubic at 192 adds 0.282885 m. Moving to the cubic peak site adds another 0.065324 m under cubic propagation. In linear propagation the same move adds 0.078976 m. The difference of those two spatial changes is −0.013651 m. The crossing in this example needs both the change of model and the change of location. It provides no evidence for a new amplifying interaction between them.

## 6. Recompute what must be tested

The moved layout admits a pilot report of (−1.740546, 1.606200, −1.132863, 1.459122, −2.413849) m from exactly 112 and 312. Before the patch, both A1 and A2 work across these two in the decision table. Once A2 is excluded in 112 only A1 remains there. That makes the choice of **which tests need repeating** a calculation in its own right.

Run [Find essential tests](indispensable.md) for the original revised layout, the moved layout and the moved layout with the new exclusion. A1 is compulsory for some complete report in 5, 4 and 16 states respectively. The move eliminates every previous compulsory A1 state. Removing A2 in 112 then adds 12 more. The [alternative study](alternate-plan.md) covers the first two lists and the 11 possible states in the 312 branch. The [retest](retest-plan.md) extends it to all A1 obligations for the updated panel and three [installation designs](installation.md). It requires another 13 states. Each comparison evaluates A1 and the original field on the same 628-site grid.

In the original 628-site replay, A1 passed in all 11 states around the 312 trigger and all four states that could force A1 immediately after the move. Both grids reproduced the earlier failure in 114. The [independent comparison](../verification/followup-check.json) preserves the selections and the patch results. The next challenge found [a third failure when installation error is allowed](installation.md#the-new-simulation-changes-the-required-calibration).

The [reproduction guide](reproduce.md#verify-the-denser-survey-and-the-new-test-lists) explains how to repeat the integrations and verify each location. The later A1 comparisons cover one command. They leave other actions, newly selected reports, arbitrarily fine spatial and time sampling, errors in the launch itself and field transfer unresolved. These calculations omit wave breaking and supply no maritime operating recommendation.
