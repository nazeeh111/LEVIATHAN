"""Tight tolerance at the best numerical grid proposal after the first exclusion."""

import json

from certify import check
from menus import HERE, UNIT
from redeploy import bounds
from site_table import generate


def verify():
    search = json.loads((HERE / "first-placement.json").read_text())
    p = search["full"]["point"]
    menu = json.loads((HERE / "menus.json").read_text())
    check(p == [333, 390] and search["positions"] == 74112, "different search")
    table = generate(*p).splitlines()[1:]
    readings = [bounds(r.split(",")[1]) for r in table]
    force_a = [i for i, r in enumerate(menu["loss"]["B"]) if r[1] >= 8 * UNIT or i == 152]
    force_b = [i for i, r in enumerate(menu["loss"]["A"]) if r[1] >= 8 * UNIT]
    check(not set(force_a).intersection(force_b), "uncovered world")
    distance, a, b = min(
        (max(readings[i][0] - readings[j][1], readings[j][0] - readings[i][1]), i, j)
        for i in force_a
        for j in force_b
    )
    check(distance == 1002058 and a == 16 and b == 1, "unexpected bottleneck")
    check(
        menu["loss"]["B"][a][0] >= 8 * UNIT and menu["loss"]["A"][b][0] >= 8 * UNIT,
        "missing failure",
    )
    upper = max(readings[a][1], readings[b][1]) - min(readings[a][0], readings[b][0])
    check(upper <= 1002060, "insufficient tightness")
    return dict(
        status="passed",
        point=p,
        conflicts=len(force_a) * len(force_b),
        limiting=[a, b],
        twice_radius_lower_um=distance,
        twice_radius_upper_um=upper,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True))
