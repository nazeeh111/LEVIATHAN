# Extension during the nonlinear runs

This exploratory extension was designed while the census ran. Individual progress lines from a subset of computations and the two reference examples were visible. The full catalogue had not been assembled. The primary nearest-history challenge in [the original protocol](nonlinear-plan.md) stays fixed.

The two laws in the mixed model start from the same wave field for a given assignment. Different outcomes can come from ambiguity in the phase signs or ambiguity about which law governs the future. The latter may force a delay even after the sign has become identifiable.

## Two questions

1. How many instruments suffice to classify every listed case for a given absolute error? Each station contributes all 46 observations with a fixed known vertical datum. For each pair of opposite cases and each candidate station, half its greatest reading difference is an open separation radius. Select the stations maximizing the worst opposing separation for one, two and all 25 stations. For a grid of closed error allowances, compute the minimum number of locations needed. A witness is a set of stations. One conflicting pair even with all stations proves impossibility. Check the exact hitting set calculation against brute force on small synthetic cases.
2. When is enough information first available? For the fixed 138 m probe, the best full-history pair and all instruments, compute margins for each prefix of the 46 s-indexed readings. Record the first prefix giving complete separation for the same allowances. Each second here is measured to the start of the verification window, which precedes the designed focus by 18 s. Also find the all-sensor bottleneck pair and whether it represents one phase assignment under different dynamics.

Calculate the same quantities for linear, nonlinear, and mixed libraries. The two models share a numerical representation at launch up to floating roundoff. Use the exact common linear observation for the launch instant in both when evaluating prefix information. This avoids credit for a difference in implementation. Compare the separate original forecast test with its unmodified spectral readings.

## Interpretation

A complete finite prior, two precisely specified deterministic models and deterministic observation errors inside a box are strong assumptions. Among these worlds, a guarantee fails as soon as even one possible measurement is shared by opposite outcomes. These are questions about a finite inverse problem. They do not estimate a physically achievable time limit, sensor noise or cost for a field deployment. Identifying a class becomes easier as the set of allowed worlds shrinks. All gains and selected designs in this extension are in-sample properties of the chosen catalogue.
