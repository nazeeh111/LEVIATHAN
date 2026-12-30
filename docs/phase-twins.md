# A wave that a line of gauges cannot identify

## Question and result

Can a perfect record of the surface on a straight line settle whether a complete wave will exceed 8 m at a point 72 m to one side? For elevation alone, even infinitely many noiseless sensors and unlimited time can leave the answer ambiguous. This is a counterexample to a universal guarantee. It gives no frequency for such conditions in nature.

The construction below fixes 96 travelling components. Forty-eight independent sign choices alter their phases while leaving the amplitude of **each directional mode** unchanged. One assignment gives a 9.813 m wave at the target, its reflection gives 3.937 m. We can enclose the largest complete sampled wave across this whole sign family between 15.54746757 and 15.54746854 m. A second calculation finds a local phase intervention with a checked timing budget. The numbers here use the exact decimal inputs in [the certificate](../verification/modes.json).

## What the gauges measure

Use a periodic square of side 1,152 m. The deep-water dispersion relation is $\omega_j^2=g|\mathbf{k}_j|$, with $g=9.81$ m s$^{-2}$. Both horizontal wavenumber components are positive integers times $2\pi/1152$ per metre. Each pair has propagation vectors $(k_{xj},k_{yj})$ and $(k_{xj},-k_{yj})$, single-mode amplitude $a=1/\sqrt{48}$ m, centre phase $\phi_j$ and phase split $\delta_j=72k_{yj}$. Set $s_j$ to either sign. The elevation in metres is

$$
\eta_s(x,y,t)=2a\sum_j \cos(k_{xj}x-\omega_jt+\phi_j)
                  \cos(k_{yj}y-s_j\delta_j).
$$

At $y=0$ the sign disappears. The record agrees for every $x,t$, even after the forecast time. Orthogonality of the distinct spatial modes gives mean zero, spatial variance $48a^2=1$ m² and reference $H_s=4$ m. This is a spatial reference over the whole periodic domain. It need not equal a short local estimate at the focus.

The target is $(0,72)$ m. Sample from −18 through +18 seconds at 0.125 s. An upward crossing starts at the first strictly positive sample after a nonpositive one. Take the maximum minus minimum from each such index up to, but excluding, the next crossing index. Ignore boundary fragments. The primary event requires a complete wave at least twice the fixed reference height. This definition differs from a crest alone and from the full time-window range.

We deliberately chose an example that straddles the threshold. The mode generator sampled a peaked directional spectrum on the lattice and made 22 pairs coherent. Seed 117 and 22 coherent pairs were chosen after inspecting candidate launches. The two outcomes are witnesses, never estimates of prevalence. The decimal certificate defines the example independently of the pseudorandom generator.

**Decision consequence.** Every decision rule receiving only those elevation histories and amplitudes sees the same input in both worlds. A deterministic classifier must be wrong in at least one. Even a randomized classifier has worst-case error at least one half on the two worlds, since its probabilities of error sum to one. A probabilistic forecaster may still exploit nonuniform priors. An off-line elevation measurement, directional motion, wind field or radar data can change the information set. The statement does not cover a predictor observing its own target at all times.

## A sharp result without enumerating every assignment

On the target time grid write the vector of elevations as $e+Os$, with even part $e$ and odd component columns $O$. For any fixed pair of times, the sign on each column can be chosen independently. Thus the largest earlier-to-later drop over all assignments is exactly

$$
U=\max_{i<j}\left[e_i-e_j+\sum_k |O_{ik}-O_{jk}|\right].
$$

The two maxima commute because both sets are finite. The inner maximum is attained by the signs of the column differences, with either sign at a tie. This requires quadratic time in the number of samples and linear time in the number of modes. Every complete upward-crossing wave has its maximum before its minimum. It follows that $U$ bounds its height. A drop can span multiple waves, so equality for a given problem needs a witness.

In this example the sign vector for indices 144 and 183 (0 and 4.875 s) attains the upper bound to the tolerance of the integer enclosure. The verifier explicitly checks crossing signs and the height within complete waves of the witness. The more permissive unordered range bound of 15.660 m is larger. Some sign assignments coincide because of phases at multiples of $\pi$.

## Buying information

In the small interactive catalogue the sign is shared within each of ten groups, assigned cyclically by mode index. Of the 1,024 assignments, 37 cross the 8 m criterion. These counts are exact for the floating implementation's sampled catalogue. For a new probe at $(-96,y)$ m use one observation per second from −75 through −30 s. At each of 25 trial offsets in steps of 6 m, let $h_s$ denote the history. Let $P$ and $N$ denote positive and negative assignments. The largest **open** error radius allowing guaranteed classification is

