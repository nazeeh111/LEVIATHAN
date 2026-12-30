# A sign at startup

**A single measurement 75 seconds before focus is enough to select an intervention in this experiment.** The observation need only report which side of zero the surface is on. Elevation error as large as 55 cm is allowed. Meanwhile, even a reading accurate to a millimetre can leave the untreated event undecidable.

This statement concerns a repeatable, prepared wave field in a mathematical tank. It depends on the [1,024 grouped seas](phase-twins.md), two specific [stored phase programs](decisions.md), a fixed spatial reference height of 4 m, and linear propagation on the controlled launch. There is no guarantee of warning or protection in nature.

[Question and selection](startup-plan.md) · [Probe search](../leviathan/pilot_search.py) · [Integer check](../verification/sign.py) · [Bounds](../verification/sign-receipt.json) · [Cubic test](policy-stress.md)

## The experiment

1. At the start of the pilot, measure elevation at $(336,408)$ m, using the coordinate system of the [original construction](phase-twins.md). The target lies at $(0,72)$ m. The pilot starts at $t=-75$ seconds. The protected interval starts at $-18$ seconds.
2. If the reading is positive, choose A. If negative, choose B. Either works at zero. Configure the program **before a repeat launch**, using the same incident phases. Every pair of directions shares one delay of at most 260 ms in magnitude.
3. Inspect every point in a 24 m square around the target throughout the protected 36 seconds. At every position the largest elevation minus the smallest stays at most **7.984794 m**. This full range bounds the height of every complete wave inside the window.

The observation is made at initialization, when the compared propagation laws start from the same field. That removes one source of model mismatch. A change in the evolution of the controlled launch can still defeat the result. The measurement is taken 57 s before the beginning of the window, but the actual decision concerns a later repeat. A field observer cannot go back and replace an incident wave.

## What a forecast would miss

| Untreated world | True elevation at startup | Consequence without a command |
|---|---:|---|
| 0 | 0.631103 to 0.631104 m | A complete sampled wave at the target exceeds 9.812873 m |
| 30 | 0.629116 to 0.629117 m | The continuous temporal range everywhere in the square is at most 6.268598 m |

The same measured report, 0.630110 m, differs from either level by at most 1 mm. Every elevation sample on the original line is identical. A deterministic classifier given these measurements must be wrong in some admissible case. Yet A works in both. The two tasks need different information.

A still closer ambiguity concerns the **range** itself. Worlds 532 and 271 can both report −0.110058 m to within 39 micrometres. Their untreated range intervals are [8.249124, 8.300863] and [5.946081, 5.997819] m. This is a different witness. The first of these states has a sampled complete wave at the target of only 7.095 m. A large range need not be a single large wave.

## Why the bit is sufficient and necessary

