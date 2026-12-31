"""Independent standard-library count of repeated extrema in unmodified WAFO records."""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent


def count(rows):
    finite = [z for z in rows if z is not None]
    upper = max(finite)
    lower = min(finite)
    locations = {}
    for level, code in (("high", upper), ("low", lower)):
        runs = []
        i = 0
        for value, chunk in itertools.groupby(rows):
            width = sum(1 for _ in chunk)
            i += width
            if value == code:
                runs.append((width, i - 1))
        times = [p for _, p in runs]
        closed = [p for p in times if p != len(rows) - 1 and rows[p + 1] is not None]

        def grid(ids):
            if len(ids) < 3:
                return None
            period = math.gcd(*(t - ids[0] for t in ids[1:]))
            return None if period < 2 else dict(samples=period, phase=ids[0] % period)

        locations[level] = dict(
            samples=sum(w for w, _ in runs),
            runs=len(runs),
            censored=len(times) - len(closed),
            spacing=grid(times),
            closed_spacing=grid(closed),
            first_ends=times[:16],
            touching_hits=0,
        )
    waves = hits = 0
    for ok, group in itertools.groupby(rows, key=lambda x: x is not None):
        if not ok:
            continue
        part = list(group)
        cuts = [i for i in range(1, len(part)) if part[i] > 0 >= part[i - 1]]
        for a, b in itertools.pairwise(cuts):
            waves += 1
            wave = part[a:b]
            if max(wave) - min(wave) >= 13600000000:
                hits += 1
                locations["high"]["touching_hits"] += int(upper in wave)
                locations["low"]["touching_hits"] += int(lower in wave)
    gaps = []
    offset = 0
    for missing, part in itertools.groupby(rows, key=lambda x: x is None):
        n = sum(1 for _ in part)
        if missing:
            gaps.append([offset, offset + n])
        offset += n
    return dict(
        gaps=gaps,
        rows=len(rows),
        missing=len(rows) - len(finite),
        waves=waves,
        hits=hits,
        **locations,
    )


def inspect(raw):
    sources = HERE.parent / "laser-sources.json"
    if not sources.exists():
        sources = HERE.parent / "leviathan/laser-sources.json"
    manifest = json.loads(sources.read_text())
    result = {}
    for name, step in (("gfaks89.dat", 400000000), ("sea.dat", 250000000)):
        f = raw / name
        if f.is_symlink() or not f.is_file() or f.stat().st_size != manifest[name]["bytes"]:
            raise ValueError("Wrong raw file")
        data = f.read_bytes()
        if hashlib.sha256(data).hexdigest() != manifest[name]["sha256"]:
            raise ValueError("Wrong file digest")
        series = []
        previous = None
        for line in data.decode("ascii").splitlines():
            t, x = map(Decimal, line.split())
            tick = t * 10**9
            if previous is not None and tick - previous != step:
                raise ValueError("The observed clock is irregular")
            previous = tick
            series.append(None if x.is_nan() else int(round(x * 10**9)))
        result[name] = count(series)
    return result


if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1])), sort_keys=True, separators=(",", ":")))
