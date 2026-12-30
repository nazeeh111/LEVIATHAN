# Does the decision survive nonlinear propagation?

**A change in the measurement is enough to break the original intervention rule.** Measuring at the start of a repeated experiment removes that particular discrepancy. All 117 selected startup combinations stayed below the inner range threshold on the sampled cubic grid. Nine still had a complete wave of at least 8 m in a wider survey.

The two challenges used different selection rules and share 43 runs. Their counts are not a head-to-head estimate of relative safety. Both studies are adversarial numerical checks of claims initially made for a linear model. Neither establishes a continuous nonlinear bound or an ocean intervention.

[First plan](policy-stress-plan.md) · [Startup plan](startup-plan.md) · [Paired follow-up](spillover-plan.md) · [Original outputs](../verification/policy.json) · [Startup outputs](../verification/startup.json) · [Matched fields](../verification/survey.json)

## First separate the two launches

In the first launch, measure a pilot level and allow the stated bounded error. The controller selects a stored program before the second launch. Each pair of incident wave directions receives a common phase delay. For the transfer test alone, evolve the free surface through third order from −75 s with a 0.125 s step. Inspect −18 to +18 s. On the inner square, take the largest **same-point range** among 169 positions at 2 m spacing. On a wider 25 by 25 survey at 24 m spacing, check the largest **complete wave** between successive upward crossings at each position.

The [original rules](decisions.md) associate a closed interval of possible measurements with one or more commands. A change in one nominal reading can introduce an extra command at the error boundary without changing the action at zero measurement error. The numbers below count worlds out of 1,024.

| Program cap | Pilot grid | Largest change in pilot (m) | Nominal action changed | Allowed set changed | Gained an option | Multiple options |
|---|---|---:|---:|---:|---:|---:|
| 260 ms | 64 | 0.439 | 9 | 26 | 12 | 110 |
| 260 ms | 96 | 0.865 | 15 | 35 | 17 | 111 |
| 250 ms | 64 | 0.356 | 50 | 77 | 40 | 41 |
| 250 ms | 96 | 0.562 | 60 | 106 | 59 | 42 |

The 260 ms rule allows 39 cm reading error and uses Y60 at −31 s. The 250 ms rule allows 5 cm and uses Y66 at −36 s. The rest of this study holds the 260 ms commands A and B fixed. No new optimization was performed on cubic outcomes.

## The failed case

The original pilot in the focused world 0 measures −2.331096 m under linear evolution. Even subtracting the full allowed error leaves it above the −2.725 m cut. The finer cubic pilot measures −2.481552 m. An error of −0.30 m now selects B. This already fails in the linear model, where the protected range under B is at least 8.581144 m. The linear proof excluded that measurement and never promised this combination would work.

| World 0 | Grid | Inner range (m) | Tallest inner wave (m) | Tallest wider wave (m) |
|---|---|---:|---:|---:|
| A | 96 | 7.7024 | 7.7024 | 7.8205 |
| A | 144 | 7.7061 | 7.7061 | 7.8073 |
| B | 96 | 8.3260 | 8.2180 | 8.3341 |
| B | 144 | 8.3342 | 8.2342 | 8.3391 |

The combined rule fails on both resolutions. The matched A result shows why attributing this failure to a deterioration under the original eligible action would be misleading.

The [selection code](../leviathan/policy.py) takes the named examples, 27 near-threshold centre waves and the largest eligible linear grid ranges under both pilot calculations. Removing duplicates leaves 38 words and 52 combinations, including 14 words admitting both commands. One of the 52 rows exceeded the sampled inner threshold and three exceeded the wider wave threshold. The four largest inner ranges received 144-grid checks.

## The one-sign challenge

At initialization the pilot uses the specified initial surface, before the two models evolve differently. The [new rule](startup.md) measures at (336,408) m and takes the sign with 55 cm error. It admits 1,438 combinations of world and action. The [selection](../leviathan/startup.py) includes every eligible command with linear upper bound at least 7 m, all eligible actions for the earlier selected worlds, four ambiguity witnesses, the limiting cases and a fixed set of 16 extra words.

There were 93 distinct words and 117 eligible actions in the stress sample. We reused 43 identical replays and evaluated 74 additional ones. **1,321 eligible combinations were not checked under nonlinear evolution.** The largest observed inner range at 96 points per side was 7.837367 m. That value does not bound untested cases or points between samples.

| Selected for further checking | 96 inner range | 144 inner range | 144 wider wave |
|---|---:|---:|---:|
| 40 A | 7.8374 | 7.7898 | 7.8709 |
| 8 A | 7.7740 | 7.7693 | 7.9715 |
| 32 A | 7.7611 | 7.7202 | 7.8731 |
| 0 A | 7.7024 | 7.7061 | 7.8073 |
| 176 B | 6.5655 | 6.5231 | 9.0936 |
| 184 B | 6.7435 | 6.6803 | 8.5374 |

Values are in metres. Rows 176 B and 184 B were included for the two largest wider waves. The finer survey retained both exceedances. The other four were the highest sampled inner ranges.

## Did the intervention create a hazard elsewhere?

The [paired survey](../leviathan/spillover.py) compares identical observation points before and after a command. The geography extends from −288 to +288 m along each axis. Each grid cell stores the maximum complete wave height at that point during the 36 s window. For every pair, count the points newly at or above 8 m, those still at or above it, and those that fell below.

In world 0 the untreated wave reaches the threshold at eleven surveyed points. A brings all eleven below. B leaves three above. No newly exceeding point is found in either of these two comparisons. This conclusion is local to those two cases and the sampled survey.

In contrast, cases 152 B, 176 B, 271 B, 399 B and 778 A introduced new exceedances. A lower global maximum does not necessarily imply that every location improved. In 399 B, one location crossed the threshold from below even as the number of exceeding points fell from five to four. Replaying both commands for the five affected worlds found another adverse choice, 399 A. The [revised design](secondary-risk.md) uses those six exclusions to test the cost of requiring a wider safeguard.

Open **Control → Compare matched launches** to inspect each pair. The color scale stays fixed at one-metre intervals, and the count threshold can be adjusted independently. A crossing at a new point does not identify the path of a particular crest. Selection was conditional on wider observed exceedances, with named controls and two refinements. The sample cannot estimate the fraction of hazards moved or avoided in all worlds.

[Reproduce the replays](reproduce.md#supplemental-experiments) · [Compare the earlier focused commands](launch-stress.md)
