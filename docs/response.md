# A response that disappears when the power doubles

Two simulated media give the same ideal result every time the experiment doubles the power. At four of the 21 measured power levels they make **opposite predictions about the direction of nonlinear acceleration**. Repeating the same comparison more accurately cannot resolve the discrepancy.

The remedy is to change which powers are compared. The [planned experiment](response-plan.md) selects 43 comparisons, tolerates one arbitrarily unreliable pair and predicts the other 167 comparisons. A follow-up design reaches a tighter worst-case error with 38 comparisons. This is an intensity-only experiment on a controlled equation. The construction does not identify an unknown ocean mechanism.

[Run the experiment](../leviathan/constitutive.py) · [Inference code](../leviathan/response_graph.py) · [Numerical study](../verification/response-study.json) · [Independent checker](../verification/response.py)

## What is measured?

Let a complex envelope $A$ obey the one-dimensional nonlinear Schrödinger equation

$$
 i A_t + a A_{xx} + f(\rho) A = 0,\qquad \rho=|A|^2.
$$

Here $a>0$ measures dispersion, $f$ is a smooth real phase rate and $\rho$ is intensity. The desired response is

$$
 H(s)=2as f'(s).
$$

Positive $H$ contributes inward acceleration at a smooth intensity maximum in this convention. It does not imply that the peak will continue to grow. The full motion also depends on the phase and linear dispersion.

The [local intensity identity](mechanisms.md) extends by the chain rule. With $P'(s)=H(s)$ it reads

$$
 \rho_{tt}
 =\partial_{xx}\left[-a^2\rho_{xx}+4a^2|A_x|^2-P(\rho)\right].
$$

In detail, $\rho_t=-\partial_x[2a\,\mathrm{Im}(\bar A A_x)]$. Differentiate that current in time. The two contributions proportional to $f$ without derivatives cancel. The remaining nonlinear current derivative is $2a\rho f'(\rho)\rho_x$. Taking the negative spatial derivative gives the displayed nonlinear term.

Prepare two launches at different powers, using the same shape and the same unknown phase profile. Consider a common turning point with $\rho_x=0$ and known nonzero $\rho_{xx}$ at launch. Normalize the measured intensity acceleration by that curvature. The first two terms in brackets scale linearly with launch power, as does the curvature. The quotient therefore has the form

$$
 B(s)=\frac{\rho_{tt}}{\rho_{xx}}=K-H(s),\qquad
 B(s_i)-B(s_j)=H(s_j)-H(s_i).
$$

The unknown $K$ can change across pairs. It must match **within** each pair. The difference is a direct measurement of the change in response. We never divide by the measured intensity at a dark node. A flat turning point with vanishing curvature is inadmissible.

One calibrated measurement supplies an absolute level. For a real launch $\sqrt{s}(1+e\cos x)/(1+e)$ with $e=0.2$, at $x=0$ the linear solution replaces $\cos x$ by $e^{-iat}\cos x$. Its ratio of temporal to spatial intensity curvature is $a^2/(1+e)$. Thus $H(s)=a^2/(1+e)-B(s)$ at the reference. Without a calibrated reference, adding a constant to $H$ changes no contrast. This corresponds to adding a multiple of $\log s$ to $f$ on the positive interval of interest. Adding a constant phase rate is also invisible.

## A specific ambiguity

At $a=1/2$ take

$$
 f_0(s)=\frac{s}{1+0.8s},\qquad
 f_1(s)=f_0(s)-\frac{0.35\log 2}{2\pi}\cos(2\pi\log_2(4s)).
$$

The simulation stays in the positive range and stops if an evaluated intensity is below 0.01. The corresponding responses differ by $0.35\sin(2\pi\log_2(4s))$. This vanishes at the reference $s=1/4$ and repeats exactly under doubling. The two launches therefore have the same *ideal contrast* at every doubling. The individual movies, individual accelerations and higher time derivatives need not agree.

This is a general ambiguity. On any positive interval, an unknown function periodic in log intensity with period $\log r$ can be added to $H$ without affecting the measured changes at ratio $r$. It can be chosen to vanish at a single reference. For continuous observations a second ratio can eliminate the ambiguity. For example, suppose ratios 2 and 3 are both measured wherever their two endpoints lie in $[s_0,6s_0]$. Write the difference in candidate responses as a continuous function of $\log(s/s_0)$. The first ratio allows a continuous $\log 2$-periodic extension from $[0,\log 2]$ agreeing throughout the interval. The second imposes period $\log 3$ on that extension because the relation holds for an entire fundamental interval. The periods have irrational ratio by unique factorization. Their integer combinations are dense, so continuity forces a constant. The reference removes that constant. This argument concerns noiseless observations at a continuum of powers. It gives no finite-noise stability bound.

