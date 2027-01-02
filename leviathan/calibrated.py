"""Export the installation tables after the independent 920/A1 stress veto."""

from __future__ import annotations

from . import planner, remedy
from .evidence import CHECKS
from .records import read

EXAMPLES = {
    "tight-54": "balanced-five",
    "tight-53": "precise-five",
    "checked-seven": "extended-seven",
    "loose-54": "balanced-five",
}


def example(name):
    if name not in EXAMPLES:
        raise ValueError("Unknown calibration")
    template = EXAMPLES[name]
    proof = read(CHECKS / "calibration.json")
    lines = remedy.example(template).splitlines()
    columns = lines[0].split(",")
    if name.startswith("tight-"):
        fix = proof["layouts"][remedy.INSTALLATION[template]]
        for w, (lo, hi) in zip(proof["pair"], fix["levels_um"], strict=True):
            row = lines[w + 1].split(",")
            row[columns.index("read:G2")] = planner.decimal(lo) + ".." + planner.decimal(hi)
            lines[w + 1] = ",".join(row)
    row = lines[921].split(",")
    if row[0] != "920":
        raise ValueError("Unexpected world order")
    row[columns.index("loss:A1")] = "8"
    lines[921] = ",".join(row)
    return "\n".join(lines) + "\n"
