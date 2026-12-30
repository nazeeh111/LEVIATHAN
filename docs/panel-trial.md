# A decision guarantee can fail in the next season

A decision table built from earlier measurements can separate its own histories while missing the cases encountered later. We tested this failure on the Irish [AMETS](amets.md) records. A simple persistence threshold did better than the selected decision table at both berths. Many later reports also fell outside every training interval.

[Plan](field-decisions-plan.md) · [Analysis](../leviathan/paneltrial.py) · [All counts](../verification/panel-study.json) · [Source register](data.md)

## Fixed comparison

The target is reported significant wave height around one hour after issue. A normal decision is an error if the target is at least 4 m. A precaution is an error if it is at most 3 m. Either label is acceptable strictly between the two. These are illustrative losses, unrelated to any actual operator's risk tolerance.

For each berth use January and February 2022 to make a table with one row per eligible scored issue. Each sensor reading is rounded to a millimetre and expanded by 5 cm on either side. The candidate readings are latest local height, the three-report local mean, the latest partner height at issue, and the latest partner height five minutes later. Their costs are 1, 1, 2 and 3. The five-minute measurement uses part of the forecast interval. We assume availability at archive timestamps.

Apply the [design algorithm](planner.md) before building March through August reports. If design is impossible, test all four together as a declared fallback. For each later report, take all compatible training rows. Prefer normal when both actions are available. Abstain when no row fits or no action satisfies all fitting rows. Persistence uses a 3.5 m threshold on the latest local report. Compare at the same issued times. Selection and testing periods are disjoint, though these data had already been used by the broader project.

## What happened

Berth A had 2,266 training issues with local histories, 2,253 with both partner histories and 2,244 scorable cases. The three-report mean alone separated all conflicting training histories. B had 2,371, 2,257 and 2,253, respectively. Even all four readings at B admitted at least one common report for a high and a low training world.

| Later issue population | A | B |
|---|---:|---:|
| Eligible local histories | 7,398 | 8,272 |
| Both remote histories available | 7,372 | 7,248 |
| Missing outcome among those histories | 84 | 16 |
| Scored, all eligible | 7,288 | 7,232 |
| High / low among scored | 815 / 5,422 | 537 / 5,951 |
| Chosen design or fallback issued | 5,168 | 1,480 |
| Outside the historical intervals | 2,120 | 5,752 |
| High cases lost to abstention | 0 | 362 |

These counts differ from [the forecast study](amets.md) because this comparison requires **both** remote histories, even for a local rule. It cannot estimate service availability for an operator who never receives remote reports.

| Berth and rule | Issued | Missed high | Unneeded precaution | Weeks with violations / weeks issuing |
|---|---:|---:|---:|---:|
| A · mean | 5,168 | 9 | 5 | 9 / 26 |
| A · persistence, matched | 5,168 | 4 | 5 | 6 / 26 |
| B · four-reading fallback | 1,480 | 12 | 0 | 4 / 26 |
| B · persistence, matched | 1,480 | 2 | 0 | 2 / 26 |
| A · persistence, all | 7,288 | 4 | 5 | 6 / 27 |
| B · persistence, all | 7,232 | 5 | 1 | 5 / 27 |

The week count uses disjoint seven-day blocks starting March 1, including a final partial block. Shared weather and histories make the issues dependent. The assignment of loss is hypothetical and does not measure whether a precaution worked. The large outside fraction is part of the result. Adding more dimensions can shrink the region covered by a finite archive.

The first design search hit a computational limit before producing an answer. For binary choices all minimal nonsingleton conflicts are pairs across two groups. The implementation now checks the full bipartite comparison for every supported row count. The final analysis kept all eligible training rows.

## What to do with a negative result

Historical windows are examples of possible worlds. They do not bound the next storm. A useful next test needs independent seasons, measured arrival times and physical uncertainty sets or externally validated prediction intervals. Count decisions where the chosen action is wrong, cases where the tool abstains and measurements that fall outside the proposed model. An apparent gain conditional on a small set of covered cases cannot establish useful coverage.

~~~sh
leviathan fetch amets --raw work/raw
python -m leviathan.paneltrial --raw work/raw --out panel.json
~~~

See [reproduction](reproduce.md) for the environment and the remaining experiments.
