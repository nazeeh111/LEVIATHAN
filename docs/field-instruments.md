# What does an extra sensor buy?

At Yura the two additional gauges reduced five-second root mean square error from 0.736 to 0.586 m. Thirty seconds ahead the difference had vanished. A separate three-channel forecast missed almost the entire crest of the only qualifying large wave in three Australian test records. The two results can coexist. Reducing average error is much easier to demonstrate than reliable early warning of a rare crest.

[Source notes](data.md) · [Australian plan](orbital-plan.md) · [Asynchronous buoy clocks](array-clocks.md) · [Longer-horizon warning results](forecast-trials.md)

## Two short phase-resolved pilots

The Japanese trial uses 85,547 samples at 1 Hz on 24–25 November 1987 from three ultrasonic gauges in 42 m water depth. Predict the surface elevation at the southern gauge. The others are at offsets (−4.93,25.02) and (5.80,92.12) m east and north. The second trial uses six hours at 2.5 Hz from a single Spotter buoy. That comparison adds two horizontal displacement channels at the same point. Data provenance and the non-commercial Yura restriction are in [the archive notes](data.md).

Use the first 60% for fitting, the next 15% for selection and the final 25% for testing. Each issue subtracts the latest trailing 300-sample mean. A lag and penalty are selected separately for each lead. The optional online correction uses at most 3,600 past training pairs, updated every 300 samples. It holds out the maximum forecast offset when refitting. The selection block decides whether to use this correction. Only histories and outcomes entirely within each evaluation part count, with gaps for mean estimation, controls and lead. There are 20,427 eligible issues at Yura and 12,540 on the Spotter.

| Archive | Lead | One channel | Three channels | Delayed auxiliary control | Paired 95% interval for reduced squared error |
|---|---:|---:|---:|---:|---:|
| Yura | 5 s | 0.736 | 0.586 | 0.776 | 0.170 to 0.234 |
| Yura | 12 s | 0.865 | 0.811 | 0.895 | 0.054 to 0.148 |
| Yura | 30 s | 0.898 | 0.901 | 0.916 | −0.011 to 0.002 |
| Spotter | 2 s | 0.595 | 0.507 | 0.665 | 0.083 to 0.112 |
| Spotter | 4.8 s | 0.739 | 0.671 | 0.822 | 0.084 to 0.109 |
| Spotter | 12 s | 0.871 | 0.929 | 0.920 | −0.168 to −0.054 |

Errors are in metres. The last column gives a difference of squared errors in m², comparing the two selected methods on identical issues. Positive favors the extra channels. The resampling unit is 600 samples, or 600 s for Yura and 240 s on the Spotter. The delayed control trains another fixed filter with the auxiliary signals shifted back 600 samples. It does not get an online correction. Compare its five-second Yura error against the **fixed** local filter at 0.776 m. The selected local correction is stronger.

The [code](../leviathan/gauges.py) works with the archived time series. Storage, instrument filtering and data transmission can all affect live availability. A single record cannot isolate a universal predictability horizon.

## An observable that failed to transfer

A travelling wave can carry a direction-dependent relation between horizontal motion and vertical velocity. Estimate a horizontal direction from the trailing ten-minute sum of midpoint displacement times the latest backward vertical difference. Normalize, then project the current horizontal measurement onto it. A fixed rotation or reflection of both vectors preserves their dot product. If the moment is near zero, the inferred direction can become unstable. This [representation](../leviathan/orbital.py) was proposed before testing the additional Australian records.

Train and select regularized linear filters at Brisbane on 1 February 2020. Hold them fixed for three June records and compare a second version refitted only on available earlier pairs. The main lead is 13 samples at 2.56 Hz, or 5.078125 s. Report all eligible times, without deliberately enriching the test for crests. The raw vector includes vertical and both horizontal coordinates. The projection uses vertical plus one direction-invariant scalar.