For each world, enclose the true startup elevation. Expand the interval by 550,000 micrometres on both sides. If it touches the positive half-line including zero, check the upper bound for A. If it touches the negative half-line including zero, check B. The [integer calculation](../verification/menus.py) bounds the whole square over continuous time for all four stored commands. It uses the [common spatial corner interpolation argument](decisions.md#why-the-conditional-schedules-do-work). There are 1,438 required checks, implying 414 worlds where both actions can be selected. Every one passes.

A common command with the same cap, even one outside the two stored programs, is impossible by the [weighted difference lower bound](decisions.md#why-a-common-schedule-is-impossible). All worlds share the original line data. A one-bit message is therefore optimal for this deterministic guaranteed-range task, when the sensor position and programs are already agreed. This counts neither the analog apparatus nor its calibration.

The following two rows nearly determine how much error the probe can tolerate.

| World | True elevation (m) | Forbidden program | Range lower bound (m) |
|---|---:|---|---:|
| 16 | 0.559814 to 0.559815 | B | 8.609561 |
| 1 | −0.583704 to −0.583703 | A | 8.036898 |

With 0.559816 m error, world 16 can report a negative reading. The simple zero-cut rule then fails. An adjusted cut at **−0.011944 m** tolerates 0.571750 m across 1,459 reachable combinations. At 0.5717595 m the two rows above can produce the same report, so **no rule using this probe and these two programs** can guarantee the objective. A different pair of commands is outside this last bound.

The interactive [designer](planner.md) can use the **full** reported value. Its open error radius of 0.5717585 m is for the outward-rounded table, and its choice among several acceptable actions minimizes the worst upper bound. This explains the slight differences from the sign-only calculation.

## Beyond a finite list of exact inputs

The sign calculation also permits an infinite class of disturbances. Suppose all of the following hold simultaneously.

- The sensor has absolute error at most 0.50 m. Its two position coordinates are each accurate to 3 cm. Its clock is accurate to 3 ms. The nominal linear field and the pilot deviation bound must hold at the actual point and time, including any part of that tolerance before initialization. Otherwise restrict the timing error to the available side.
- A departure from the nominal field changes the pilot elevation by at most 5 mm and the controlled repeat by at most 5 mm uniformly throughout the protected region. For linear evolution one sufficient construction is any family of additional waves whose absolute amplitudes sum to at most 5 mm. The reference stays fixed. The bound concerns total deviation, including any response not captured by superposition.
- Each commanded delay has up to 0.25 ms of additional independent timing error. This is a tolerance **beyond** the cap on programmed values.

Write $L_x,L_y,L_t$ for upper bounds on the absolute spatial and temporal derivatives obtained by summing twice each single-direction amplitude times the relevant absolute wavenumber or frequency. They are 0.50383316, 0.28498063 and 8.90761973 in metres per metre or metres per second, rounded up. The mean value theorem bounds the effective pilot error by

$$
0.50+0.03(L_x+L_y)+0.003L_t+0.005 \le 0.55538728\ \mathrm{m}.
$$

Rounding the effective allowance up to 555,388 micrometres, the checker considers 1,441 candidate combinations and obtains the same nominal upper range. This rounding adds a conservative check for world 7. Independent delay errors contribute at most $0.00025 L_t$ to a single elevation by applying the derivative bound separately to each pair. The range uses two elevations. The total is at most

$$
7.984794 + 2(0.005 + 0.00025 L_t) \le 7.99924781\ \mathrm{m}.
$$

This is a small margin. The two independently simulated cubic fields need not obey the 5 mm condition. A general uncertainty in the hidden signs, spectrum or evolution law is not covered by that argument.

## How the sensor was found

The [six candidate probes](decision-design-plan.md) first exposed the cost of model mismatch. Each supplies one sample. Allow any pilot reading between its linear, 64-grid and 96-grid values, enlarged by the instrument error. Keep the controlled response linear.

| Program menu and error | Linear pilot | Pilot interval over three laws | With one sensor lost under three laws |
|---|---|---|---|
| A and B, 39 cm | Y60 at −31 s | Impossible for these six | Impossible |
| B, C and D, 5 cm | Y42 at −45 s | Y42 and Y126 at −45 s | Add Y66 at −36 s |

Coordinates are offsets in metres on the $x=-96$ m transect. The three-program solution for the exact pilot finishes nine seconds earlier than the [first three-command design](decisions.md). It uses a general interval decision rule. Program menus and noise budgets differ across the two rows.

The [next search](pilot-search-plan.md) examined all 25 offsets and 46 integer sampling times on that transect. Among 1,150 locations and times, only two single linear readings resolved the binary task with a 39 cm allowance. With changed pilots even **the full history** failed. This cannot be dismissed as mixing incompatible models in independent interval boxes. In the single 96-grid evolution, entire histories of worlds 0 and 1 differ by at most 0.766040 m over those 1,150 readings. The componentwise midpoint is therefore possible with 39 cm error. The linear controlled response in world 0 rules out B. World 1 rules out A. In contrast, for the 5 cm three-command task even the wider interval model has a single successful reading at Y54 at −40 s. These are numerical pilot comparisons using a fixed linear response table.

### Pair design across the transect

For each menu, maximize the tolerable open radius over pairs of samples at distinct offsets. With one lost instrument, the smaller individual margin decides the pair. These radii are in metres. They are floating-point results for the menu of bounded actions, using unrounded simulated readings.

| Menu and pilot | Best pair | Best pair allowing either loss |
|---|---:|---:|
| A and B, linear | 0.395128 | 0.392456 |
| A and B, three-law intervals | 0.368777 | 0.330880 |
| B, C and D, linear | 0.395128 | 0.101692 |
| B, C and D, three-law intervals | 0.335762 | 0.030083 |

With B, C and D, Y24 and Y108 at startup already work at 5 cm. The [outward linear recheck](../verification/secondary.py) and the widened numerical intervals give a conservative 0.0512285 m open radius for their two-sample decision. Neither sensor is sufficient on its own. For the corresponding three-law single-probe solution Y54 at −40 s, the rechecked radius is 0.053765 m. For A and B the linear Y54 sample at −31 s retains 0.392456 m. None of these tests allows any other observation from nonlinear propagation.

### A probe beyond the transect

Finally, [the search](../verification/pilot-search.json) examined 74,112 initialization positions at 3 m spacing, covering one period in $x$ and half a period including endpoints in $y$. It maximized the smallest gap among conflicting worlds. For A and B, 99 positions passed the full-value measurement test at 39 cm, with a 10 micrometre numerical guard. At 55 cm, 13 positions passed with unrestricted use of the value. Only the chosen position passed the stricter test of assigning A to the positive sign and B to the negative sign at that allowance. Only the chosen point is used in the analytical certificate. This is an exploratory design search, with no claim that the optimum over continuous coordinates has been found.

When the six-probe A/B design fails under pilot uncertainty at 39 cm, the [designer](planner.md#find-what-would-make-a-failed-design-work) finds a testable requirement. With the same six choices, deadline and no outages, the largest certifiable additional error on the millionth-of-a-metre input grid is 0.319898 m. The next millionth prevents a guarantee under those outer bounds. This calculation optimizes on the six columns in the CSV. The wider 1,150-sample study above has a different menu.

![Candidate positions and a magnified grid of the thirteen sites. Only one works with a fixed sign rule.](figures/probe-atlas.png)

### Move the instrument

In **Decide**, choose **Move the sensor**. Toggle the full reading and the sign rule. At (333,402) m the full reading passes at 55 cm while the sign fails. The map recomputes the two forced action sets and the minimum separation from the actual plane waves. Other map positions are numerical proposals. Selecting **Open in designer** exports the measurement intervals into the full-value solver. The proposal table is widened by an extra micrometre beyond floating-point rounding. That allowance is an engineering precaution, not an integer proof.

For an independent interval table, use the [coordinate reader](../verification/site_table.py). It accepts integer positions throughout the periodic square. This example generates the neighbouring candidate, screens it and checks the least-cost full-reading design.

~~~sh
python -B verification/site_table.py 333 402 --out near.csv
leviathan decide near.csv --limit 8 --error 0.55 --out near-plan.json
python3 -B verification/panel.py near.csv near-plan.json
~~~

## Recompute

~~~sh
python -B verification/menus.py --out new-menu.json
python -B verification/sign.py
leviathan example sign.csv --scenario sign
leviathan decide sign.csv --limit 8 --error 0.55 --read Start=0.630110 --out sign-plan.json
python3 -B verification/panel.py sign.csv sign-plan.json
~~~

The first calculation uses NumPy. Compare the new menu with the [shipped one](../verification/menus.json), which the next calculation reads. The last checker uses only the standard library. For the expensive pilot search and the nonlinear challenge see [reproduction](reproduce.md).
