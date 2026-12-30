# Predicting a drop and observing a sea are different design problems

An array can recover an entire field and still do poorly at a short forecast. An array can also be blind to entire directions and predict one quantity well because the invisible component vanishes where it matters. Here we give explicit examples, derive the optimal worst-case scalar error in a linear band, and design rows of gauges for a *region* of forecast targets.

These are calculations on defined classes of waves. A high worst-case error has no associated occurrence probability. It can reflect extreme superposition within the allowed class. It cannot be interpreted as an expected error in real oceans.

## Two complete records can still hide the event

The [first example](phase-twins.md) makes one line blind. Now observe every surface elevation on both coordinate axes in a periodic square of side $L=1152$ m. Both histories can be nonzero, perfectly measured, and identical in two seas. The second line intersects the first at a right angle.

Let $X=2\pi x/L$, $Y=2\pi y/L$ and $\omega_n=\sqrt{(2\pi g/L)\sqrt n}$, where $n$ is the sum of the squares of integer mode indices. In metres, use the following two standing fields.

$$
\begin{aligned}
G&=-\sqrt 2(\cos(4X)\cos(6Y)+\cos(6X)\cos(4Y))\cos(\omega_{52}t),\\
F&=-\sqrt 2(\sin(7X)\sin(Y)+\sin(X)\sin(7Y))\cos(\omega_{50}t),\\
\eta_A&=G+F,\qquad\eta_B=G-F.
\end{aligned}
$$

The four products have disjoint spatial frequency supports. Flipping $F$ preserves the amplitude of every directional travelling component. Each product contributes $2/8$ m² to the long-time space-time mean square. We use the resulting scale $H_s=4$ m in both worlds. A standing field need not have constant instantaneous spatial variance.

On either axis $F=0$. At $(288,288)$ m the two temporal signals become $2\sqrt 2[\cos(\omega_{52}t)\pm\cos(\omega_{50}t)]$. In B, the mean value inequality bounds the entire range from −18 to +18 s by $4\sqrt2(18)|\omega_{52}-\omega_{50}|<0.618$ m. In A the crest at zero is $4\sqrt2$ m. The elevation five seconds later is below −5.64 m. They lie between successive upward crossings. Indeed the sum factors into a carrier cosine and a positive beat envelope on this interval. The carrier angular frequency is the average of the two frequencies, about 0.618 rad/s. The upward crossings on either side lie near −2.54 and +7.62 s.

**Why the ambiguity survives nonlinear interactions.** Initialize both elevation and potential with the same spatial parities. For each standing product replace its temporal cosine in the potential by $-g\sin(\omega t)/\omega$. The first state is invariant under a half-turn. The second is its reflection in the vertical axis. For any unique evolution commuting with these symmetries, including the symmetric ideal free-surface problem while smooth, these relations persist. On one measurement axis reflection fixes every point. On the other, reflection and the half-turn take a point to the same place. The line equality follows for as long as both solutions exist. It requires no linear superposition after initialization. An asymmetric bottom, wind or current need not preserve it. The symmetry does not guarantee which target wave crosses the threshold. That part has to be checked.

The [solver](../leviathan/crossing.py) advances the states separately from −75 s and measures the highest complete upcrossing wave in the final 36 s. It checks every sampled point along both axes at every time step.

| Evolution | Wave A (m) | Wave B (m) | Maximum disagreement on either line (m) |
|---|---:|---:|---:|
| Analytic linear field sampled at 8 Hz | 11.31107 | 0.35289 | 0 |
| Linear solver, 96² | 11.31106 | 0.35288 | < 10⁻¹⁵ |
| Cubic solver, 96² | 11.64981 | 0.52251 | < 2 × 10⁻¹⁵ |
| Cubic solver, 144² | 11.65923 | 0.52181 | < 5 × 10⁻¹⁵ |

The extra point at (288, 144) m sees a peak split of 4.274 m in the finer nonlinear run from −75 to −30 s at 1 Hz. It breaks *this pair's* ambiguity. The largest sampled slope in the fine nonlinear run was 0.139 and the largest relative energy change about 0.00000227. These are numerical diagnostics. They do not bound missing higher-order effects or verify tank realization.