| 1 June 2020 | Issues | Fixed vertical | Fixed projection | Fixed raw vector | Updated vertical | Updated projection | Updated raw vector |
|---|---:|---:|---:|---:|---:|---:|---:|
| Brisbane 4183 | 210,074 | 0.2763 | 0.2774 | 0.2877 | 0.2590 | 0.2558 | 0.2524 |
| Tweed 2487 | 210,058 | 0.2888 | 0.2889 | 0.3001 | 0.2727 | 0.2705 | 0.2660 |
| Tweed Heads 4225 | 210,078 | 0.2379 | 0.2386 | 0.2475 | 0.2246 | 0.2231 | 0.2196 |

Root mean square errors are in metres. The largest projection disagreement after the tested rotation was below $7\times10^{-11}$ m. The geometric invariance worked, but the fixed projection lost to vertical input alone on all three point estimates. The fixed comparison against vertical at Tweed 2487 also spanned zero under half-hour block resampling. Updated three-channel filters were strongest here. These files are from the same day. They do not provide independent replications across storms.

## The missed crest

The [event reader](../leviathan/events.py) takes the largest *relative* complete upward-crossing wave at each site, chosen after the forecast exercise. Its reference is four times the standard deviation of the preceding 30 minutes, ending before the starting crossing. The files have complete samples, a zero status field and the expected cadence. These checks cannot exclude all sensor artifacts.

| Record | Complete waves | Largest relative wave | Prior reference | Ratio |
|---|---:|---:|---:|---:|
| Brisbane | 23,398 | 2.554 m | 1.352 m | 1.889 |
| Tweed | 23,762 | 3.379 m | 1.535 m | **2.201** |
| Tweed Heads | 21,174 | 2.404 m | 1.239 m | 1.940 |

Only one of 68,334 waves met the two-times criterion. At Tweed the measured crest was +1.766 m and the trough −1.613 m. The updated three-channel estimate at the crest was +0.012 m from 5.078 s earlier. With just 1.172 s to go it reached +1.537 m. The event remains above twice the 20- and 60-minute references, and the largest overlapping downward-crossing wave is 3.179 m. None of these measurements establishes a dangerous wave at a nearby vessel or a validated detection rate.

The application shows non-overlapping two-sample means of forecasts and observed vertical displacement, assigned to the later sample. Crest statistics and native forecast values at the crest use the original sampling rate. Each forecast in a plotted pair was made at its own issue time. The original input and unaggregated predictions remain local to a reproduction.

## Decision test on an illustrative device

A [simulated oscillator](../leviathan/response.py) receives displacement forcing from each pilot. The one-tonne mass has a ten-second natural period and damping ratio 0.1. The model applies a force ramp after a discrete delay. It limits force magnitude to 60 N and rate to 40 N/s. The controller solves a quadratic preview problem and clips its next command. It receives the current displacement and six forecasts. Motion, positive mechanical input and adverse effects all matter.

| One-sample delay | Passive RMS | Local preview RMS | All-channel RMS | Passive peak | All-channel peak | Positive work, all channels |
|---|---:|---:|---:|---:|---:|---:|
| Yura, 1 s | 2.615 m | 2.304 m | 2.300 m | 9.981 m | 9.422 m | 60.24 kJ |
| Spotter, 0.4 s | 2.527 m | 2.322 m | 2.320 m | 8.460 m | 7.976 m | 36.97 kJ |

The extra channels reduced typical motion by only a few millimetres compared to local preview. Much of the gain over passive motion comes from having a controller. Velocity feedback at three seconds of delay on Yura increased the peak from 9.981 to 10.503 m. The large simulated excursions themselves highlight missing travel stops and hydrodynamic constraints. This example does not establish a design for a physical device, useful work extraction or wave prevention.

~~~sh
python -m leviathan fetch arrays orbital --raw work/raw
python -m leviathan run arrays orbital --out runs/local --raw work/raw
python -m leviathan verify arrays orbital --out runs/local --raw work/raw
~~~

The arrays stage includes the non-commercial Yura source. The orbital stage can be run alone.
