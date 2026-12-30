# Full grouped catalogue under changed dynamics

A pilot evolved both reference seas from −75 s with the third-order free surface. Maximum errors against the linear reading at the selected offset were 0.220 and 0.135 m. Nearest histories still selected the correct reference words. The 1.5 cm separation radius for two reference words in the linear model cannot justify that success. We will therefore test the catalogue exhaustively under changed physics.

## Fixed comparison

Use all 1,024 grouped sign words. The primary test keeps the probe at (−96, 138) m selected on **linear** data. Its 46 observations run from −75 through −30 s at 1 Hz. Use the nearest linear library history in maximum absolute error. Count every false positive, miss, exact configuration recovery and change of the event label. Predict the target's largest complete wave in the window from −18 to +18 s. No nonlinear outcomes will tune this predictor.

Use order-three spectral evolution, 64 grid points per horizontal dimension and a 0.25 s fourth-order Runge–Kutta step. This is a coarse stress test. The strict cubic band limit retains all incident modes and truncates some interactions. Interpolate the probe spectrally. The target lies on-grid. Use reflection to compute both complementary words with one evolution. Score linear waves on both the original 0.125 s grid and the comparison 0.25 s grid to isolate changes caused by sampling. Record maximum energy drift, slope, threshold distances, and results in batches that can be reread and resumed.

Count how many reflected pairs have opposite labels under nonlinear evolution. At least one prediction per discordant pair must be wrong for any method that sees only the elevation on the line. This lower bound is for the equally weighted catalogue. Collapse of the other sign ambiguities under nonlinear interaction cannot remove the reflection ambiguity.

## Secondary analysis

- For each of 25 candidate offsets, compute the smallest sup-norm separation between opposite labels under the coarse nonlinear solver, and between opposite labels in the **union** of the linear and coarse nonlinear histories. The latter is a robust design for an unknown choice between those two finite models. Report how label instability limits the design.
- On a separate finer grid of size 96 and step 0.125 s, evaluate the first eight representatives obtained by NumPy default_rng(32501).choice(512, 8, replace=False) and their reflections, plus a targeted audit of cases near the threshold and worst classification errors. Only the fixed random subset is a general refinement check. Inspect the two primary examples separately.
- A finite catalogue classifies configurations under strong prior knowledge. Catalogue frequencies are not field rates. No global or open-ocean sensor recommendation follows.
