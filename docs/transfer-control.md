# When protection moves a wave

A good launch in one model can put the danger somewhere else in a second model. The [continuous linear calculation](combined-design.md) identifies permitted actions in each of 1,024 prepared seas. Here we take those actions into a third-order free-surface simulation with the **same incident modes and delays**. Four actions create new exposed sites. Each failure persists on a finer grid.

This is a test of mathematical launches. The pilot and the control are separate runs. No real tank or ship is being controlled.

## Compare positions before and after

For each launch, measure the largest temporal range at 169 positions in a 24 m square about (0, 72) m. Require that each range stay below 8 m. Separately, compare a complete wave at each of 628 wider positions with the maximum complete wave at that same position without a change. A site fails if its maximum reaches 8 m after being below 8 m. A pre-existing high wave can remain or grow without triggering this particular test.

We used the [same cubic solver](catalogue.md) on 96 × 96 and 144 × 144 grids, with the initial state at −75 s and a step of 0.125 s. All comparisons use 289 times from −18 to +18 s. On the survey grid, 625 sites are 24 m apart. The three additional points are (288, −240.02), (288, −246) and (−69, 75) m. The inner positions and three extra sites use Fourier evaluation. This test samples both space and time. It cannot certify what happens between measurements.

### The first attempts

The [36 original fields](../verification/adjustment.json) cover the earlier 625-site survey. World 296 helped derive the 68 ms timing correction. The original A already avoided **new** wider exposures in this world on both cubic grids. In world 5 the B command moved the problematic site from (−72, 72) m in the linear comparison to (−48, 72) m here.

| World 5 launch | Largest complete wave at the new site, 96 grid | Same site, 144 grid |
|---|---:|---:|
| B + 68 ms | 8.01437 m | 8.04082 m |

A [deliberately adaptive attempt](adjustment-transfer-plan.md) increased the correction to 200 ms. It passed the sampled inner and 625-site tests on both grids for B in 5, A in 296 and four further actions in 8, 16, 128 and 515. In the subsequent **linear** test at additional sites, A with that correction produced a new 8.0209 m wave at (288, −246) m in 296. Success in a few simulations cannot justify a universal choice.

### A larger challenge

The [frozen comparison](guard-transfer-plan.md) sampled 98 distinct worlds. For the two-pair correction it included the 81 cases lacking a linear inner guarantee without intervention, the partner 384 of a hard-to-distinguish case and 16 additional worlds selected by a deterministic digest. It kept every eligible A2 and B2. The one-pair design was tested at seven prespecified anchors, 5, 8, 16, 128, 296, 384 and 515. The selection differs, so these counts cannot compare population failure probabilities.

- A1 and B1 use the one-pair timing change of −413 ms at index 16.
- A2 and B2 use −162 ms at index 16 and +162 ms at index 35.
- Each change applies to the stored schedule. The resulting programmed delays stay in the interval ±260 ms.

| Grid | Runs | Inner range ≥ 8 m | New exposure | Both failures | Passed both tests |
|---|---:|---:|---:|---:|---:|
| 96, untreated | 98 | 46 | 0 | 0 | 52 |
| 96, one pair | 9 | 0 | 2 | 0 | 7 |
| 96, two pairs | 165 | 0 | 2 | 0 | 163 |
| 144, untreated | 12 | 8 | 0 | 0 | 4 |
| 144, one pair | 9 | 0 | 2 | 0 | 7 |
| 144, two pairs | 13 | 0 | 2 | 0 | 11 |

By definition an untreated field cannot introduce a new exposure relative to itself. At least one surveyed location already reached 8 m in 40 of the 98 untreated cases on the coarse grid and 8 of 12 selected untreated cases on the finer grid. The fine selection repeats all anchors, the three largest other modified inner ranges and the largest new exposures in up to three other modified runs. Only two non-anchor runs had a new exposure. The tests count permitted actions, including actions a tie-breaking rule might never choose.

## Check the new waves

