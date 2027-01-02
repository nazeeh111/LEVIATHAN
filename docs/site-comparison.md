# The best measurement depends on the question

The [original five gauges](placement.md) leave seven three-state conflicts once the earlier exclusions are imposed. A sixth elevation reading can resolve all seven. A natural design procedure is to estimate the wave field more accurately. Does that put a sensor in the right place for this decision?

![The 3 m grid misses every passing site at ±1.46 m. A magnified patch reveals a certified sixth site.](figures/placement.png)

In **Sensors → Place gauges**, switch between design objectives. Try the coarser instrument at ±1.46 m and zoom to the best addition. The first five gauges always retain their ±0.55 m allowance. The [protocol](site-comparison-plan.md) records what we knew before comparing the other objectives.

## Same candidate locations and cost

We evaluated all 73,728 centres of square cells of side 3 m in the northern half-period, including ties within one trillionth of each maximum. Every winner was unique at that tolerance. A sensor must have an error radius **strictly below** the open limit in the table. Numbers are rounded for display.

| Maximized quantity | East, north (m) | Open limit (m) | Conflicts left at ±0.55 m |
|---|---:|---:|---:|
| Variance of the reading | −274.5, 238.5 | 1.078605 | 0 |
| Reduction in log determinant | −484.5, 514.5 | 0.056345 | 4 |
| Reduction in trace | −481.5, 514.5 | 0.064063 | 4 |
| Weakest separation | −316.5, 58.5 | 1.457385 | 0 |

For the same ±0.55 m instrument, **9,951** centres worked. Simple variance also found one. With ±1.46 m, no centre worked. The trace criterion now chose the log determinant site. The four objectives left 3, 7, 7 and 1 conflicts respectively. The continuous construction at (−317.770, 58.995) m clears ±1.46 m even though the discrete search ruled out every sampled location. The [global bound](placement.md#when-the-original-five-have-already-been-installed) brackets the supremum from 1.4607655 to 1.460766 m.

## Calculation

Subtract the part shared by all states. The linear pilot becomes a weighted sum of ten hidden signs. Denote the coefficients at a new site by the column vector $v$. Let $H$ contain one row per installed gauge. Give the signs equal probability and independent unit variance. For the two estimation criteria use uncorrelated, zero-mean reading errors with variance equal to that of uniform errors on each allowed interval. The error covariance of the best linear estimate of the signs from the old readings is

$$P=(I+3H^\mathsf{T}H/0.55^2)^{-1}.$$

For a new reading with error radius $e$, let $s=v^\mathsf{T}Pv$ and $r=e^2/3$. The new covariance subtracts $(Pv)(Pv)^\mathsf{T}/(s+r)$ from $P$. These are second-moment calculations. They do not assume exact Gaussian inference for a discrete distribution.

- The noiseless variance $v^\mathsf{T}v$ values large changes in the reading, ignoring redundancy with old sites.
- The decrease in log determinant $\log(1+s/r)$ values reducing the volume of estimation uncertainty.
- The decrease in trace $\lVert Pv\rVert^2/(s+r)$ values reducing total mean squared error in the signs.
- The decision criterion uses no probabilities. At each site compute half the elevation range of each conflicting triple. The smallest of the seven values is the open error limit there.

The first three objectives can reward distinguishing states for which exactly the same response would work. The fourth directly optimizes the reported endpoint. The comparison illustrates a mismatch between two research goals. It does not establish superiority for state estimation, marine forecasting or other action menus.

Reproduce the [numerical search](../leviathan/site_comparison.py) and [separate verification](../verification/site_objectives.py) with the [reproduction guide](reproduce.md). [All scores and margins](../verification/site-comparison.json) are available for inspection.