## The finite experiment

Use $s_j=2^{j/5}/4$, for indices 0 through 20. One comparison connects two indices by an edge. The edge reports the response at the upper index minus the response at the lower index. All pairs five steps apart form five separate chains. Only one chain contains the reference.

This is related to the [Fine–Wilf periodicity theorem](https://cs.uwaterloo.ca/~shallit/Talks/fine6.pdf). For two coprime steps $p,q>1$, the grid with $p+q$ vertices and all edges of length $p$ or $q$ is a cycle. Repeated addition of $p$ modulo $p+q$ visits every vertex. Each step is either $+p$ or $-q$ in ordinary coordinates. Removing the last vertex leaves a connected path on $p+q-1$ vertices. Removing the last two instead breaks the cycle in two places, since those two vertices are not adjacent. Extending beyond the connected length preserves connectivity by attaching each new vertex to an earlier one. Even at the shortest connected length, the loss of a single comparison can disconnect the path.

### How much uncertainty survives one failed experiment?

Suppose the reference has error at most $b$ and all but at most $k$ edges have error at most $\delta$. The other edges may be arbitrarily wrong. Define $D$ as the largest distance from vertex zero to any vertex, maximized again over removal of up to $2k$ edges. Count edges in a shortest remaining route. Disconnection means infinite distance. For a finite connected surviving network the exact worst possible absolute error of the best estimator over all measured powers is

$$
 R=b+\delta D.
$$

The risk here is the maximum absolute error over the measured values of $H$, with worst-case observations. There is no probability distribution.

**Upper bound.** Two explanations fitting the same observations can each blame up to $k$ edges. Delete their union. On any remaining edge their predicted differences agree to within $2\delta$. At the reference they agree to within $2b$. Following a shortest surviving path bounds their separation by $2R$. Taking the midpoint of the feasible range separately at each vertex yields the claimed error bound. These midpoints need not jointly constitute a feasible physical explanation.

**Attainment.** Choose a deletion pattern attaining $D$. Write $d_j$ for the resulting distances to the reference. The two assignments $H_j^\pm=\pm(b+\delta d_j)$ both explain a reference reading of zero. Neighboring distances differ by at most one, so both explain zero on the surviving edges. Partition the removed edges into two groups of size at most $k$. Give the first group the exact changes of one assignment, the second group those of the other. Each assignment can reject the group belonging to its rival. They disagree by $2R$ at a farthest vertex. If a component is disconnected, an arbitrary shift there gives unbounded error instead. Arbitrary assignments on finitely many positive levels can be interpolated smoothly and integrated as $f'(s)=H(s)/(2as)$. No smoothness budget or shape restriction has been assumed.

For the actual observations, each retained edge with reading $z$ gives two inequalities. In the forward direction the change is at most $z+\delta$. In the reverse direction it is at most $-z+\delta$. A negative cycle rules out that set of readings. Otherwise shortest paths give sharp upper bounds on any response difference. They are attainable by the vertex potentials equal to the shortest distances from the starting vertex. Other components have arbitrary shifts. Reverse the path direction for a lower bound. Take the outer envelope over feasible omissions. The Python implementation supports zero or one omitted comparison. It keeps JSON decimals exact for the path and reference calculation, using common integer units and rational arithmetic. When called from Python with floats it uses their shortest printed decimal values. Displayed endpoints round outwards to floating point and can be much wider than the mathematical interval when the anchor is huge. The point estimate rounds the exact midpoint. The independent reader uses Decimal path relaxations.

## Which measurements did the design choose?

The reported error model uses $b=\delta=0.003$ and $k=1$. The largest allowed intensity ratio is four, corresponding to a step of ten. Each pair compares two powers. A conjugate repeat at each power makes four simulated launches per pair. A ratio is a setting, a pair is a comparison, and neither is a count of physical instruments.

| Design | Measurements | Maximum surviving distance | Worst error |
|---|---:|---:|---:|
| Step 5 only | 16 | Disconnected | Unbounded |
| Best complete families retaining step 5, steps 5, 6, 9 | 43 | 4 | 0.015 |
| Best complete families from scratch, steps 6, 7, 9 | 41 | 4 | 0.015 |
| Follow-up, individually selected pairs retaining all step-5 measurements | 38 | 3 | 0.012 |

The first search compares all 135 choices of one to three full families with at most 48 pairs. The [follow-up search](../scripts/find_pairs.py) allows different powers to use different ratios. It finds an arrangement with 38 pairs. The independent checker tests every two-edge deletion on this arrangement. No design under the ratio cap can improve its worst error. The only two-step route from 0 to 20 is through 10, and deleting even one of its edges prevents that route. **Minimal measurement count is unresolved.** The search found a feasible arrangement before its time limit. The synthetic tests below use the planned 43 pairs.

## Results and failures

The simulation estimates the two intensity accelerations using five frames at times $-2h,-h,0,h,2h$. Complex-conjugate initial conditions supply the two negative times in this reversible equation. Each pair uses a different random phase. For the rippled medium the maximum contrast error dropped from 0.000105 or less to below 0.000007 when changing from 96 spatial points and $h=0.0125$ to 192 points and $h=0.00625$, with twice as many split steps per interval. The sixteen doubling contrasts for the two media differed numerically by less than 0.00000055. The cancellation in the equation is exact.

Add uniform perturbations up to 0.002 **to the extracted differences**. Then, in the faulty trial, add another 0.23 to the measurement connecting indices 0 and 5. Fit without using the underlying curves. Compare to 167 previously unmeasured pairs simulated with fresh phases at the same 21 powers. The table gives root mean square errors against these simulated readouts. Each entry represents one fixed perturbation draw. The pairs reuse levels, so they are dependent.

| Estimator | Saturation | With fault | Ripple | With fault |
|---|---:|---:|---:|---:|
| Least squares | 0.001153 | 0.028594 | 0.001164 | 0.028597 |
| Degree-four polynomial | 0.006423 | 0.010222 | 0.364667 | 0.366153 |
| Least absolute deviations | 0.001421 | 0.001394 | 0.001436 | 0.001406 |
| Direct interval midpoint | 0.001322 | 0.001318 | 0.001334 | 0.001327 |

Least squares was strongest on the two clean comparisons. Least absolute deviations was close to the interval method with a faulty reading. The specific benefit of the interval calculation is a coverage bound under stated assumptions. In both faulty trials the only feasible omission was pair (0,5). The true response at each level and all 167 true differences were inside their respective intervals in all four trials. Simulated readout error and error against the true change are distinct.

Adding a 0.1-radian cosine phase mismatch between launches invalidated the model for both media. No feasible solution remained with one omission. A consistent set can still reflect a shared bias. In a [subsequent challenge](phase-masks.md), even the sign was wrong at four powers while the model passed all of its consistency checks. Derivative noise, unknown launch curvature, power errors and imperfect time reversal are open issues. This exercise concerns a simulated constitutive law, without evidence of an ocean precursor.

For context, [Chen, Suh and Goldsmith](https://arxiv.org/abs/1504.01369) study recovery from pairwise observations on graphs. [Chen and Murphy](https://arxiv.org/abs/2504.13795) study nonlinear recovery from scattering maps. The calculation here uses launch-time intensity curvature and a deterministic error model. It makes no claim of priority for graph recovery or inverse nonlinear optics.

## Reproduce and supply data

~~~sh
python -m leviathan.constitutive --out response.json
python3 -B verification/response.py
python -m leviathan.constitutive --example pairs.json
python -m leviathan recover pairs.json
~~~

The first command reruns the simulation and the design search. The second checks the published graph distances, archived coverage, omitted measurements and error summaries from saved simulated readouts and predictions. It uses only the standard library. It does not rerun the time evolution or refit the competing regressions. The [receipt](../verification/response-receipt.json) identifies the exact file checked. The third creates the synthetic faulty example. The last accepts JSON with the following fields.

| Field | Meaning |
|---|---|
| intensities | Two to 64 strictly increasing positive levels |
| anchor, anchor_tolerance | Calibrated response at the first level and its nonnegative absolute error bound |
| edges | Up to 512 distinct pairs of zero-based indices, lower index first |
| changes | Measured upper-minus-lower response differences in the same order |
| tolerance | Nonnegative absolute error bound on every reliable difference |
| failures | Zero or one allowed arbitrary error |

A partial result has null limits for levels outside the anchored component in at least one feasible explanation. An inconsistent result means the readings and error model disagree. The learner supplies no response between measured levels. The [tests](../tests/test_response_graph.py) compare bounds to separate linear programs, check a sharp ambiguity, check the phase-rate derivative and exercise disconnected and incompatible measurements.
