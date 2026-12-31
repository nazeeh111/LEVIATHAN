# Challenge the proposed replacement wherever the readings permit it

This is a follow-up to the [decision update](transfer-veto-plan.md). We have inspected the 272 coarse fields. The two-pair command B2 created new exposed sites in worlds 4 and 846. We have also seen early fine-grid results, including the failure of B2 in world 4. The calculations below concern different questions. No public timestamp is claimed.

Changing a decision for a single simulated sea is of limited use if the operator cannot identify that sea. Instead, consider **every possible report** for each of these two worlds. Use the existing six linear startup probes and their enclosing intervals expanded by 0.55 m in both directions. Use all six with no outages. For each target include every world whose closed report box touches the target box, even at an endpoint. Do not iterate the operation on neighbors. The operator will actually have one report compatible with the target.

Before the additional control simulations we found the following two sets from the linear measurements.

| Trigger | Worlds that can share a report with it |
|---|---|
| 4 | 4, 12, 260, 268, 269 |
| 846 | 79, 86, 342, 582, 590, 838, 846, 972 |

A2 is the only fixed action remaining for the union of the sets after the coarse exclusions. Commit to testing **A2**. Keep all timing corrections unchanged. A case counts as a failure on a particular grid if its sampled inner range reaches 8 m or any of 628 matched sites reaches a complete 8 m wave that the untreated field at the same site did not. Keep all failures on both grids. There is no refit if A2 fails. Retain locations, maxima, the matched values at the worst new site, and differences across resolutions.

The required study contains an untreated field and A2 for all thirteen worlds at both 96 and 144 grid points per axis. Reuse the exact 96-grid pairs in 4, 12, 260 and 846 and the two 144-grid untreated fields for 4 and 846 from the original design. That leaves 42 additional jobs. In nine worlds neither of the paired control fields was included in the original transfer design. Those nine form the separate extension. The original field catalogue was available, so these are new command tests, not entirely unseen seas.

This experiment holds the observation law fixed. Neither the pilot nor its error intervals are inferred from a new physical instrument. It is conditional on one of the 1,024 prepared states, synchronized inputs, independent componentwise bounds and a repeat launch. The numerics sample a truncated evolution model. The comparison cannot establish continuous nonlinear safety or authorize ocean action.

## Correction before opening any new control fields

An initial version said A2 was the only choice for each set separately. That stronger assertion failed during plan validation. No new numerical field had been computed. For trigger 4 the common choices are exactly A2. For trigger 846 the stated linear conditions with coarse exclusions admit either A2 or leaving the launch unchanged. Only A2 covers the union. Keep the complete preselected comparison, including both untreated and A2 in all 13 worlds, even where the linear condition alone does not require intervention.
