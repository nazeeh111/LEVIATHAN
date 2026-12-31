# Does a timing correction survive a different evolution law?

We selected the primary examples after seeing failures in linear calculations. Original 96 and 144 grid runs of the untreated field, the unadjusted command and the 67 ms version showed the following.

- In world 296, the original A and its adjustment already avoided new wider exceedances on both cubic grids.
- In world 5, the adjusted B remained too high at (−48,72) m. The location that caused its failure in the linear calculation was (−72,72) m. Moving attention to the next survey point changes the conclusion.

The continuous-time calculation then identified the 68 ms adjustment. Recheck that value in both primary cases. Use the same two numerical resolutions, 0.125 s step, coordinates and physics as before. Compare every newly crossing location with its untreated counterpart. Keep the sampled cubic result separate from the continuous linear test.

## A further attempt

Between no change and +67 ms, the simulated 144-grid maximum in world 5 fell by roughly 0.0265 m. Extrapolating that slope suggested trying +200 ms on the same pair in **both** command vectors. This is a deliberately adaptive follow-up. No linearity of the response or minimum at this setting is assumed.

An exploratory 8 Hz linear screen flagged inner upper bounds for 8 and 16 and new sites under one command in 128 and 515. Refine the inner bounds of A in 8 and 16 instead of declaring a violation from an upper bound. Check the continuous linear menu again. Re-evaluate the two original cubic examples and include the following transfers, chosen before running their 200 ms versions.

| World | Proposed action | Reason |
|---|---|---|
| 8 and 16 | A with the new delay | Original coarse interpolation could not establish the inner requirement |
| 128 | B with the new delay | A introduced a new exposed site in the linear screen |
| 515 | A with the new delay | B introduced a new exposed site in the linear screen |

For each, include an untreated replay at the same resolution. Check for new exposure anywhere within the 625 measured points, including points outside the inner square. A failure stands even if the original two examples satisfy the conditions. These deliberately selected replays do not measure risk in unexamined cases. The sensor count and precision analysis for 68 ms cannot be carried over to a different pair of programs.
