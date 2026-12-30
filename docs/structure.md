# A failure that needs three worlds

Three different drives can make a structure resonate. Each pair admits a common setting that avoids resonance. **No setting works for all three.** A search that only asks for two inconvenient examples cannot find this obstruction.

This example is independent of the wave simulator. It tests whether the [same design method](planner.md) works on a continuous family of forced oscillators. It is a normalized steady-state thought experiment. It omits switching costs, transients, fatigue, nonlinear response and any real facility. The settings are chosen before a repeat of the drive.

[Study plan](structure-plan.md) · [Three-frequency CSV](../examples/resonance.csv) · [Continuous enclosure](../verification/structure.py) · [Physical witness](../verification/resonance.py) · [Transfer calculation](../scripts/transfer.py)

## Model and observation

In units with mass one, the displacement $x$ satisfies

$$
x''+2\zeta w x'+w^2 x=F\cos(\nu t+\phi).
$$

Here $w$ is the natural angular frequency chosen by the operator, $\nu$ is the forcing angular frequency, $\zeta$ is the damping ratio, $F$ is the force amplitude and $\phi$ is the phase. Substitute a complex exponential at the drive frequency to obtain the steady displacement amplitude

$$
L(w)=\frac{F}{\sqrt{(w^2-\nu^2)^2+(2\zeta w\nu)^2}}.
$$

Loss must stay strictly below one. Choose Low, Mid or High, corresponding to $w=1,2,3$. Each instrument samples the external force, with at most 0.25 additional absolute error. A tick is $\pi/6$ time units. The prices are illustrative.

| Instrument | Tick | Cost |
|---|---:|---:|
| Start | 0 | 1 |
| Early | 2 | 3 |
| Middle | 3 | 2 |
| Late | 6 | 1 |

First take $F=1$, $\zeta=0.02$, $\phi=0$ and $\nu$ one of 1, 2 or 3. At resonance the three displacements are 25, 6.25 and about 2.778. All the off-resonant displacements are below 0.334. With no measurement there is one minimal three-way conflict and no pairwise conflict. Middle lets us choose Mid when the drive is 1 or 3, even though it cannot tell those two apart. Earlier than tick 3 we can use Early instead. At tick 6 Late is cheaper.

## Cover an entire continuum

Now let $0.75\le\nu\le3.25$, $0.9\le F\le1.1$ and $0.015\le\zeta\le0.025$. Consider known zero phase and uncertain phase $|\phi|\le\pi/8$. Partition frequency into 100 consecutive closed bands of width 0.025. For the force at each observation, evaluate the cosine at both ends of the possible phase interval and at every enclosed multiple of $\pi$. Bound the amplitude product with outward rounding. For displacement, bound the two squared terms separately before taking the square root and reciprocal. The [reader](../verification/structure.py) uses rational input endpoints and integer enclosures for trigonometric functions. It never needs to assume a random test grid includes the true extremes.

This relaxes dependence among frequency, amplitude, damping and phase. A successful result for all points of the larger rectangular boxes covers every physical case within the stated intervals. An impossible box test requires a physical witness before one can claim impossibility for the oscillator.

These are **optima for the first rectangular tables**. The continuous zero-phase model itself permits a cheaper design, shown below.

| Table, error 0.25 | Cheapest panel by tick 6 | Cheapest by tick 3 | By tick 6 with one known outage |
|---|---|---|---|
| Three exact frequencies | Late, cost 1 | Middle, cost 2 | Middle and Late, cost 3 |
| Continuous, zero phase | Late, cost 1 | Early, cost 3 | Early and Late, cost 4 |
| Continuous, uncertain phase | Late, cost 1 | Impossible | Impossible |

For uncertain phase, the minimum separation permits an added error strictly less than 0.340174 on Late in the **rounded table**. The solver considers 9,660 minimal conflicts of size three and no smaller ones. The margin belongs to this outer approximation.

## An apparent conflict disappears

In the first 100-band zero-phase table, a report of −0.570912 on Middle can be shared by bands 82, 38 and 17. They collectively deny every action in the upper-bound check. A reviewer pointed out that some combinations of sensor values and extreme displacements in these boxes are physically incompatible. The same force amplitude affects both.

The [refinement experiment](refinement-decision-plan.md) retained the original range of physics. It gave the algorithm only the candidate Middle sensor and the three settings. At each conflict the algorithm simulated subdivisions of its implicated cells and kept the most useful split. It divided one frequency range and seven amplitude ranges. After **eight splits**, 108 closed cells covered the entire parameter domain. The [independent partition check](../verification/continuum.py) recovered a gap of **0.012177** between the two dangerous report sets after the full noise allowance. A cut at −0.5754025 separates them.