Each cell gives the untreated and adjusted maximum at the indicated site, in metres. Site coordinates are east and north relative to the origin. The first two rows test changes in one stored delay. The next two test two changes.

| World | Action | Site (m) | 96 grid | 144 grid |
|---:|---|---|---:|---:|
| 5 | B1 | (−48, 72) | 7.46202 → 8.01125 | 7.48016 → 8.03566 |
| 384 | A1 | (264, 72) | 7.61736 → 8.00581 | 7.66181 → 8.02904 |
| 4 | B2 | (288, 72) | 7.83909 → 8.00406 | 7.86021 → 8.02269 |
| 846 | B2 | (−288, −72) | 7.91430 → 8.09640 | 7.93644 → 8.11516 |

On the finer grid **world 5 also gains a second exposed site**, (−69, 75) m. Its maximum moves from 7.48648 to 8.00125 m. The [paired heights](../verification/added-waves.json) cover every newly exposed site, including both locations in 5. World 846 came from the group of sixteen with a linear guarantee for leaving the launch unchanged. Reducing the inner range there is unnecessary for this endpoint. The new exposure is a cost that a target-only comparison would miss.

The maximum absolute fractional energy change was below 0.00000476 across the 306 fields. Independent evaluations at shared positions differed by less than 6 × 10⁻¹⁵ m. Those are checks on arithmetic and consistency, without a bound on model or discretization error. The second grid changes some outcomes.

## Can we avoid a failure by changing only the decision?

After seeing initial failures we [specified an additional test](transfer-veto-plan.md). Keep the linear six-sensor pilot at ±0.55 m and impose a veto on each world and action that failed on either numerical grid. We used **all** 50 distinct vetoes. The 46 untreated ones duplicate linear restrictions. Four new exclusions affect the two menus. With the stated information and cost, changing the measurement rule gives different answers.

**One pair.** In world 5, unchanged and A1 already fail the linear inner test. The B1 veto leaves no action. Even an exact identification of the state cannot repair this menu.

**Two pairs.** The six readings still support a decision in the linear table after B2 is excluded for 4 and 846. For example, enter world 4's pilot values. Worlds 4 and 260 fit the reading. B2 was allowed before the update. Only A2 remains. The six measurements are the minimum among this menu of six. The result covers the stated exclusions only. Most nonlinear possibilities remain untested.

A further challenge makes the alternative run in **every sea that can share any possible report with either failure**. See [the thirteen-world experiment](ambiguity.md).

## Reproduce

Use a fresh output directory for the first run. The following numerical commands are compute-intensive. An interruption leaves complete, fingerprinted runs reusable.

~~~sh
python -m leviathan.adjustment --out runs/local/adjustment
python -m leviathan.guard_study --out runs/local/guarded
python -B verification/transfer.py --fields runs/local/guarded
~~~

For disjoint partitions use `--parts N --part I` on the second command for each integer I starting at zero and ending at N−1. When every coarse partition has finished, run the same partitions with `--finish`. Then run the unpartitioned command with `--finish` to assemble the study. A single unpartitioned call without those flags performs all phases.

The [independent reader](../verification/transfer.py) by itself checks the selection, every exposed index and the paired comparisons in the [published summary](../verification/guarded.json). Passing `--fields` also verifies the local field fingerprints and reconstructs all included numbers against the published version. If a change of numerical environment alters a final bit, compare the two summaries before treating a classification as reproduced.

~~~sh
python -B verification/transfer.py
leviathan example one.csv --scenario veto1
leviathan decide one.csv --limit 8 --error 0.55 --by 0 --out one.json
python -B verification/panel.py one.csv one.json
leviathan example two.csv --scenario veto2
leviathan decide two.csv --limit 8 --error 0.55 --by 0 --out two.json
python -B verification/panel.py two.csv two.json
~~~

The browser uses the same [decision tables](planner.md#test-control-under-wider-constraints). Choose **Experiments → Sensor and control design**, then open either challenge under **Change the propagation law**.
