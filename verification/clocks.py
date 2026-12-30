"""Check the sign of every nominal five-second lead from GPS position fixes alone.

Run from the source tree with a folder containing the ten pinned SWIFT files.
No production code, UtcTime records or assumed absolute leap-second count.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.io import loadmat

SOURCE = Path(__file__).resolve().parents[1]
CATALOGUE = SOURCE / "array-sources.json"
if not CATALOGUE.exists():
    CATALOGUE = SOURCE / "leviathan/array-sources.json"


def check(ok):
    if not ok:
        raise ValueError("Clock check failed")


def measure(raw):
    files = json.loads(CATALOGUE.read_text())
    for name, info in files.items():
        with (raw / name).open("rb") as source:
            check(hashlib.file_digest(source, "sha256").hexdigest() == info["sha256"])
    results = []
    for number in [1, 2]:
        prefix = f"ExampleData{number}_"
        sources = sorted(name for name in files if name.startswith(prefix + "SWIFT"))
        check(len(sources) == 4)
        data = loadmat(raw / f"{prefix}processedData.mat", simplify_cells=True)["data"]
        # Each instrument's hardware counter differs from GPS week time by a
        # nearly constant additive offset. Use the envelope of every valid
        # position fix, with an extra 2 ms either way for quantization.
        measured = []
        stable = []
        for name in sources:
            log = loadmat(raw / name, simplify_cells=True)["sbgData"]
            pos, motion = log["GpsPos"], log["ShipMotion"]
            fix = (pos["gps_pos_status"] & 63) == 0
            fix[:199] = False
            fix[2700:] = False
            offsets = pos["gps_tow"][fix].astype(np.int64) * 1000 - pos["time_stamp"][fix]
            check(len(offsets) > 2000 and np.ptp(offsets) < 5000)
            lo, hi = int(min(offsets)) - 2000, int(max(offsets)) + 2000
            measured.append((motion, lo, hi))
            stable.append((motion["heave_status"] & 1) == 1)
        # Find the window endpoint by matching the sequence of 16 successive
        # raw elevations. Do not use the archived start and stop index arrays.
        total, after, locked, locked_after = 0, 0, 0, 0
        gap = []
        z = data["z_in"]
        future = data["z_pred_in"]
        for w in range(z.shape[2]):
            lo, hi = [], []
            warmed_up = True
            for j, (motion, off_lo, off_hi) in enumerate(measured):
                seq = -motion["heave"]
                rows = np.lib.stride_tricks.sliding_window_view(seq, 16)
                matches = np.flatnonzero((rows == z[-16:, j, w]).all(1))
                check(len(matches) == 1)
                now = int(matches[0] + 15)
                first = now + 1 - z.shape[0]
                stop = now + future.shape[0]
                check(first >= 199 and stop <= 2700)
                check(np.array_equal(seq[first : now + 1], z[:, j, w]))
                check(np.array_equal(seq[now:stop], future[:, j, w]))
                check(stable[j][first:stop].size > 0)
                warmed_up = warmed_up and bool(stable[j][first:stop].all())
                stamps = motion["time_stamp"]
                check(np.all(np.diff(stamps[first:stop]) > 0))
                check(int(stamps[now + 25] - stamps[now]) == 5_000_000)
                lo.append(int(stamps[now]) + off_lo)
                hi.append(int(stamps[now]) + off_hi)
            for a, b in zip(lo, hi, strict=True):
                shortest = a + 5_000_000 - max(hi)
                longest = b + 5_000_000 - max(lo)
                gap.append((shortest, longest))
                check(longest < -500_000 or shortest > 500_000)
                total += 1
                after += int(longest < 0)
                locked += int(warmed_up)
                locked_after += int(warmed_up and longest < 0)
        results.append(
            dict(
                example=number,
                targets=total,
                later_input=after,
                stabilized=locked,
                stabilized_later_input=locked_after,
                lead_envelope_us=[min(i for i, _ in gap), max(j for _, j in gap)],
            )
        )
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    print(json.dumps(measure(parser.parse_args().raw), indent=2))
