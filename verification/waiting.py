"""Post-test timing analysis of the five-minute Irish comparison.

The release rule is independently checked in tests/test_deadline.py.
Here we recompute the final selected remote *history*, including fallbacks,
and compare it to the saved forecasts' timestamp choices at the full cutoff.
"""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

# Resolve the same modules from an installed wheel and from a source tree.
HERE = Path(__file__).resolve().parent
if (HERE.parent / "leviathan").is_dir():
    sys.path.insert(0, str(HERE.parent))
else:
    sys.path.insert(0, str(HERE.parent.parent))


def check(folder, raw):
    from amets import MANIFEST, read, recent

    from leviathan import deadline

    results = {}
    manifest = json.loads(MANIFEST.read_text())
    for name, record in manifest.items():
        path = raw / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError("Archive mismatch")
        stream = read(path)
        remote = sorted(stream)
        valid = recent(stream)
        site = "amets_a" if record["station"] == "amets_b" else "amets_b"
        with np.load(folder / (site + ".npz"), allow_pickle=False) as packet:
            times = packet["time"].tolist()
            delivered = packet["time_5"].tolist()
            same = packet["time_0"] == packet["time_5"]
        releases = deadline.replay(remote, times, wait=5, minimum_gap=20)
        lags = []
        for t, expected, (sent, j) in zip(times, delivered, releases, strict=True):
            actual = remote[j] if j >= 0 else None
            selected = actual if actual in valid and t + 5 - actual <= 45 else -1
            if selected != expected or not t <= sent <= t + 5 or expected > sent:
                raise ArithmeticError("The early release lost a remote report")
            lags.append(sent - t)
        histogram = Counter(lags)
        results[site] = dict(
            issues=len(times),
            min_gap=min(np.diff(remote).tolist()),
            wait_minutes=dict(sorted(histogram.items())),
            total_wait=int(sum(lags)),
            full_wait=len(times) * 5,
            same_as_fixed=len(lags),
            same_as_immediate=int(same.sum()),
        )
    return dict(
        status="passed",
        assumed_min_gap=20,
        results=results,
        source=hashlib.sha256(Path(deadline.__file__).read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("raw", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.folder, args.raw), indent=2))
