# One bit can select an action without settling the forecast

A pilot wave tank can be too imprecise to predict an extreme and still be informative enough to prevent one on a **repeat** of that launch. Here is a finite example with an exact decision boundary and a nonlinear counterexample to transfer.

The result is conditional on the [1,024 seas](phase-twins.md) with ten groups of phase signs, their fixed amplitudes, the specified linear dispersion law and an ideal controller for incident phases. All seas agree on every elevation measurement along the line $y=0$. The task is to keep the full temporal range strictly below 8 m everywhere on a 24 m square during a 36 s window. A range is the difference between the two most separated elevations at the same point. It can span more than one wave. Controlling it suffices to exclude any 8 m wave within the square and window.

[Question before search](decision-plan.md) · [Decimal commands](../verification/decision.json) · [Integer checker](../verification/decision.py) · [Verified bounds](../verification/decision-receipt.json)

![Two nearly equal pilot elevations can conceal opposite wave labels. Both admit the same command.](figures/decision.png)

## The result in numbers

At a maximum shift of 260 ms, no single command works for the whole catalogue. One binary choice does. In a first launch, measure the elevation at $(−96,60)$ m, 31 seconds before the nominal focus. If the reported elevation is at most −2.725 m choose schedule B. Otherwise choose A. Prepare the **second** launch with the same hidden signs and add the chosen timing shifts to its 48 incident mode pairs. Each command shifts both directions of a pair equally.

| Timing cap | Information available before the second launch | Inner range, all relevant seas |
|---|---|---:|
| 260 ms | Only the original line, any fixed schedule | At least 8.000228941 m in some sea |
| 260 ms | One pilot reading, error at most 39 cm, two choices | At most **7.98479368 m** |
| 250 ms | One different reading, error at most 5 cm, three choices | At most **7.94812623 m** |
| 260 ms | All 48 signs independent, even if known to the operator | At least **13.75312087 m** in a particular sea |

The first two rows give an exact message-size result for this deterministic task. Zero bits fail and a binary message suffices. This counts the message selecting a stored launch program. It is not the bit precision of the digitizer, the description length of the schedules or an estimate of entropy in real water.

At 250 ms, use $(−96,66)$ m at −36 s. Choose D up to 1.475 m, C from there to 2.296 m and B above that. Both neighboring choices work exactly at either cut. The lower bound at 260 ms also rules out a single schedule at 250 ms. Among the **saved** 250 ms programs, all three are needed. Word 0 needs C, word 24 needs D and word 517 needs B. The other two choices in each case already reach at least 8.187 m on the grid. A different pair of programs has not been ruled out. The switch to 260 ms came after exploring the smaller budget. No continuous optimization over all possible caps was attempted.

**A pilot is essential to the interpretation.** The numerical propagation starts at −75 s. An observation at −31 s cannot be used to change the launch at −75 s in the same run. Both rules assume an independently reproducible input and the ability to pre-program the next realization. Neither demonstrates a way to change the ocean.

## Why the reading cannot reliably predict the unmodified sea

Two of the grouped assignments give the following results without intervention. A word is a zero-based integer. Bit $j$ swaps the phases in each pair whose zero-based index has remainder $j$ upon division by 10.

| Word | True pilot elevation | Largest sampled target wave |
|---|---:|---:|
| 0 | −2.33109641 to −2.33109640 m | 9.812873 to 9.812894 m |
| 778 | −2.33938014 to −2.33938013 m | 4.869035 to 4.869055 m |

An elevation of −2.335 m is within **5 mm** of each. On the original line they agree identically. A deterministic classifier receiving those observations must miss one label for some permitted error. The task of choosing A or B is different. Both seas admit A for the shared measurement. This is also a counterexample for the range criterion itself. The entire unmodified square in word 778 has range below 5.777 m while word 0 has a sampled wave above 9.8 m. The ambiguity is not created by switching between definitions of a wave.

## Why a common schedule is impossible

Let $R_w(d)$ denote the full protected range under schedule $d$ in word $w$. Let $D_w(x,y,t,u;d)$ be the elevation at time $t$ minus that at $u$ at the same position. All positions in this paragraph are **relative** to the center $(0,72)$ m. Consider

$$
 0.53671712\,D_{517}(12,4,-10.25,-14.75;d)
 +0.46328288\,D_{24}(0,8,-0.75,-5.5;d).