A short analytical proof confirms this improvement without any search. Write $m=F\cos(\nu\pi/2)$ for the true Middle force, at zero phase.

- If High is unsafe, its amplitude is at least one. Hence $|9-\nu^2|\le F\le 1.1$, so $\nu>2.81$. On the allowed frequency interval this gives $m\ge -1.1\sin(0.19\pi/2)>-0.324$.
- If Mid is unsafe, $|4-\nu^2|\le F$. When $F\le0.95$, $|\nu-2|<0.254$ and $m\le-0.9\cos(0.254\pi/2)<-0.829$. When $F>0.95$, $|\nu-2|<0.30$ and $m\le-0.95\cos(0.30\pi/2)<-0.846$.

The [checked bounds](../verification/continuum-receipt.json) allow an alternative rule. Choose High for measured force below −0.576 and Mid otherwise. Even with ±0.25 error, a dangerous High cannot lie below the cut, and a dangerous Mid cannot lie above it or at it. Middle by tick 3 costs **2**. Middle and Late by tick 6 tolerate one outage for **3**. The three exact drives agree at Start, so the sole cheaper early reading fails. With an outage, a total cost below 3 could leave only Start or no measurement. Both improvements are therefore optimal for these physical parameters and the offered menu.

The cheaper solution relies on the zero-phase assumption. On the 1,000 phase-varying challenges below, the refined panel at tick 3 passes 985 cases, **fails three** and abstains 12 times. The measured lower loss exceeds its forecast upper bound in 31 cases. These counts use the minimax decision on the refined table. The separate −0.576 threshold has its own analytical check. Waiting for Late is valuable when start phase is unknown.

~~~sh
python -m scripts.refine --out refined.json
python3 -B verification/continuum.py refined.json
leviathan example early.csv --scenario refined
leviathan example trials.csv --scenario trials
leviathan decide early.csv --limit 1 --error 0.25 --by 3 --test trials.csv
~~~

## An actual triple defeats the earlier samples

With damping ratio 0.015, the following drives are all in the continuous family. The phase column gives the fraction of a half-turn, so 0.125 means $\pi/8$. The response column is a lower bound at the setting shown.

| Drive frequency | Force amplitude | Phase / π | Blocked setting | Displacement at least |
|---:|---:|---:|---|---:|
| 1.44 | 1.1 | 0.125 | Low | 1.023761 |
| 1.80 | 0.9 | 0.060 | Mid | 1.172431 |
| 2.88 | 0.9 | −0.125 | High | 1.197282 |

Every drive permits **the same observed triple** of 0.90, −0.575, −0.73 at Start, Early and Middle, respectively. All the off-diagonal responses are strictly below one. The [integer witness](../verification/resonance-receipt.json) checks each separate exposure, without using the 100-band relaxation. There is no solution using the first three offered measurements, even with a nonlinear decision rule. If one arbitrary reading can disappear, losing Late is enough. Other proposed observation times require separate analysis.

## Transfer to unfamiliar drives

We froze each input description, used the cheapest panel and challenged it with the same 1,000 synthetic drives. Seed 28137 fixes independent uniform draws over the specified frequency, force, damping and phase ranges. Add uniform errors up to 0.24999 in magnitude at each of the four times, then round reports to six places. Losses are double-precision evaluations padded by a millionth before rounding. These sampled results are diagnostics. The continuum claim relies on the separate interval proof.

| Design | Acted | Outside the table | At or above limit | Measured lower loss above predicted upper |
|---|---:|---:|---:|---:|
| Three frequencies | 479 | 521 | 0 | **166** |
| Continuous, zero phase | 1,000 | 0 | 0 | **19** |
| Continuous, uncertain phase | 1,000 | 0 | 0 | **0** |

The first model misses more than half the measurements. The second appears perfect if we check only the operational limit. Its promise about response magnitude is wrong on at least 19 drives. In the last row, even the highest measured upper loss, 0.701729, stays below the promised 0.858560 for its reading. This is why the laboratory checks the claimed bound as well as the chosen action.

In **Decide**, switch between the three structural models and choose **Test 1,000 drives**. The same files can be generated locally.

~~~sh
leviathan example small.csv --scenario resonance
leviathan example broad.csv --scenario bands
leviathan example uncertain.csv --scenario drift
leviathan example fresh.csv --scenario trials
leviathan decide uncertain.csv --limit 1 --error 0.25 --by 6 --test fresh.csv --out result.json
python3 -B verification/panel.py uncertain.csv result.json --test fresh.csv
python3 -B verification/resonance.py
~~~

The [field trial](panel-trial.md) shows why these outcomes do not transfer automatically to historical data with unknown support.