$$
r_*=\tfrac12\min_{p\in P,n\in N}\|h_p-h_n\|_\infty.
$$

Opposite closed error boxes intersect at the midpoint for the minimizing pair at radius $r_*$. They are disjoint below it. The best point on this particular grid is at $y=138$ m. This design supposes the catalogue exhausts the possibilities. It is emphatically sensitive to that assumption.

For the 48-sign family let $b=As+\epsilon$ be additional observations with the known even part removed, $|\epsilon_i|\leq d$. Any matrix $W$ gives row-wise bounds

$$
|\eta-e-Wb|\leq |O-WA|\mathbf{1}+d|W|\mathbf{1}.
$$

Here absolute values and inequalities are componentwise. This follows from the triangle inequality and $|s_i|\le1$. The code intersects intervals from several regularized inverses. These are sufficient, generally conservative bounds, computed in floating point. A full-wave upper bound follows by taking the largest earlier upper endpoint minus later lower endpoint. For a lower bound, find a guaranteed positive crest before a guaranteed negative trough, bracketed by a nonpositive sample before and a positive sample after, with no intervening possible upward crossing. The two samples must lie within one complete wave. An inconclusive interval demands abstention.

At 3 cm error allowance on exact central readings, the **interval method abstains** for both twins with the single best catalogue probe. This outcome describes the method. Solving the discrete problem changes the conclusion, as shown below. With the 12-probe layout even this interval test forces the event for the focus and excludes it for the reflection. The field has known frequencies, amplitudes and phase centres. Unknown modes, timing uncertainty or spatial error require a new allowance or model. The earlier end of the future window is 12 s after the last measurement. Thirty seconds is measured to the nominal focus.

### An exact one-probe test for the two reference seas

The independent sign switches are binary. Allowing any sign value between −1 and 1 loses information. Keep all 48 pairs separate and use one probe at $(-96,138)$ m. Take 46 one-second readings from −75 through −30 seconds. **Either reference trace is separated from every physically distinct assignment by more than 3 cm in at least one reading.** If the true world is one of the two references, arbitrary errors up to 1.5 cm per reading still cannot make a different surface consistent with the same error budget. This is a local result about those two histories. We did not establish pairwise separation for every possible history.

To check this, let $C_j$ be the entire probe-history change from flipping pair $j$ away from the all-positive assignment. Up to an overall sign, the change from the all-negative assignment uses the same columns. A competing surface corresponds to a nonempty subset of the nonzero columns. Two pairs have $k_y72$ an integer multiple of $\pi$ and flipping them changes nothing.

1. Round each entry down to the grid $1/Q$ with $Q=10^9$, after checking the absolute error is at most $2/Q$. A subset whose true sup norm is at most 0.03 m would have every integer component bounded in magnitude by $B=0.03Q+96$.
2. For a compulsory flipped index $j$, an integer vector $w$ rules it out if $w\cdot C_j+\sum_{k\ne j}\min(0,w\cdot C_k)>B\sum_i |w_i|$ in integer units, summing over the remaining columns. This holds for 18 successive eliminations. The linear program proposes these vectors. The checker recomputes all inequalities using integers.
3. Split the remaining 28 columns in half. Form all 16,384 sums from each half. Use six coordinates to index the first list in buckets of width $2B+1$. For each second-list sum visit every bucket that could match its negative within $B$ in the six coordinates. Check every surviving pair on all 46 readings. Only 495 nonempty candidates reach that last check, and none pass. This screens all 268,435,456 remaining subsets without assuming a statistical distribution.

Run the second standard-library checker and compare the result to [its saved receipt](../verification/probe-receipt.json).

~~~sh
python3 -B verification/probe.py
~~~

The available 1.5 cm radius is a sufficient bound for this sensor and model. It excludes clock, geometry, unresolved modes and model error unless their effects fit the same total per-reading allowance. The [search code](../verification/design_probe.py) is optional and the [checked projections](../verification/projections.json) suffice.

## What survives nonlinear dynamics

A lateral reflection maps a solution of the ideal isotropic water-wave equations with a symmetric domain and bottom to a reflected solution. Elevation on the plane of reflection agrees for all times of existence. This symmetry applies to the reflected pair. Independent flips of individual modes need not survive nonlinear coupling.

