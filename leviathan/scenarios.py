"""Reproducible inputs to the decision designer. No raw field records."""

from __future__ import annotations

from .evidence import CHECKS
from .planner import UNIT, decimal
from .records import read

EXAMPLES = (
    "sign",
    "tank",
    "tank250",
    "mixed",
    "mixed250",
    "resonance",
    "bands",
    "drift",
    "trials",
    "refined",
)


def cell(pair):
    low, high = pair
    return decimal(low) if low == high else decimal(low) + ".." + decimal(high)


def tank(menu, cap="260", uncertainty=None):
    """All six pilot readings arrive between 15 and 45 seconds after startup."""
    keys = ("60", "66", "42", "126", "138", "72")
    commands = "AB" if cap == "260" else "BCD"
    if menu["unit"] != UNIT or cap not in ("260", "250"):
        raise ValueError("Unrecognized scale or menu")
    pilots = menu["pilots"]
    readings = (
        uncertainty["envelopes"]
        if uncertainty is not None
        else {key: pilots[key]["values"] for key in keys}
    )
    lines = [
        ",".join(
            [
                "world",
                *(f"read:Y{k}:1:{75 + pilots[k]['time']}" for k in keys),
                *("loss:" + k for k in commands),
            ]
        )
    ]
    for w in range(menu["worlds"]):
        lines.append(
            ",".join(
                [
                    str(w),
                    *(cell(readings[key][w]) for key in keys),
                    *(cell(menu["loss"][key][w]) for key in commands),
                ]
            )
        )
    return "\n".join(lines) + "\n"


def resonance():
    """Enclose unit-force steady responses with integer square roots."""
    from math import isqrt

    lines = [
        "world,read:Start:1:0,read:Early:3:2,read:Middle:2:3,read:Late:1:6,"
        "loss:Low,loss:Mid,loss:High"
    ]
    # Sensors measure applied force at 0, pi/3, pi/2, pi, in units of pi/6.
    for freq, readings in enumerate(("1,0.5,0,-1", "1,-0.5,-1,1", "1,-1,0,-1"), 1):
        losses = []
        for setting in (1, 2, 3):
            denom = (25 * (setting**2 - freq**2)) ** 2 + (setting * freq) ** 2
            m = (25 * UNIT) ** 2
            lo = isqrt(m // denom)
            hi = lo if lo**2 * denom == m else lo + 1
            losses.append(cell([lo, hi]))
        lines.append(",".join([f"Drive {freq}", readings, *losses]))
    return "\n".join(lines) + "\n"


def startup(menu, sign):
    levels = sign["levels_um"]
    lines = ["world,read:Start,loss:A,loss:B"]
    for w, (r, a, b) in enumerate(
        zip(levels, menu["loss"]["A"], menu["loss"]["B"], strict=True)
    ):
        lines.append(",".join((str(w), cell(r), cell(a), cell(b))))
    return "\n".join(lines) + "\n"


def example(name):
    if name not in EXAMPLES:
        raise ValueError("Unknown design example")
    if name == "sign":
        return startup(read(CHECKS / "menus.json"), read(CHECKS / "sign-receipt.json"))
    if name in ("bands", "drift"):
        return read(CHECKS / "structure.json")[name]
    if name == "refined":
        return read(CHECKS / "refinement.json")["table"]
    if name == "trials":
        return read(CHECKS / "transfer-study.json")["test"]
    if name == "resonance":
        return resonance()
    mixed = read(CHECKS / "pilot-boxes.json") if name.startswith("mixed") else None
    return tank(read(CHECKS / "menus.json"), "250" if name.endswith("250") else "260", mixed)
