"""Enclose a high-rate reference trace for the blind sampling experiment."""

from __future__ import annotations

import hashlib
import json

from certify import AMP, S, add, check, divide, enc, fixed_text, mul, neg, rotate, total
from decision import HERE, bit
from repair import programs
from retiming import waves
from site_table import reduced

HZ = 512
SCALE = 10**9


def sampled_height(trace):
    # The reported series has at most 1 nm of numerical error.
    check(min(map(abs, trace)) > 1, "uncertain sign")
    ups = [i for i in range(1, len(trace)) if trace[i - 1] < 0 < trace[i]]
    h = max(max(trace[i:j]) - min(trace[i:j]) for i, j in zip(ups[:-1], ups[1:], strict=True))
    return [h - 2, h + 2]


def generate():
    word, x, y = 296, 288, -240
    src = HERE / "modes.json"
    table = HERE / "decision.json"
    modes = list(waves(json.loads(src.read_text())["modes"]))
    delays = programs(json.loads(table.read_text())["commands"])["A67"]
    phase = []
    advances = []
    terms = []
    for j, ((kx, ky, w, angle), delay) in enumerate(zip(modes, delays, strict=True)):
        amplitude = mul(AMP, reduced(mul(ky, enc(y - 72 + 144 * bit(word, j))))[0])
        start = add(add(angle, mul(kx, enc(x))), mul(w, enc(delay + 18)))
        c, s = reduced(start)
        phase.append((mul(amplitude, c), mul(amplitude, s)))
        advances.append(reduced(neg(divide(w, HZ))))
        terms.append(mul((0, max(map(abs, amplitude))), mul(w, w)))
    levels = []
    for i in range(36 * HZ + 1):
        lo, hi = total(v[0] for v in phase)
        nm = ((lo + hi) * SCALE + S) // (2 * S)
        check((nm - 1) * S <= lo * SCALE <= hi * SCALE <= (nm + 1) * S, "uncertain elevation")
        levels.append(nm)
        if i < 36 * HZ:
            phase = [rotate(p, q) for p, q in zip(phase, advances, strict=True)]
    heights = {
        str(f): sampled_height(levels[:: HZ // f]) for f in [8, 16, 32, 64, 128, 256, 512]
    }
    check(
        heights["8"] == heights["16"] == heights["32"]
        and heights["32"][1] < 8 * SCALE < heights["64"][0],
        "sampling contrast",
    )
    return dict(
        status="passed",
        modes=hashlib.sha256(src.read_bytes()).hexdigest(),
        schedules=hashlib.sha256(table.read_bytes()).hexdigest(),
        word=word,
        site_m=[x, y],
        command="A67",
        hz=HZ,
        start_s=-18,
        stop_s=18,
        curvature=fixed_text(total(terms)[1], S, 6),
        error_nm=1,
        sampled_nm=heights,
        elevation_nm=levels,
    )


if __name__ == "__main__":
    print(json.dumps(generate(), sort_keys=True, separators=(",", ":")))
