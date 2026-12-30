"""One sign bit at initialization. Uses the checked menu of range intervals.

First regenerate verification/menus.json with menus.py and compare it. This
reader also encloses two unidentified seas, including an over-threshold
complete wave, and checks a joint tolerance for unmodeled input variations.
"""

import hashlib
import json

from certify import AMP, S, check, enc, fixed_text, mul, total, wave_bounds
from decision import ERR, HERE, SQUARE, WORLDS, spatial, traces, waves
from menus import UNIT, pilot

SENSOR = (336, 408, -75)


def verify():
    inputs = HERE / "modes.json"
    menu_path = HERE / "menus.json"
    menu = json.loads(menu_path.read_text())
    modes = list(waves(json.loads(inputs.read_text())["modes"]))
    check(menu["modes"] == hashlib.sha256(inputs.read_bytes()).hexdigest(), "modes changed")
    commands = (HERE / "decision.json").read_bytes()
    check(menu["schedules"] == hashlib.sha256(commands).hexdigest(), "commands changed")
    rule = json.loads(commands)["rules"]["260"]
    check(set(rule["choose"]) == {"A", "B"}, "menu changed")
    x, y, time = SENSOR
    levels = pilot(modes, y, time, x)
    loss = menu["loss"]
    check(len(levels) == WORLDS and menu["unit"] == UNIT, "pilot dimensions")

    # If one command is not certified, the reading must reliably lead to the other.
    a = min((lo, i) for i, (lo, _) in enumerate(levels) if loss["B"][i][1] >= 8 * UNIT)
    b = max((hi, i) for i, (_, hi) in enumerate(levels) if loss["A"][i][1] >= 8 * UNIT)
    check(a[0] > 559800 and b[0] < -559800, "insufficient zero-cut separation")
    check(min(loss["B"][a[1]][0], loss["A"][b[1]][0]) >= 8 * UNIT, "necessity not checked")

    def coverage(error, threshold):
        combinations = []
        for i, (lo, hi) in enumerate(levels):
            if hi + error >= threshold:
                combinations.append((loss["A"][i][1], i, "A"))
            if lo - error <= threshold:
                combinations.append((loss["B"][i][1], i, "B"))
        high, world, action = max(combinations)
        check(high < 8 * UNIT, "unprotected reading")
        return dict(
            error_um=error,
            threshold_um=threshold,
            checked=len(combinations),
            upper_um=high,
            world=world,
            action=action,
        )

    # The threshold cuts an interval between rows 1 and 16. Their distinct
    # required actions also bound every possible rule at this one sensor.
    zero = coverage(550000, 0)
    tuned = coverage(571750, -11944)
    bound = levels[a[1]][1] - levels[b[1]][0]
    check(bound <= 1143520 and levels[a[1]][1] <= 559816, "wrong contact bracket")

    # A single common pilot report cannot identify the untreated wave class.
    shared = 630110
    for i in (0, 30):
        lo, hi = levels[i]
        check(max(shared - lo, hi - shared) <= 1000, "pilot report distinguishes the seas")
    clock = traces(modes, [0] * 48)
    center = spatial(modes, 0, 0)[:, 0, :]
    water = (clock * center).sum(axis=(1, 2))
    height = wave_bounds([[int(v)] for v in water], ERR)
    check(height[0] > 8 * SQUARE and loss["untreated"][30][1] < 8 * UNIT, "ambiguous event")
    for i in (532, 271):
        lo, hi = levels[i]
        check(max(-110058 - lo, hi + 110058) <= 39, "shared range report")
    check(
        loss["untreated"][532][0] >= 8 * UNIT and loss["untreated"][271][1] < 8 * UNIT,
        "range labels",
    )

    # Uniform derivative bounds over all words, points and clock errors.
    rate = [total(mul(AMP, mode[j]) for mode in modes) for j in range(3)]
    location = mul(enc("0.03"), (rate[0][0] + rate[1][0], rate[0][1] + rate[1][1]))
    timing = mul(enc("0.003"), rate[2])
    extra = enc("0.005")
    reading_error = total([location, timing, extra, enc("0.50")])[1]
    check(reading_error * UNIT < min(a[0], -b[0]) * S, "joint sensing allowance")
    reach = coverage(-(-reading_error * UNIT // S), 0)
    change = total([extra, mul(enc("0.00025"), rate[2])])[1]
    combined = reach["upper_um"] * (S // UNIT) + 2 * change
    check(combined < 8 * S, "joint replay allowance")

    return dict(
        status="passed",
        menu_sha256=hashlib.sha256(menu_path.read_bytes()).hexdigest(),
        sensor=SENSOR,
        levels_um=levels,
        zero=zero,
        tuned=tuned,
        bottleneck=[a[1], b[1]],
        zero_failure_um=levels[a[1]][1] + 1,
        twice_contact_upper_um=bound,
        shared_um=shared,
        wave_0_lower_m=fixed_text(height[0], SQUARE, 6, False),
        wave_30_upper_um=loss["untreated"][30][1],
        continuous=dict(
            rates=[fixed_text(z[1], S) for z in rate],
            effective_m=fixed_text(reading_error, S),
            checked=reach["checked"],
            nominal_upper_um=reach["upper_um"],
            upper_m=fixed_text(combined, S),
        ),
    )


if __name__ == "__main__":
    print(json.dumps(verify(), separators=(",", ":"), sort_keys=True))
