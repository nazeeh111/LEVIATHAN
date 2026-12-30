# How little of a wave field has to change?

The [two-sea experiment](phase-twins.md) has a focused member. We can keep this member's directional amplitudes fixed and change its incident phases before launch. Two new global bounds quantify the difficulty of that intervention in the prescribed **linear** model. They concern a strong range constraint over a finite region. No probe, pre-existing sea or operational actuator is assumed to permit this level of control.

## Result

Use the 48 mode pairs, length scale, incident phases and infinite-depth dispersion relation specified in [modes.json](../verification/modes.json) and [the base calculation](phase-twins.md). The first three entries of each row define one pair. The fourth entry is the earlier timing design and is disregarded in this extension. A command $d_j$ adds phase $\omega_j d_j$ to **both** components of pair $j$. A negative delay is an advance. The total linear spectral energy is independent of the command.

Write $x$ and $y$ relative to the original target at $(0,72)$ m. Let $X=[-12,12]^2$ m and $I=[-18,18]$ s. Half-width and half-duration are fixed. With single-mode amplitude $a=1/\sqrt{48}$ m, set

$$
 z_d(x,y,t)=2a\sum_j \cos(k_{yj} y)\cos(k_{xj}x-\omega_j t+\phi_j+\omega_j d_j),
 \qquad R(d)=\max_{(x,y)\in X,\ t,u\in I} [z_d(x,y,t)-z_d(x,y,u)].
$$

Every difference uses **the same position at both times**. We require $R(d)<8$ m. This excludes all waves of height 8 m or more within the square and window. A difference that spans several waves can also violate the requirement. The lower limits below apply to that stronger task.

| Question | Verified result |
|---|---|
| Each pair can move up to 250 ms. How many pairs must change? | **Exactly 28.** Any 27 or fewer leave a range above 8.011527419 m. A 28-pair schedule achieves a range below 7.980 m. |
| All pairs are available. How small can the largest absolute command be? | The infimum is **strictly above 194.848860 ms and strictly below 194.848861 ms**. |
| Which schedule has a practical margin in this model? | The earlier 250 ms design, using all pairs, tolerates at least 28 ms more error per pair. The schedule near the limiting cap has only nanometres of model margin. |

The two optimization objectives differ. No statement about a minimum number of physical paddles follows. A paddle can affect many modes, and a mode can require many paddles. The one-nanosecond mathematical bracket says nothing about precision in nature.

## A lower bound that works against every command

For any point and two times $q=(x,y,t,u)$ let $D_q(d)=z_d(x,y,t)-z_d(x,y,u)$. Pick finitely many $q_i$ and nonnegative weights that sum to one. Since the maximum dominates their average,

$$
 R(d)\ \ge\ \sum_i w_i D_{q_i}(d)
 = \sum_j [A_j\cos(\omega_j d_j)+B_j\sin(\omega_j d_j)].
$$

The $A_j,B_j$ depend only on these test differences and the unmodified field. The right side separates into 48 scalar minimizations. At angular widths below $\pi$ a nonconstant sinusoid has at most one interior stationary point. If the derivative at the left endpoint is positive or that at the right endpoint is negative, its minimum is at an endpoint. In the remaining cases minus the amplitude is a valid lower bound even when a stationary point falls just outside the interval.

Let $L_j$ be a lower bound for that minimum, on the allowed interval, and $A_j$ the value at zero. If at most $m$ pairs change, subtract the $m$ largest nonnegative possible reductions $A_j-L_j$ from $\sum_j A_j$. The result lower-bounds every such command. In integer interval arithmetic use a lower endpoint for each zero-command value and its corresponding minimum. This is valid because every fixed support has a sum of independent lower endpoints, and choosing the best support only lowers that sum.

Two test differences suffice here for the 27-pair obstruction. The accompanying [witness](../verification/launch.json) records the positions, times and weights. The 28-pair upper witness uses only −250, 0 and +250 ms settings. Both impossibility tests allow arbitrary real commands within the cap when proving impossibility.

For the smallest cap, one set of weights left a gap. Partition the space according to the sign of $d_{22}$, the 22nd pair in the input file (zero-based index 21). Each closed half has its own two test differences, weights and allowed angular interval for that pair. Together they cover every possible schedule. At the lower cap the two branch lower bounds are 8.000537828924 and 8.000000003226 m, rounded down. At the upper cap there is an explicit schedule with verified range below 7.999999998 m. The minimum of a continuous function over the fixed compact command cube scaled by the cap is continuous in the cap. Strict margins at both ends imply the strict bracket on the infimum.

## Checking all space and all times

The proof uses an adaptive calculation. It never has to enumerate the continuum of possible peak and trough times. Start with 2 m spatial cells, a 0.125 s temporal mesh, and the positive half of the relative $y$ range by even symmetry. Interpolate each elevation multilinearly. At spatial steps $h_x,h_y$ and temporal step $h_t$, the sum of interpolation errors of two values is at most

$$
 E=\frac{2a}{4}\sum_j[(k_{xj}h_x)^2+(k_{yj}h_y)^2+(\omega_j h_t)^2].
$$

This follows from the linear interpolation error bound $\max |f''| h^2/8$ in each coordinate, since interpolation in the remaining coordinates is a contraction in the sup norm. The spatial corner weights of the two interpolants are identical. Their difference is a convex combination of differences at a **common** spatial corner and two temporal endpoints, with weights given by the two independent temporal interpolations.

At each node let the required upper limit be $B$. If a time pair might reach it, some common corner and endpoints have difference at least $B-E$ before numerical allowances. At each corner only endpoints at least that far from the corner maximum or minimum can participate. Mark both incident intervals of every such endpoint, if present. Take their union over all corners, halve every retained temporal interval and recurse in all four spatial children. Intervals can be noncontiguous. Any omitted pair is already excluded by the parent calculation. Keeping more pairs than needed costs time only.

The checker uses integer intervals for frequencies, phases and trigonometry, and compact dot products with scale $Q=10^{13}$. Each true factor has magnitude at most 1 and differs from the rounded factor by at most $2/Q$. A product therefore has error at most $4/Q+4/Q^2\le5/Q$. There are 96 products per elevation and two elevations. The checker subtracts that allowance from the admissible threshold before excluding a cell. If a cell survives the depth limit the proof fails.

## Check the claim

~~~sh
python3 -B verification/retiming.py
~~~

Compare the output to [the receipt](../verification/launch-receipt.json). The [checker](../verification/retiming.py) uses only the standard library and the independent integer primitives in [certify.py](../verification/certify.py). It rereads the decimal schedules and all lower-bound witnesses. It uses no optimizer, fitted output or numerical simulation. The finite witnesses came from a search for the most restrictive differences followed by a command optimization and additional tests at the largest residual peaks.

The decision to tighten the bounds was exploratory. The proof does not depend on random sampling or optimizer convergence. The result is specific to the stated command family, prescribed linear waves, absolute height reference, region and duration. No ocean intervention, protection from waves entering later, or nonlinear safety guarantee is implied.