Reflection ambiguity and uniqueness for wave equations have a long history. See [Fernández-Bertolin, Gröchenig and Jaming](https://arxiv.org/abs/1711.05520) on intersecting observation sets for Helmholtz and Laplace solutions. The calculation here uses a particular right-angle symmetry, an equal-spectrum gravity-wave example, a full-wave event and a separate free-surface test. No general assertion about two arbitrary curves follows.

## A different question with unknown amplitudes

Give up knowledge of the launch. Use the following larger class, with freely variable complex amplitudes $b$.

$$
 \eta(x,y,t)=\mathrm{Re}\sum_{m,\ell,s} b_{m\ell s}
  \exp(i[K(mx+\ell y)+s\omega_{m^2+\ell^2}t]),\quad K=2\pi/L .
$$

Here $m=1,\ldots,12$, $\ell=\pm1,\ldots,\pm12$ and $s=\pm1$. Both propagation signs occur. The real part supplies the negative along-line indices. Axial modes and the mean are excluded. Long-time space-time mean square is $\|b\|_2^2/2$, so impose $\|b\|_2\le B=\sqrt 2$ in metres. Upper bounds on linear energy alone permit implausibly large local concentrations. This is a test of that assumption.

At each of $J$ rows at offsets $y_j$, sample the full period at 25 equally spaced x coordinates. The spatial Fourier transform recovers the twelve complex positive-index channels, with a factor of two to undo the real-part convention. Sample once a second through −30 s inclusive. Divide the transformed samples by $\sqrt{JN}$ for $N$ observation times. Call the resulting linear map $T$. By Parseval its norm on a field equals $\sqrt 2$ times the RMS of the real readings. Any measurement noise with aggregate RMS at most $\epsilon$ m gives a complex error of norm at most $\delta=\sqrt2\epsilon$. Conversely any complex error in this ball can be realized by a real zero-mean sample array. This model uses one **aggregate** error budget. The earlier catalogue used independent per-reading bounds.

Forecast the **signed elevation at zero seconds minus the elevation five seconds later** at $(0,y_*)$, with $y_*=72$ m unless specified. Write this quantity as $\mathrm{Re}(c^*b)$, where the star means conjugate transpose. The forecast times are 30 and 35 seconds after the last input. This particular two-time functional can help explain what a wave forecast requires. A successful estimate alone does not detect an individual rogue wave.

## If temporal frequencies could be separated perfectly

Each pair of cross-line signs at absolute index $n$ has two columns $\exp(\pm i K n y_j)/\sqrt J$. Their smaller singular value is

$$
 \left(1-\left|J^{-1}\sum_j e^{2iKny_j}\right|\right)^{1/2}.
$$

A small value amplifies measurement error. A zero value leaves an invisible direction. Maximizing the worst singular value over $1\le n\le12$ gives two explicit designs.

- **Two rows.** Set $d=L/26$. The offsets $0,d$ attain worst coherence $\cos(\pi/13)$. To see optimality, put the 13 multiples of twice the spacing divided by $L$ on the unit circle, including zero. Two are at circular distance at most $1/13$ of a turn. Their difference gives one of the twelve indices with at least this coherence. Equal spacing of those 13 multiples attains the bound.
- **Four rows.** Set the offsets to $d$ times $0,1,3,-4$. Form 13 unit vectors in four complex dimensions from the row phases at indices 0 through 12. If their matrix is $V$, then $\|V^*V\|_F^2\ge13^2/4$ by Cauchy–Schwarz on its at most four nonzero eigenvalues. Removing the diagonal shows maximum squared off-diagonal correlation at least $3/16$. The ordered differences of the four residues $0,1,3,9$ run once through the 12 nonzero residues modulo 13. Thus the squared magnitude of each nonconstant phasor sum is $4-1=3$. This attains the bound simultaneously for all twelve indices.

These are applications of classical packing and difference sets. See [Achieving the Welch bound with difference sets](https://dihana.cps.unizar.es/proceedings/ICASSP/2005/pdfs/0301057.pdf). The optimality statements are for resolved pairs. Finite duration can change the best layout substantially.

## A sharp finite-time error

Suppose $h=Tb+e$ with these two Euclidean bounds. For any rule, the two fields $b$ and $-b$ can both produce zero observations if $\|Tb\|\le\delta$. Their targets have opposite sign. Thus a lower bound on the worst absolute error is the maximum of $\mathrm{Re}(c^*b)$ under both bounds. On the other side, estimating by $\mathrm{Re}(w^*h)$ gives the upper bound $B\|c-T^*w\|+\delta\|w\|$.

Define $D_\lambda=(1-\lambda)I/B^2+\lambda T^*T/\delta^2$ for $0\le\lambda<1$. Weighted Cauchy–Schwarz gives the optimal worst-case error

$$
 R_*=\inf_{0\le\lambda<1} \sqrt{c^*D_\lambda^{-1}c}.
$$

For an interior optimum let $v=D_\lambda^{-1}c$. The derivative condition gives $\|v\|/B=\|Tv\|/\delta$. Both equal $R_*$. Thus $v/R_*$ is a feasible lower witness and $w=\lambda Tv/\delta^2$ attains the matching upper bound. At zero the derivative condition instead permits using the full signal budget with $w=0$. At a right-end infimum, take the limit on the observable subspace. There can be no target component in the null space in that case. This is a specialization of [optimal recovery in Hilbert space](https://arxiv.org/abs/2111.02601) and [recovery on intersections of ellipsoids](https://www.sciencedirect.com/science/article/pii/S0885064X24000189).

The [implementation](../leviathan/recovery.py) diagonalizes twelve small blocks, searches the convex squared bound by its derivative, and verifies both witnesses on literal sampled exponentials. It normalizes the lower witness to feasibility and evaluates the actual decoder residual for the upper witness. Across 96 combinations the numerical gap was below 0.000001 m. Unlike the launch checker this uses floating point.

| Layout | 46 readings | 180 | 600 | 1,800 |
|---|---:|---:|---:|---:|
| One row | 58.507 | 50.800 | 46.217 | 46.180 |
| Two, resolved optimum | 52.736 | 26.132 | 1.504 | 1.366 |
| Four, resolved optimum | 31.901 | 3.733 | 0.772 | 0.725 |
| Four, offsets 0, 144, 288, 432 m | 38.630 | 25.924 | 25.426 | 25.404 |
| Four, shifted to 216, 360, 504, 648 m | 40.130 | 8.662 | **0.593** | **0.587** |
| Four, offsets 0, d, 2d, 3d | 45.096 | 11.688 | 0.822 | 0.754 |

Values are absolute errors in metres for 1 cm RMS error on the readings. The prior alone gives 62.732 m. The last decimal is rounded. The shifted design was added after the initial comparison.

## A useful blind spot can be dangerously narrow

Both uniform designs lose rank at $n=4,8,12$. In the shifted layout the invisible combination at each such frequency vanishes at 72 m. This holds even though no row is at the target. The phenomenon uses periodicity. At transverse displacement $q$ from that special target, the unobservable subspace alone induces an error floor

$$
 B\left(\sum_{m=1}^{12}\sum_{n\in\{4,8,12\}}
 4\sin^2(Knq)\,|1-e^{5i\omega_{m^2+n^2}}|^2\right)^{1/2}.
$$

Each pair contributes twice the squared sine from projection onto its unit null direction. The two temporal signs double the term. This lower bound survives arbitrarily long noiseless observation of these rows. It rises from zero at the design point to 1.393 m at a displacement of 1 m. This sharp sensitivity motivated an interval objective.

## Designing for an interval

Keep four rows, each with 25 gauges. The [exploratory optimization](target-plan.md) uses the same sampling times and error bound. At each of two recording lengths it minimizes the worst scalar error over nine equally spaced target positions in [60,84] m. The search starts from three geometries and uses derivatives of the recovery objective to move the rows. More precisely, the derivative at an interior optimum is $-\lambda\,v^*(\partial T^*T)v/(2\delta^2 R_*)$, where the differentiated matrix is the whole Gram matrix. These designs are feasible examples. The search does not establish globally optimal positions.

Check 97 targets at 0.25 m spacing. At each target the wave and decoder witnesses bound the true error from both sides. For intervening positions use linear interpolation of the two neighboring decoders. The decoder errors combine convexly. The remaining interpolation error of the target is at most $B\|c''\| h^2/8$ with $h=0.25$ m. Each second derivative multiplies a component by $-(K\ell)^2$, so the norm is constant. The extra allowance is below 0.000983 m.

| Four-row design | Worst error over 24 m at 180 readings | At 600 readings |
|---|---:|---:|
| Original reference at (0, d, 3d, −4d) | 4.435–4.437 m | 0.789–0.791 m |
| Shifted uniform | 19.922–19.924 m | 16.079–16.081 m |
| Optimized at 180 | **0.840–0.842 m** | 0.678–0.680 m |
| Optimized at 600 | 1.017–1.019 m | **0.659–0.661 m** |

The 180-reading design locates rows at approximately −501.59, −97.02, 103.68 and 245.27 m modulo 1,152. The large gain against the initial reference largely disappears when that reference is allowed to choose its placement. See the full search below. The 600-reading design puts a row within 1 m of the center and does better at its own duration. The layouts assume freely placeable rows and exact coordinates. They do not account for mooring access, costs, local water depth, synchronization or unavailable modes. Prospective assessment requires independent field data from the actual instrument geometry.

## The strongest comparison changes the result

The original spectral reference was one of many tied optima. An independent reader proposed translating it by 170.5 m and moving its third row back by 576 m. Each resolved coherence remains $\sqrt3/4$. Repeating the calculation gives a 180-reading bound between 0.98878 and 0.98977 m. This prompted a [separate search](spectral-family-plan.md) over **all** equally conditioned placements.

Why is the search possible? At equality in the four-row Welch calculation, the four rows of $V$ are orthogonal. For distinct physical offsets $y_j,y_k$ the sum of the powers 0 through 12 of $e^{2iK(y_j-y_k)}$ must vanish. This implies a nontrivial thirteenth root of unity. Up to a common continuous translation, all row coordinates are therefore integer multiples of $d=L/26$, with four distinct residues modulo 13. Equality also requires the twelve squared phasor sums to equal three. Together with 16 at index zero, the inverse length-13 discrete Fourier transform gives the multiplicities of the ordered differences. The zero residue occurs four times, every nonzero residue once. This establishes necessity as well as sufficiency.

Enumerate four-element subsets modulo 26. There are 832 valid sets before quotienting by translations and reflection, 16 inequivalent shapes afterward. Every row can independently be on either half of the periodic square. Treating the rows only modulo 13 would lose this freedom.

For a given shape, moving the target interval by the opposite displacement accounts for every common shift of the array. The wave class is invariant under translation and reflection. If the unknown interval center lies in $[k,k+1]$, every interval of half-width 12 m around such a center contains every integer from $k-11$ to $k+12$. Thus the maximum lower witness at these 24 positions gives a lower bound on the entire placement cell. Keep every potentially competitive cell, bisect it, and inherit the bound. Intersecting the intervals in a child $[a,b]$ gives $[b-12,a+12]$. Its endpoints and center provide additional lower witnesses. A sampled placement with the earlier interpolation allowance supplies an upper bound for pruning. The implementation uses ten bisections. It also retains the lower bounds of all discarded cells. Orientation and periodic wraparound are checked separately.

| 1 cm RMS observation error | 180 readings | 600 readings |
|---|---:|---:|
| Best placement among all resolved optima | 0.84071–0.84171 m | 0.64515–0.64615 m |
| First interval search, three starts | 0.84052–0.84152 m | 0.65966–0.66065 m |
| Additional search starting at the better placement, spectral constraint released | 0.83825–0.83925 m | 0.63933–0.64032 m |

At 180 readings the first two intervals overlap. At 600 readings the first interval search did **worse** than the best spectral placement. Starting from the stronger reference and then moving the rows without its constraint gives a small reduction at both durations. In this model the differences are on the millimetre scale. The last row gives feasible designs only. All intervals here describe numerical lower and upper bounds. They are neither confidence intervals nor directed-rounding proofs.

The conclusion is about placement. Perfectly conditioning the separated frequency pairs leaves a continuous family of choices. Those choices can be decisive at finite duration. A favorable comparison with one arbitrary member would obscure that fact. All calculations use one stationary idealized spectrum support. The [implementation](../leviathan/spectral.py) includes the alternative suggested in review. The [tests](../tests/test_spectral.py) compare all residue quadruples to the conditioning formula, check translations and reflections independently, and test the placement-cell lower bound.

## Reproduce

~~~sh
python -m leviathan.crossing
python -m leviathan.recovery
python -m leviathan.design
python -m leviathan.spectral
~~~

The crossed case advances both states, so it takes longer. The other three commands need no ocean data. The [tests](../tests/test_recovery.py) compare the analytic Gram with literal matrices, the Fourier samples with real fields and the error bound with adversarial and random perturbations. The [design tests](../tests/test_design.py) check gradients and an independently sampled interval. The [first plan](cross-plan.md) and [follow-up](target-plan.md) record chronology.
