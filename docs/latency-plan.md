# Distinguishing missing time from an incorrect timestamp

The delay control in the four-buoy test treats the delayed series as current. The [independent reader](review.md) found that most of its penalty comes from predicting buoy 25 itself. A first timestamp-aware sensitivity on device 25 substantially changed one burst. This follow-up is exploratory. That pilot is known.

## Design

Preserve the original comparison. On the same UTC issue times, hold one instrument back by 8 seconds. Repeat for each of the four devices. Keep its older location, heave and GPS velocity history available.

1. Give the undelayed reference the same number of complete empirical training pairs as the delayed runs, 162 in place of 178. Keep the 120 s input, 32 half-second lags, 95 m depth and 0.75 physics weight in all conditions.
2. In the first delayed control, withhold the time offset from the model. In the second, use the actual time of each sample. If a channel is eight seconds older than the array clock, its time in the physical covariance moves back eight seconds. Its empirical training target for a given UTC time instead occurs sixteen indices **later** within that delayed channel.
3. Compare the forecast errors on the *same* target values, separating the delayed device from its three neighbors. At 5 s, report the gap for each delayed device and each of the two bursts. Use the earlier 30 and 60 s uncertainty blocks as descriptions. No claim of independent replication is possible here.

Before running the extension, the clock metadata showed that the eight-second shift would push the beginning of some early histories before the heave-ready flag. Use the common grid from second 288 through 520 inclusive in both bursts for the four-device comparison. Retain the full original support as an additional check for device 25, where the flag permits it.

A known age cannot restore the missing input. Gains over the uncorrected delay measure the value of telling this algorithm when the available evidence was acquired. Differences from the matched undelayed reference still combine history replacement, direction estimation, lost recent measurements and finite-sample uncertainty.
