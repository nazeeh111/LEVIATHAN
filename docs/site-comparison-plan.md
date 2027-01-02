# Comparing the next sensor under different objectives

We already know where the worst remaining triple is best separated. This is a retrospective design comparison. Freeze the following choices before computing the other rankings. The questions are conditional on the linear pilot with the original five locations, the five possible launch responses and the existing exclusions. We will not use new cubic test outcomes to choose a site.

## Frozen comparison

Use every centre of a 3 m by 3 m cell on the northern half-period. East coordinates range from −574.5 to 574.5 m and north from 1.5 to 574.5 m. The 73,728 positions match the whole-tank preview. Keep all five original measurements at ±0.55 m. Take the new error radius to be 0.55 m for the main comparison and 1.46 m for the precision stress test.

Compare four single additions with the same cost and availability.

- Largest variance of the new noiseless level before observing the old gauges.
- Largest reduction in log determinant of the linear estimation error covariance of the ten signs.
- Largest reduction in the trace of that covariance.
- Largest minimum spread across the seven unresolved triples.

Use independent, equally likely signs with mean zero and variance one. For the covariance calculations only, use uncorrelated zero-mean measurement errors with the variance of a uniform distribution across each error interval. Center levels by subtracting the contribution common to all states. Use the actual ten linear coefficients at each proposed site. Recompute each optimum for each offered error. Break ties within one trillionth of the largest score by taking the lowest north coordinate, then the lowest east coordinate. The searches are numerical. We will also report any nearly tied maxima that change the conclusion.

## Measurements

For each selected site report the open error threshold implied by the seven triples, the count remaining unresolved at the offered error, the two improvements in linear state estimation and the grid maximum of each score. Count how many equal-cost sites satisfy the worst-case requirement at each offered error. Distinguish conclusions about this finite sample from the separate continuous bound and from any physical forecast. Keep unfavorable comparisons. These objectives serve different purposes. Optimizing one by construction does not establish general method superiority.
