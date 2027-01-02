"""Enumerate the groups the remaining four sensors cannot resolve.

Use the action columns rebuilt from the two older menus. The location
experiment may then evaluate G1 alone for every still relevant group.
"""

import itertools
import json

import numpy as np

if __package__:
    from . import obligations, panel, transfer
else:
    import obligations
    import panel
    import transfer


def verify():
    require = transfer.require
    launch = transfer.read("five-gauges.json")
    revised = launch["layouts"]["revised"]
    after = transfer.read("relocation.json")
    levels = np.array(revised["levels_um"], dtype=np.int64)
    viability = obligations.permitted()[1]
    viability[114] = viability[114] - {"A1"}
    blocks = {}
    for word, actions in enumerate(viability):
        denied = frozenset(i for i, key in enumerate(obligations.NAMES) if key not in actions)
        if denied:
            blocks.setdefault(denied, []).append(word)
    required = []
    counts = [0] * 4
    tests = 0
    for family in panel.minimal_covers(blocks, 5):
        rows = np.asarray(list(itertools.product(*(blocks[g] for g in family))), dtype=np.int64)
        require(2 <= rows.shape[1] <= 5, "Unexpected group size")
        counts[rows.shape[1] - 2] += len(rows)
        for station in levels[1:]:
            rows = rows[station[rows, 0].max(axis=1) - station[rows, 1].min(axis=1) <= 1100000]
            if not len(rows):
                break
        required.extend(sorted(r) for r in rows.tolist())
        tests += 1
    require(counts == after["evaluations"]["conservative"]["counts"], "Action counts")
    require(
        len(required) == 434 and len(set(map(tuple, required))) == 434, "Residual conflicts"
    )
    check = {}
    for key in ("original", "near", "demonstration"):
        first = levels[0] if key == "original" else after["first_levels_um"][key]
        gaps = [max(first[w][0] for w in r) - min(first[w][1] for w in r) for r in required]
        bad = sorted(r for gap, r in zip(gaps, required, strict=True) if gap <= 1100000)
        require(
            bad == after["evaluations"]["conservative"][key]["blocked"], "Different decision"
        )
        check[key] = int(min(gaps))
    return dict(
        groups=sorted(required),
        minima=check,
        patterns=tests,
        source=transfer.digest(transfer.HERE / "relocation.json"),
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