The check evolves initial free-surface elevation and potential from −48 s in two separate runs. The potential of a travelling component is $ag\sin(\theta)/\omega$ at launch. The solution uses a periodic, infinite-depth third-order spectral expansion, classical fourth-order Runge–Kutta, and a strict per-coordinate cutoff $4K<N$. No wind, currents, dissipation, walls or breaking enter the model. The solver follows the method of [Dommermuth and Yue](https://doi.org/10.1017/S002211208700288X). Linear initial potential can generate nonlinear adjustment transients.

| Grid | Step | Focus height / Hs | Reflected height / Hs |
|---|---:|---:|---:|
| 96 × 96 | 0.250 s | 2.4280 | 1.0256 |
| 96 × 96 | 0.125 s | 2.4280 | 1.0274 |
| 144 × 144 | 0.125 s | 2.4369 | 1.0291 |

The maximum mismatch along the reflection line stayed below $4\times10^{-15}$ m. Over the entire −48 to +18 second evolution, halving the time step changed the target trace by at most 0.00039 m root mean square across the two cases. Increasing the grid changed it by up to 0.024 m. This discretization check supplies no error estimate for the omitted higher orders.

## A timing intervention with a checked radius

Start from the focused world. Add $\omega_j d_j$ to the centre phase of pair $j$. The two members receive the same delay and the spatial spectrum is unchanged. Negative values mean a planned advance. The entire launch must be programmed before the experiment. This is an ideal incident field, not a means to edit an incoming ocean wave.

A smooth maximum of the sampled ranges at nine points plus a small mean-square timing penalty is minimized with box constraints. The first tested delay cap, 0.25 s, suffices. Reordering the same delays 96 times produced no equally successful launch. Each delay vector is then fixed for evaluation.

**Continuous enclosure.** The intended stronger goal is a range below 8 m at every fixed point of $[-12,12]\times[60,84]$ m over $[-18,18]$ seconds. The checked mesh uses 2 m spatial steps and a 1/8 s time step. If $M_i$ bounds the pure second derivative in coordinate $i$, linear interpolation errs by at most $M_i h_i^2/8$. Successive linear interpolation operators have sup norm one, so their errors add. Two different times at the same spatial location have the same spatial interpolation weights. Thus a convex combination of corner differences is no larger than the largest temporal range at a grid location. Adding both interpolation errors gives the continuous bound

$$
R \leq R_{\rm grid}
 +\frac14\sum_j 2a\left[(k_{xj}h_x)^2+(k_{yj}h_y)^2+(\omega_jh_t)^2\right].
$$

For additional independent pair timing errors bounded by $\tau$, the mean value theorem adds at most $4a\tau\sum_j\omega_j$ to a difference. The number is an error allowance for the implemented phase schedule. It is separate from the nominal command cap.

| Independent check | Enclosure |
|---|---:|
| Largest sampled range in the square | ≤ 7.44729196 m |
| Interpolation allowance | ≤ 0.05171847 m |
| Continuous range | ≤ 7.49901042 m |
| Continuous range with an extra 28 ms per pair | ≤ 7.99783713 m |
| Unavoidable range with any 180 ms command cap | ≥ 8.03745491 m |

For the last row consider only the target difference at −0.625 and −5.500 s. Each pair contributes $A\cos(\omega d)+B\sin(\omega d)$. For $|d|\le b$ with $\omega b<1$, it contributes at least $\min(A,A\cos(\omega b))-|B|\sin(\omega b)$. Add these lower bounds. For the **range** problem, a cap of 180 ms is insufficient and 250 ms suffices. The strict inequality and continuity of the range make the limiting value an infimum. It does not prove that 180 ms cannot eliminate a particular crossing-defined wave.

**Where the claim ends.** At a single point the third-order solver gives a 7.298 m wave for the modified launch. In a wider, **linear** 25 × 25 survey, 256 locations experienced an increase and the largest remaining wave was 8.073 m. This is a finite sample over a longer 68 s window. It cannot exclude harm between sampled points. Realization would require controllable directional modes, calibrated actuation and verification of reflections, offsets and timing. A 1:100 length scale would shrink times by ten under Froude scaling, making millisecond precision relevant. No such experiment was performed.

## Check without installing a package

Run the command below from the source root. It reads **only** the prescribed mode integers, phase and delay decimals. It computes intervals for $\pi$ using Machin's identity and alternating series, for roots by integer square root, and for trigonometric functions by Taylor bounds with range reduction. It uses checked lower-precision integer dot products with explicit error allowances. No simulation output is used as truth.

~~~sh
python3 -B verification/certify.py
~~~

Compare the output with [the saved receipt](../verification/receipt.json). The [source](../verification/certify.py) is intentionally separate from the optimizer. This is a numerical proof for the declared finite model with hand-derived analytic inequalities, not a machine-checked proof of the water-wave equations or evidence of priority.
