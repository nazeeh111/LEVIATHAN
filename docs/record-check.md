# When one block reverses a result

The most dangerous-looking waves in a North Sea recording had an unexpected common property. **Every complete wave of at least 13.6 m reached exactly the same recorded elevation.** The last observed samples of all six runs at that elevation fall one sample before a 20-minute boundary, measured from the first row of the file.

![Gullfaks C timing and the reversal of the paired error comparison after five blocks are set aside](figures/clock.png)

The record comes from an EMI laser at Gullfaks C on 24 December 1989, prepared and made available by Dr S. Haver, STATOIL, Norway. The [source description](https://github.com/wafo-project/pywafo/blob/a7f8e50ea2cc188461249818efd58afa47c68d86/src/wafo/data/info.py) reports calibration problems, repeated values and a missing 20-minute interval. The cause of the specific pattern is **unknown**. A device log before conversion, a codebook for missing data or an independent synchronized reading from the second sensor would discriminate between explanations. We have none of those. No reading is silently corrected or deleted.

## Try it offline

Open [LEVIATHAN.html](../LEVIATHAN.html) and choose **Experiments → Check the recording**. Compare **All eligible** and **Set high aside**. Try the 4 Hz example, then **Use your CSV**. The lab checks the recorded extremes and shows how sensitive the ranking is to individual blocks. **Pick a reading** tries a different experiment. Starting with every fourth reading, ask for four more without using an interpolated height as evidence.

The command-line workflow works without a browser. Start with the [installation](reproduce.md) and choose unused filenames.

~~~sh
leviathan example clock.csv --scenario clock
leviathan diagnose clock.csv --threshold 8 --compare
leviathan example packet.csv --scenario archive
leviathan retrieve packet.csv
leviathan retrieve packet.csv --budget 4 --score
leviathan retrieve packet.csv --budget 4 --score --policy spline
~~~

The first example is a synthetic repeating code with a gap. The second is a synthetic wave group sampled every 0.4 s. The learned rule first requests data index 61 at 24.4 s. Both methods reach 1.9576728 m after four requests.

**Input.** Use a CSV with exactly two columns, `time_s,elevation_m`. Use a constant increasing time step and plain decimals with up to nine places. Keep missing times in the grid and leave their elevations empty. A literal `NaN` also marks missing data. A blank line without a timestamp is ignored. Use 3 to 65,537 rows and at most 5 MB. Elevations refer to the supplied zero. The date, platform and file name are unnecessary.

- `diagnose` counts complete waves on uninterrupted runs. The optional `--error` is a nonnegative error allowance in metres used only for the acceleration check. `--compare` additionally replays the two methods on disjoint complete 101-row blocks. Each report can be written to a fresh path with `--out`.
- `retrieve` operates on 101 rows beginning at a zero-based data index given by `--start`, default 0. The 26 starting rows at offsets 0, 4, …, 100 must be present. The next timestamp is available without filling anything else. Set `--budget 4` to consume requested values in order. The procedure stops on an empty request. Supply the measurement in your own table and rerun. A complete file can be evaluated with `--score` after the decisions. The optional `--center` freezes the mean of the initial 26 readings as the local zero. A different zero changes which waves count.
- The browser and Python use the same trained correlation. The browser computes conditional variances by Cholesky factorization and rounds portable spline levels to nanometres. Floating-point ties can lead to different requests. The two implementations made the same four choices on each of the 449 eligible blocks for both policies in the WAFO checks. All final measured heights also agreed. Use the Python version for the study protocol.
- Use [Between samples](between-samples.md) for irregular clocks, error intervals or bounds on a continuous wave. Retrieving an archived sample gives no advance warning.

## Learn where to look

The [first retrieval study](sampling-trial.md) found a natural cubic spline to be the strongest of four strategies on every file. We then trained a model of how measurements vary together. The first 132,710 rows of one Brisbane day set the normalized covariance at lags 0 to 100. Validation started at row 154,828 after a gap of more than two hours. On 656 validation blocks the best of six policies had a mean absolute error of 1.64 cm. The [selection record](../verification/selection.json) contains all six scores and the fitted correlation.

At each step the [rule](../leviathan/acquisition.py) uses only acquired elevations and indices. It forms a conditional mean and standard deviation at each missing row. The covariance is a function of **row lag**. A diagonal term of one part in a million stabilizes inversion. The amplitude scale comes from the observed values in the inverse-covariance metric. The model assumes a Gaussian working distribution. We did not verify calibration of its uncertainty at a new site.

1. Locate complete waves in the conditional mean. Each begins immediately after a transition from nonpositive to positive and ends before the next such transition. Use the largest crest-to-trough difference on the **visible** sequence as the current height.
2. For each possible wave, ask how much an actual high or low reading might improve that height, allowing a later measurement to recover the opposite extremum. For a normal variable with mean excess $d$ above a target and standard deviation $s$, the expected positive excess is $d\Phi(d/s)+s\phi(d/s)$. Here $\Phi$ and $\phi$ are the standard normal distribution and density.
3. Add the two expected gains. Weight by the sum of the fitted wave's positive height advantage and its mean uncertainty. Ask for the unseen sample with the highest score. If none has a positive score, use the largest departure from piecewise linear interpolation. Update from the response and repeat.

After four requests, **only the 30 measured rows** determine height. The reference uses all 101. Additional measurements can reveal another upward crossing and split a wave. A measured maximum can decrease.

## What transferred

The error is the mean absolute difference from the complete recorded grid, in centimetres. Negative differences favor the learned rule. The interval resamples adjacent groups of 25 original blocks 10,000 times, preserving pairing. It describes sensitivity to those groups. It cannot account for dependence across storms or small numbers of recordings.

| Test | Blocks | Groups | Learned | Spline | Difference | 95% paired interval |
|---|---:|---:|---:|---:|---:|---:|
| EWDM Spotter, 2.5 Hz | 534 | 22 | 3.75 | 4.61 | −0.85 | −1.74 to +0.05 |
| Yura, 1 Hz, original zero | 0 | 0 | — | — | — | — |
| Yura, 1 Hz, initial mean | 846 | 34 | 44.52 | 59.08 | −14.56 | −19.03 to −9.94 |
| Gullfaks C, 2.5 Hz | 355 | 16 | 59.78 | 63.08 | −3.30 | −19.30 to +6.77 |
| WAT 1.1, 4 Hz | 94 | 4 | 7.23 | 5.80 | +1.44 | +0.07 to +2.85 |
| Gullfaks C, maximum blocks set aside | 350 | 16 | 32.91 | 28.67 | +4.24 | +0.22 to +8.15 |

**First two recordings.** The [active sampling plan](active-sampling-plan.md) preceded this task on two files previously used for other analyses. At 5% above the initial estimate on the Spotter, the learned rule detected 348 of 383 positive cases versus 336 for the spline, with two false calls each. Its 95th percentile absolute error rose from 19.88 to 21.55 cm. The original Yura code path failed on the empty population before saving results. All 85,547 readings in the reference channel are positive. The [amendment](active-sampling-amendment.md) retained the zero eligible blocks and defined a separate centered analysis. The selected rule, covariance and development scores were reproduced unchanged. The centered comparison found 522 of 702 positive cases versus 430, with three false calls versus one. This change of reference was motivated by the data.

**Two further files.** We identified the Gullfaks and WAT examples from their catalogue descriptions and froze the [second comparison](laser-plan.md) before opening the series for scoring. The WAT example has unknown source and instrument. Its four groups are a weak basis for inference. Neither file contributed to training. The alternative selection methods below used the same starting rows and the same budget. All scores include every eligible block.

| Selection method | Gullfaks C (cm) | WAT (cm) |
|---|---:|---:|
| No additional readings | 95.62 | 21.44 |
| Highest conditional variance | 92.28 | 20.27 |
| Highest wave on the conditional mean | 74.67 | 14.17 |
| Selected rule without uncertainty | 75.77 | 14.12 |
| Modified Akima interpolation | 71.85 | 8.96 |
| Default cubic spline, not-a-knot boundary | 63.37 | 5.07 |
| Natural cubic spline | 63.08 | 5.80 |
| Selected rule | 59.78 | 7.23 |

The full rule beat its version without uncertainty on both files. It lost to both splines at 4 Hz. These comparisons do not establish general superiority. At Gullfaks, 31 of 386 whole blocks were unavailable because of missing measurements. The tail contained 14 rows. Of the 355 scored blocks, 333 had adjacent identical readings. On just the other 22 blocks the spline averaged 17.45 cm of error and the learned rule 31.73 cm. The WAT file had a 30-row tail, 94 eligible blocks and adjacent repeats in 91 of them.

## A clock pattern hidden by the average

The planned Gullfaks comparison found a lower mean error, even though the learned rule beat the spline on only 84 blocks, lost on 123 and tied on 148. Both worst errors exceeded 25 m. We examined the source and then recorded the [post hoc check](clock-check-plan.md) before recomputing the reduced comparison. The internal plans have no independent timestamp.

- **Clock.** Of 39,000 samples, 3,000 were missing in the tenth 20-minute interval. On the uninterrupted portions there were 1,682 complete waves. Five reached 13.6 m, twice the source's quoted significant height. All five touched the same recorded maximum. Its seven occurrences formed six runs. The zero-based ending indices were 2,999, 8,999, 14,999, 23,999, 35,999 and 38,999. Their differences have greatest common divisor 3,000 samples, or 1,200 seconds. The last run is censored by the end of the file. Dropping it leaves the same spacing. Any divisor also fits. The implementation displays no spacing if fewer than three runs occur or if the greatest common divisor is just one row. Neither the phase nor the spacing was specified in advance.
- **Physical check.** For adjacent measured elevations $x,y,z$ with spacing $h$ and per-row absolute error allowances $e$, a twice differentiable compatible history requires $\max |\eta''| \ge \max(0, |x-2y+z|-4e)/h^2$. This follows by integrating acceleration with a triangular weight of area $h^2$. With zero allowance a triple touching the high requires at least 358.375 m/s². This is a bound on the variation of recorded elevation. It does not measure a water particle's acceleration or prove a device fault.
- **Thresholds.** The learned rule detected 34 of 47 recorded cases reaching 8 m, against 37 for the spline. At 13.6 m they found one and zero of five. Neither issued a false call at either absolute threshold. Setting aside the five blocks leaves 33 and 37 detections out of 42 at 8 m, and no remaining cases at 13.6 m. These labels summarize the archived values. They cannot authenticate five physical rogue waves.
- **Ranking.** A single block can reverse the original mean-error ordering. The five blocks together included one learned win, one loss and three ties. Across the entire comparison, the sum of paired errors favored the learned rule by 11.71 m. The single strongest win contributed 26.75 m. Setting aside *all* blocks touching the maximum changes the winner. Reversing this new result requires at least 15 more blocks or six time groups. Setting aside blocks touching the minimum instead leaves the original winner.

To verify the minimum, compute the paired absolute-error difference in integer nanometres on each block. Orient the signs so the total is positive. Removing the largest positive terms first subtracts the greatest possible amount for any fixed count. Stop at the first count whose sum **strictly exceeds** the original advantage. A tie does not reverse the order. The same proof works on sums by group, even if groups differ in size. The remaining sample size is a common positive denominator. This is a worst-case sensitivity with the original requests fixed. It supplies no justification for deleting inconvenient cases.

## Reproduce the checks

The [observation register](data.md) gives source terms. The original Gullfaks and Yura datasets are **for non-commercial use only**. The software is open source. No observation file is in this repository.

~~~sh
leviathan fetch retrieval
python -m leviathan.acquisition fit --model runs/selected.json
leviathan fetch laser
python -m leviathan.laser --out runs/laser.json
python -B verification/clock_pattern.py work/raw
python -m leviathan.clock_study --out runs/clock-study.json
~~~

The laser replay uses the distributed selection to keep the decision fixed. The last two commands check the clock independently and reconstruct the ranking. To replay the original Spotter and Yura comparisons, obtain the `arrays` inputs and score the new fit.

~~~sh
leviathan fetch arrays
python -m leviathan.acquisition evaluate --model runs/selected.json --out runs/acquisition.json
~~~

Compare parsed JSON with the [selection](../verification/selection.json), [first transfer](../verification/acquisition.json), [laser study](../verification/laser.json), [clock count](../verification/clock-raw.json) and [sensitivity](../verification/clock-study.json). When source fingerprints change, regenerate the affected studies. Differences in linear algebra or interpolation tie handling can change choices. The primary implementation uses the [recorded dependencies](../requirements.lock).