$$

Each position and time is in the allowed region. This weighted average is at most $\max(R_{517}(d),R_{24}(d))$. In each mode the sum is $A_j\cos(\omega_j d_j)+B_j\sin(\omega_j d_j)$. Minimize these 48 contributions separately over the timing box, using the sinusoid bound from [the single-sea calculation](launch-limits.md). Their sum is at least 8.000228941 m at 260 ms. This excludes **every** possible common command in the timing box for this stronger range task. A range above threshold alone cannot prove an unavoidable crossing-defined wave.

For the last row of the main table use the single 48-sign assignment in the [witness](../verification/decision.json) and the difference at the center from time 0 to time 4.875 s. The same minimization gives the 13.75312087 m obstruction. This assignment is allowed by the independent-sign model but need not obey the ten-group rule. More information cannot compensate for the actuator limit there.

## Why the conditional schedules do work

For each word compute an interval for the exact pilot level and expand it by the allowed measurement error on both sides. Check every schedule whose closed decision region intersects that interval. This gives 1,136 word–schedule checks at 260 ms and 1,076 at 250 ms. For example, 112 words can reach both A and B at 260 ms. Either schedule must work there.

The [search](../scripts/action_search.py) starts by splitting on the lowest bit. It repeatedly adds locations and pairs of times with high residual range as constraints. After finding candidate schedules it asks which worlds actually need one specific choice. Worlds where both choices work do not have to be identified. This permits an ordinary threshold on one observation to replace a full phase inversion. The search is exploratory, may return different decimal commands across optimizers and supplies no proof. The authoritative inputs are the saved decimals.

The [separate check](../verification/decision.py) performs these steps.

1. Build intervals for the prescribed phases and frequencies using the same integer primitives as [the original proof](../verification/certify.py). For a pair whose bit is one the transverse factor becomes the cosine at $y+144$ in relative coordinates. A zero bit uses $y$. No positive-half symmetry is assumed for this square.
2. Reconstruct all signs on a 13 by 13 spatial grid with 2 m spacing, at 289 times with 0.125 s spacing. Each mode is a sum of two products of factors of magnitude at most one. Quantizing each factor with absolute error at most $2/10^8$ gives product error at most $5/10^8$. Integer addition over disjoint groups reconstructs every signed combination. The checker verifies $192(10^8+2)^2<2^{63}$ before using signed 64-bit arrays. A range uses two elevations and 96 products per elevation.
3. For each reachable combination, add the rounding errors and the [interpolation allowance](phase-twins.md) of at most 0.05171847 m. The weights for the two interpolated times share the same spatial corner. This is why differences between different spatial points are unnecessary. The largest checked grid ranges including rounding are at most 7.93307522 and 7.89640777 m respectively.
4. Check the crossing signs and wave heights in the two ambiguous examples. The checker also reports conservative additional independent timing error allowances of 853 and 2,911 microseconds respectively. These are model-only allowances beyond the nominal cap. They do not include model error, a failed pilot or errors in reproducing the incoming field.

## Check the numbers

~~~sh
python -B verification/decision.py
python -m scripts.action_search proposed.json --cap 0.26
~~~

The first command needs NumPy and recomputes the certificate from the modes and decimal commands alone. Compare it to the [receipt](../verification/decision-receipt.json). The second is an optional new numerical search for the binary rule. Its suggested threshold may have extra digits. Use −2.725 m for the published check.

The separate [nonlinear replay](policy-stress.md) asks about a different law of propagation. Even the first focused example can break the transfer. The 96-grid pilot for word 0 gives about −2.482 m. Adding an allowed −0.30 m shifts the decision to B. In the simulation that schedule gives a sampled inner range of 8.326 m and a complete wave of 8.218 m somewhere in the square. This observation rules out universal transfer of the 39 cm result to the tested cubic dynamics.

The mechanism matters. The lowest allowed linear report in word 0 is about −2.721096 m, still above the cut. The linear rule **never** needed to protect word 0 with B. In fact, at (−4,72) m between −0.75 and −5.625 s, B already gives a difference exceeding 8.58114 m in the linear model. Retaining A in the 96-grid cubic replay gives a sampled range of 7.702442 m. A shift in the pilot can therefore expose an unsafe schedule by itself. This example does not establish a failure of the original eligible action under new dynamics.
