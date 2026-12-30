"""Physical witnesses for a genuine three-way conflict in a tunable oscillator."""

import json
from fractions import Fraction as F

from certify import PI, S, check, circular, enc, mul, root
from structure import cell

# frequency, amplitude, initial drive phase in half-turns
WORLDS = [("1.44", "1.1", "0.125"), ("1.8", "0.9", "0.06"), ("2.88", "0.9", "-0.125")]
CLOCK = [0, 2, 3, 6]
REPORT = ["0.90", "-0.575", "-0.73"]


def verify():
    rows = []
    for i, data in enumerate(WORLDS, 1):
        v, f, p = map(F, data)
        check(
            F(3, 4) <= v <= F(13, 4) and F(9, 10) <= f <= F(11, 10) and abs(p) <= F(1, 8),
            "parameters",
        )
        values = []
        for j, t in enumerate(CLOCK):
            z = mul(enc(f), circular(mul(PI, enc(t * v / 6 + p)))[0])
            if j < 3:
                lo, hi = enc(REPORT[j])
                check(max(hi - z[0], z[1] - lo) <= S // 4, "incompatible force report")
            values.append(cell(*z))
        bounds = []
        for w in range(1, 4):
            denom = root(enc((w * w - v * v) ** 2 + (F("0.03") * w * v) ** 2))
            lo = enc(f)[0] * S // denom[1]
            hi = -(-enc(f)[1] * S // denom[0])
            check(lo > S if w == i else hi < S, "wrong forced response")
            bounds.append(cell(lo, hi))
        rows.append(dict(parameters=data, force=values, loss=bounds))
    return dict(status="passed", damping="0.015", shared=REPORT, witnesses=rows)


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
