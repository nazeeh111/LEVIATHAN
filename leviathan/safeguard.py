"""Report decisions with explicit constraints derived from matched counterfactuals."""

from __future__ import annotations

from .evidence import CHECKS
from .records import read
from .scenarios import cell

OPTIONS = {"fixed": (0,), "retain": (0, 1, 2), "relocate": (5, 6)}
NAMES = ("Original", "East", "West", "Test1", "Test2", "Northwest", "Northeast")


def render(name, menu, sign, cover, reposition):
    chosen = OPTIONS[name]
    readings = [sign["levels_um"], cover["levels_um"], *reposition["levels_um"]]
    lines = [
        ",".join(
            [
                "world",
                *["read:" + NAMES[i] for i in chosen],
                "loss:A",
                "loss:B",
                "loss:Unchanged",
            ]
        )
    ]
    for i in range(menu["worlds"]):
        exclusions = reposition["veto"].get(str(i), "")
        scores = []
        for k in ("A", "B", "untreated"):
            pair = menu["loss"][k][i]
            if k in exclusions:
                pair = [max(8000000, v) for v in pair]
            scores.append(cell(pair))
        lines.append(",".join([str(i), *(cell(readings[j][i]) for j in chosen), *scores]))
    return "\n".join(lines) + "\n"


def example(name):
    return render(
        name,
        *(
            read(CHECKS / k)
            for k in [
                "menus.json",
                "sign-receipt.json",
                "cover-receipt.json",
                "redeploy-receipt.json",
            ]
        ),
    )
