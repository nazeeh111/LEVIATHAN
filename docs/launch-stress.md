# What happened outside the protected square?

A launch change that works at one point can leave a high wave nearby. The [mathematical bounds](launch-limits.md) cover one square, one time interval and one linear model. This [planned challenge](launch-stress-plan.md) used exactly those launches with nonlinear propagation, no further optimization, and a much wider survey.

The result was mixed. **All three schedules kept the sampled inner square below 8 m at both resolutions.** The launch using the fewest pairs still produced two waves over 8 m outside it. Both places were above 8 m before the change as well. This is residual exposure. None of the three launches created a new 8 m crossing on this survey.

## One model change, two resolutions

Launch the [48 pairs](../verification/modes.json) at −75 seconds with the linear travelling-wave initial potential. The third-order [free-surface solver](../leviathan/euler.py) advances the height and surface potential in a 1,152 m periodic square. The matched test uses 0.125 s steps and grids with either 96 or 144 points along each axis. It omits breaking, external forcing, currents and a physical wavemaker. Inspect 289 times from −18 to +18 seconds. Interpolate the retained modes spectrally to a 13 by 13 grid with 2 m spacing around (0,72) m. The wider grid spans −288 to 288 m on each axis with spacing 24 m.

Each wave is the sampled crest minus trough between two consecutive upward crossings of zero. The **range** is the full swing between any two observation times at the same point. The times can belong to different waves. Each maximum below is in metres. The last column counts locations, including the target, where the maximum complete wave reaches 8 m.

| Schedule | Grid | Target wave | Largest inner wave | Largest inner range | Largest wider wave | Wide count / 625 |
|---|---:|---:|---:|---:|---:|---:|
| Original | 96 | 9.664 | 9.797 | 9.797 | 9.813 | 11 |
| Original | 144 | 9.718 | 9.820 | 9.820 | 9.833 | 12 |
| 28 pairs | 96 | 7.688 | 7.897 | 7.897 | 8.075 | 2 |
| 28 pairs | 144 | 7.718 | 7.905 | 7.905 | 8.058 | 2 |
| Near-minimum cap | 96 | 7.671 | 7.858 | 7.858 | 7.979 | 0 |
| Near-minimum cap | 144 | 7.704 | 7.866 | 7.866 | 7.970 | 0 |
| Wide margin | 96 | 7.129 | 7.320 | 7.342 | 7.514 | 0 |
| Wide margin | 144 | 7.155 | 7.323 | 7.341 | 7.498 | 0 |

The 28-pair launch leaves 8.058 m at (−48,72) and 8.029 m at (−24,72) on the finer grid. The original maxima there were 9.561 and 9.833 m. A 12 m half-width leaves both points outside the protected square.

## A lower maximum does not mean every point improves

The change below is in each location's largest complete wave over the same 36 seconds, relative to the original 144-grid run.

| Schedule | Locations with an increase | Largest increase |
|---|---:|---:|
| 28 pairs | 267 / 625 | 1.249 m |
| Near-minimum cap | 247 / 625 | 1.161 m |
| Wide margin | 252 / 625 | 0.940 m |

Each design changed the phase distribution while preserving the initial linear spectrum. A fixed reference of 8 m was used throughout. No angle, time or location between these samples has been excluded in the nonlinear simulation. At grid points shared by both evaluation methods, the local Fourier reconstruction agrees with the inverse transform to better than $10^{-10}$ m. The absolute fractional change of the solver's energy diagnostic stays below $5\times10^{-6}$. Neither check establishes convergence to an actual free surface.

The earlier [linear survey](phase-twins.md) covers 68 seconds at 0.5 s sampling. The figures above use a shorter, denser grid and cannot be compared point for point to that survey. In the application, open **Intervention tests → Edit the 48 pairs**. Adjusting a command immediately replaces the proof and nonlinear results with a new sampled linear calculation. This model has no live actuator interface.

~~~sh
python -m leviathan run launch --out runs/local
python -m leviathan verify launch --out runs/local --proofs
~~~

The [replay](../leviathan/launch.py) reads the exact public decimal commands. The mathematical proof uses [a separate checker](../verification/retiming.py). A physical experiment would need measured wavemaker transfer functions, basin dimensions, reflected waves, timing error and measurement uncertainty before making any claim of mitigation.
