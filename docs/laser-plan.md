# Will the same four requests work in a different sea?

This plan follows the Brisbane choice, the six-hour Spotter replay, the empty Yura case and its centered follow-up. Our Spotter result favored the selected rule on mean error but its paired interval included zero and its 95th percentile was worse. The model is frozen. None of the following comparisons can change it.

We identified two files using the [WAFO data catalogue](https://github.com/wafo-project/pywafo/blob/a7f8e50ea2cc188461249818efd58afa47c68d86/src/wafo/data/info.py). We have seen sizes, provenance, known issues, summary periods and the three example values printed in each catalogue entry. We have not opened the series for this study or scored either file. This is an internal plan with no public timestamp.

## Primary test

Use the original 2.5 Hz laser record at **Gullfaks C**, sensor 219 on 24 December 1989. Source credit goes to Dr S. Haver, STATOIL, Norway. The dataset is for non-commercial use only. It has a reported 20-minute gap and calibration issues that can produce repeated values. Keep repeated values and count blocks with adjacent exact repeats. Also report the mean-error comparison without these blocks. Do not open the reconstructed file.

Use the archived datum. Split from row zero into disjoint blocks of 101, dropping a final incomplete tail. Exclude entire blocks with a missing or non-finite measurement, time steps more than 1 ms from nominal or no positive complete wave on the initial grid. Do not impute. Use nanometre rounding and the nominal row cadence after these checks. In each block reveal only indices 0, 4, ..., 100 and then four measurements requested in order. The reference is the largest crest-to-trough difference between successive upward crossings on all 101 retained points. Use the same rule for the measured height after the four requests.

The primary comparison is the difference in mean absolute height error between the frozen Brisbane choice and the previous natural cubic spline. Use the same 25-block paired resampling and 5% upward-revision endpoint as the [previous plan](active-sampling-plan.md). Keep the signed bias, 95th percentile, worst error, individual wins, losses and ties. An improvement on the mean need not extend to large errors.

Also report hits, misses and false positives at 8 m, the model study threshold, and at 13.6 m, twice the significant height quoted for the record in the catalogue. The latter is a descriptive threshold using a whole-record summary, with no claim of a contemporaneous rogue-wave label. Neither is used to make a choice. At neither threshold is this a forecast.

## Competing explanations

Run the same analysis on the WAT 1.1 example at 4 Hz as a separate sensitivity. Its instrument and source are unknown. Give it no weight in the primary comparison. Score these alternatives on both records, retaining the same request budget.

- Keep the initial measured maximum and the natural spline.
- Change the spline boundary to the default cubic not-a-knot condition. Also try modified Akima interpolation. In both cases request the unobserved extremum with greatest estimated gain within the largest fitted complete wave, falling back to the largest departure from piecewise linear interpolation.
- Use the conditional mean and the previous variance-only policy from the Brisbane search.
- Remove the uncertainty from the winning rule by setting every conditional standard deviation to zero in both the expected positive part and the weighting of each candidate wave. Keep the conditional means and the fallback. If this also works, the data weaken the claim that uncertainty matters.

Do not pool outcomes or select a different rule afterwards. These are short files, each with shared weather and very few independent time groups. The uncertainty interval describes sensitivity to those groups. No claim of deployment, new physics or independence of all observations follows. The released study contains code, source fingerprints and aggregate results only.
