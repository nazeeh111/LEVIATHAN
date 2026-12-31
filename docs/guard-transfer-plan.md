# Does the joint design transfer to a third-order solver?

This exploratory transfer check follows design of the 413 ms and paired 162 ms corrections. We have seen the 67, 68 and 200 ms replays. We have not yet run either new program through the cubic solver.

## Fixed population

Use the prepared 1,024-sea ensemble. Keep an action available in a world only when the continuous linear upper bound on the inner range is below 8 m and it introduces no new complete wave of at least 8 m at the 628 wider sites. Count every available modified action, including actions the deterministic tie-breaking rule might never choose.

- For the two-pair design, include every world without a guarantee from the unchanged launch. The rule uses the upper endpoint, so a case of numerical uncertainty is included. Add 384, the partner of 128 in the global measurement obstruction.
- Also choose 16 cases where the unchanged launch is admissible. Exclude the earlier selected policy, startup and adjustment examples, the seven anchors and the five earlier wider failures. Sort the remaining world numbers by the SHA-256 digest of the ASCII string `leviathan/outside/1:` followed by the base-ten number without padding. Use the first sixteen. These are additional cases for control transfer. Their linear results and some untreated responses were already available.
- Include both one-pair and two-pair menus at anchors 5, 8, 16, 128, 296, 384 and 515. Include every eligible action in those menus. An untreated field is computed once per visited world at each resolution.

## Endpoints

Use 96 points on each grid axis, the same −75 s initial condition and 0.125 s step. Evaluate the last 36 s at 169 inner positions and the 625 original survey points, with three more Fourier evaluations at (288,−240.02), (288,−246) and (−69,75) m. Compare each modified field to the exact same positions in its untreated counterpart. Flag a sampled inner range at least 8 m or an added site where the complete wave rises from below 8 m to at least 8 m. Count both kinds of failure and how often they coincide. Keep the maximum and all above-threshold indices for every replay. Report unchanged cases that still have an exceedance.

At 144 points per axis repeat all anchor jobs. Add the three largest inner ranges over the other modified runs, plus the three largest waves at newly exposed sites among those runs. Include the corresponding untreated fields. Break ties by ascending world and command name. No new delay setting will be chosen from these results.

This tests transferring a set of linear permissions to sampled cubic evolution. The count is conditional on the stated selection, without a population probability or a claim of continuous nonlinear coverage. It is not an estimate of the number of errors in field use.
