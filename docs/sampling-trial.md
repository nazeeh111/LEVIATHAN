# Which four missing readings should we recover?

A natural cubic spline selected more informative missing readings on average than the three comparison rules in **all five recordings**. On the 2021 Spotter example, its mean absolute error was 6.04 cm, compared with 9.31 cm for the local turning-point rule. This reverses the strong impression one might take from the [constructed hidden crest](between-samples.md).

The task is to recover the largest **recorded** complete wave using a limited number of reads from an archive. It gives no lead time, and the full recorded maximum may itself have missed extrema. This comparison does not establish operational forecasting skill or a new scientific law.

[Analysis plan](sampling-trial-plan.md) · [Implementation](../leviathan/sampling_trial.py) · [All results](../verification/retrieval.json) · [Time coverage](../verification/input-dates.json)

## A paired test

Only the headers, sizes, identifiers and expected cadence of the two [Sofar examples](https://github.com/sofarocean/spotter-sd-parser/tree/aac3c476a2e2a99360a385fe6d257baefab160bc/example_data) were inspected before fixing the plan. The three Datawell files had already been used in the forecast project. The test times from the new Spotter examples fall in January 2021 and September 2024. The earlier EWDM Spotter example is in August 2020. The [date reader](../verification/input_dates.py) verifies all 278,455 rows across these three files with no overlapping time ranges. A timestamp comparison cannot establish different instruments or statistical independence.

We evaluated every complete, disjoint sequence of 101 rows beginning at the start of a file. Each rule saw rows 0, 4, ..., 100, then could request four additional observations using the known time schedule and the values revealed so far. We recomputed the height from the 30 actual observations. No model-generated values entered the final height. The reference uses all 101 positions. The largest complete wave uses successive upward crossings of the archived zero in each of those two series.

| Record | Scored blocks | Uniform (cm) | Bisect (cm) | Turning (cm) | Natural spline (cm) |
|---|---:|---:|---:|---:|---:|
| Spotter 2021 | 1,930 | 14.34 | 9.34 | 9.31 | **6.04** |
| Spotter 2024 | 203 | 2.00 | 1.51 | 1.30 | **0.96** |
| Brisbane | 2,189 | 18.29 | 15.13 | 13.84 | **9.33** |
| Tweed | 2,189 | 19.84 | 16.56 | 15.10 | **10.42** |
| Tweed Heads | 2,189 | 14.60 | 11.31 | 10.40 | **6.60** |

Each entry is a mean absolute error. The comparisons use the same 8,700 scored blocks. Divide original block numbers by 25, rounding down, to keep temporally adjacent comparisons together. Turning points beat the spline in 3 of 80 groups for Spotter 2021, 0 of 10 for 2024, 2 of 88 at Brisbane, 1 of 88 at Tweed and 2 of 88 at Tweed Heads. The groups are diagnostic. Shared weather, nearby instruments and adjoining blocks preclude interpreting the counts as independent replications.

### Missed height and unnecessary follow-up

For a separate endpoint, a positive case means the original full-rate maximum was at least 5% above the initial estimate. Estimates after four requests use the same threshold. The error costs used here are illustrative.

| Record | Positive | Spline hits | Spline misses | Spline false calls | Turning hits | Turning false calls |
|---|---:|---:|---:|---:|---:|---:|
| Spotter 2021 | 1,313 | 921 | 392 | 39 | 570 | 14 |
| Spotter 2024 | 112 | 76 | 36 | 4 | 49 | 2 |
| Brisbane | 1,773 | 1,237 | 536 | 30 | 763 | 10 |
| Tweed | 1,786 | 1,220 | 566 | 39 | 750 | 16 |
| Tweed Heads | 1,769 | 1,289 | 480 | 35 | 822 | 9 |

An added reading can introduce another upward crossing, splitting what looked like one wave into two. More observations can reduce the measured maximum. This explains why an estimate based entirely on measured points can still be too high.

The comparison used an illustrative absolute acceleration bound of 4.2 m/s² and 5 mm measurement allowance. Neither is an independent calibration for these buoys. The original turning rule's continuous calculation remained open in 8,693 cases and found a local inconsistency in seven. **No successful recovery score proves a continuous-wave decision on these records.**

## What was excluded

Both Spotter files have five labelled columns and a possible unlabelled marker after the vertical displacement. We excluded an entire block with any nonempty extra field, without assigning a meaning to the markers. There were 49 such blocks in 2021 and 8 in 2024. Another 31 in 2024 had no positive complete wave on the initial grid. No scored block failed the timing check. We dropped incomplete tails of 52 and 82 rows respectively. The corresponding Datawell tails were 93, 77 and 97 rows. All complete Datawell blocks scored.

The original comparison used the adjacent-interval consistency check and the natural spline implementation in SciPy. The interactive inspector now also tests all triples for incompatible curvature. Its portable natural spline uses the same boundary conditions and rounds proposed levels to nanometres for tie breaking. The inspector stops when it can decide. The field comparison always spends all four requests, using the uniform rule as fallback for the two bound-based rules.

## Reproduce

The source observations are excluded from the public repository. These commands obtain the registered displacement files and recreate the aggregate scores. The date check additionally uses the earlier EWDM file. Fetching this group avoids the separate non-commercial Yura source. See the [observation register](data.md) for its terms.

~~~sh
leviathan fetch retrieval --raw work/raw
python -m leviathan.sampling_trial --raw work/raw --out runs/local/retrieval.json
python -B verification/input_dates.py work/raw
~~~

The [input register](../leviathan/spotter-sources.json) records the commit, size and file fingerprints. The project publishes aggregate results only for these two new records. [Run the inspector on your own measurements](between-samples.md#bring-a-record-from-another-instrument).
