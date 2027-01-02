"""New decision tables after the failed A1 replay. Preserve the previous study."""

from __future__ import annotations

from . import placement
from .evidence import CHECKS
from .records import read
from .scenarios import cell

LAYOUTS = {"fault-five": None, "near-five": "near", "moved-five": "demonstration"}


INSTALLATION = {
    "precise-five": "precise",
    "balanced-five": "balanced",
    "extended-seven": "extended",
}
LAYOUTS.update(INSTALLATION)
LAYOUTS["patch-five"] = "demonstration"


def example(name, checks=None):
    if name not in LAYOUTS:
        raise ValueError("Unknown move")
    if checks is None:
        checks = placement.study()
        checks["relocation"] = read(CHECKS / "relocation.json")
    which = LAYOUTS[name]
    levels = list(checks["five"]["layouts"]["revised"]["levels_um"])
    if name in INSTALLATION:
        data = checks.get("setup")
        if data is None:
            data = read(CHECKS / "setup-error.json")
        levels = data["layouts"][which]["levels_um"]
    elif which:
        levels[0] = checks["relocation"]["first_levels_um"][which]
    scores = placement.costs(checks, True)
    scores[114][0] = [placement.LIMIT, placement.LIMIT]
    if name in INSTALLATION or name == "patch-five":
        scores[112][2] = [placement.LIMIT, placement.LIMIT]
    names = [f"read:G{i + 1}" for i in range(len(levels))]
    lines = [
        ",".join(
            ["world", *names, "loss:A1", "loss:B1", "loss:A2", "loss:B2", "loss:Unchanged"]
        )
    ]
    for w, loss in enumerate(scores):
        lines.append(",".join([str(w), *(cell(s[w]) for s in levels), *map(cell, loss)]))
    return "\n".join(lines) + "\n"
