# Extension after the first field test

The primary relative-height warning failed. Exploratory short-horizon results at Yura and on a single Spotter suggest a more immediate question. Can an orientation-independent horizontal motion measurement make a five-second forecast of vertical displacement travel across buoys?

For a progressive deep-water component, vertical motion is proportional to the cosine of phase. Horizontal displacement points along propagation with a sine phase shift. Define a unit vector from the trailing ten-minute cross moment of each horizontal component (midpoint) with the backward vertical difference. Project the current horizontal motion onto that vector. A rigid coordinate rotation or reflection changes both vectors in the same way, leaving the projection unchanged. The vector can be uninformative in a crossing or standing sea. No forecast assumes a known compass heading. Raw displacement may already have undergone instrument processing, so the goal here is forecasting the **archived signal**, conditional on its availability.

## Fixed test

The following choices precede running these four new records. File endpoints, cadence, flags and finiteness have been inspected. A source README contains an example wave statistic. The near-contemporaneous June records are not independent storm replicates.

- Fit on the first 70% of the Brisbane February 2020 day. Select penalties and lags on its final 30% after a history and target gap. Freeze for the three June records. No demeaning or scaling using June as a whole. The operational input is trailing samples at 2.56 Hz.
- Test Brisbane June and two out-of-location Tweed files. The primary lead is 13 samples (5.078125 s). Use all eligible quantized times, without oversampling crests. Also score 3, 5, 8, 20, 26, 38, 51 and 77 samples. Report phase-resolved root mean squared error in metres. Include a prior-only rolling refit comparison on the same support.
- Compare direct multi-horizon ridge filters using heave only, heave plus the two unrotated horizontal displacements, and heave plus the proposed projection. Use lags 8, 24 or 48, and ridge factors 0.00001, 0.001 or 0.05 times mean diagonal. Delaying the projection by 60 seconds is a control. Use paired 30-minute block intervals for squared-error reductions. Check arbitrary orthogonal rotation directly.
- Claim a signal transfer only if the proposed fixed projection beats the fixed local and fixed raw-vector comparators at the primary lead on **both** new sites, with positive lower paired endpoints. Report any better local refit. This is not a deployment test. Individual waves exceeding twice the preceding 30-minute four-standard-deviation height and dangerous crest samples are exploratory counts. Accuracy of the waveform alone cannot validate alerts.

## Engineering replay

A separate simulated one-tonne linear heave response uses a ten-second natural period and damping ratio 0.1. Commands are limited to 60 N and 40 N/s with one sample of delay. Compare a passive response, clipped velocity feedback, a predictive controller using only the current forcing, and identical controllers using future forcing estimates with one or several channels. Report stroke, tail behavior, applied force, work and sensitivity to delay. Use only the untouched last part for reported performance. The device, power budget and force model are illustrative. The forcing comes from actual records. A successful response limits motion locally and cannot establish an effect on the sea.
