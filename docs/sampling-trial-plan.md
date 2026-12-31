# Which four missing readings should we recover?

This plan precedes opening the elevation values in two [Sofar Spotter example files](https://github.com/sofarocean/spotter-sd-parser/tree/aac3c476a2e2a99360a385fe6d257baefab160bc/example_data). We inspected file names, sizes, expected cadence and column headers. The simulator example had already informed the turning-point and bisection rules. Three further Datawell records were used for other tasks in the earlier project and are separate sensitivity checks. This record has no independent external timestamp.

## Endpoint

A continuous measurement may be expensive to retrieve. Given one out of every four archived readings plus the full schedule, which four more values should an investigator ask for? Estimate the maximum complete upcrossing wave height on the **original recorded grid**. The primary score is mean absolute error in metres against the full record within each file. Compare paired absolute error differences by nonoverlapping groups of 25 original blocks. Report the number of groups, mean paired difference, group wins and ties. Show files separately. Do not treat adjacent blocks as independent storms.

The secondary question is whether the full-grid height is at least 5% greater than its initial estimate. Use that same threshold for the four-reading estimate. Count hits, misses and false calls, including cases where new readings introduce additional upward crossings and shrink the apparent wave. The percentage is an audit tolerance. It is unrelated to the conventional rogue-wave threshold.

## Inputs

- Use every complete disjoint block of 101 consecutive data rows, starting at the first. Keep the raw time order and report the unused tail. Use GPS time and vertical displacement in millimetres for the two Spotter files (0235 and 0002). Inspect timestamps and file identity for overlap with the earlier six-hour Spotter example.
- Reject a block with missing or invalid readings, nonzero quality status in the Datawell files, or consecutive times outside 0.25 to 0.60 seconds. Report every exclusion. Use the archived datum. Start with indices 0, 4, 8, ..., 100. Exclude from the comparison a block with no positive complete wave on that initial grid. Retain losses when selected or complete records subsequently have no such wave, assigning height zero.
- Reuse the three 1 June 2020 Datawell files in [the observation register](data.md) for a transfer check. Use the nominal 2.56 Hz cadence after validating timestamps. No Datawell file counts as a new deployment.
- Process vertical measurements only. Source data stay local. Publish the code, fingerprints, exclusions and aggregated scores only.

## Policies

Each method has the same four requests. Refit after each answer. The policies can use the known times, never the hidden responses.

1. **Turning points.** Apply the sampling auditor with its local quadratic query rule. Its curvature hypothesis is 4.2 m/s², with 0.005 m measurement uncertainty. These are illustrative allowances, not validated calibration bounds. The quadratic selects a time. It cannot count as an observation.
2. **Bisection.** Use the same certificate and interval priority, without the quadratic. Ask for the time closest to the interval midpoint.
3. **Uniform refinement.** Split the longest refinable gap at the nearest available midpoint. Break ties in time order. Both auditors use this fallback if they stop or have no unresolved refinable gap. Report their certificate at the common four-request budget.
4. **Cubic spline.** Fit a natural cubic spline to the visible trace. Locate its largest complete wave on the full schedule. Among its unobserved crest and trough, take the larger predicted improvement over the visible extremes in that wave, breaking ties in time order. If neither is available, take the largest absolute departure from linear interpolation among hidden samples.

Report the fraction of audits that remain open or contradict a local acceleration constraint. The physical trajectory is unknown. A missed recorded sample is evidence about recovering the recorded maximum. It is insufficient to assess continuous ocean height, future-event prediction or operational warning. Keep the results if a conventional comparator wins.
