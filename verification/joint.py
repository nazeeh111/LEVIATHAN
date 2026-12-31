"""Verify one six-sensor layout across both 628-site control menus."""

from __future__ import annotations

import hashlib
import json

from array_limit import inspect_panel
from certify import check
from co_design import baseline
from menus import HERE
from repair import allowed

SITES = [[-276, 231], [-405, 318], [-45, 402], [-495, 510], [174, 132], [279, 372]]


def verify():
    old = baseline()
    original = json.loads((HERE / "menus.json").read_text())["loss"]["untreated"]
    result = dict(status="passed", sites=SITES)
    for key, file, suffix in [
        ("perfect", "sites-receipt.json", "258"),
        ("single", "single-pair.json", "1"),
        ("dual", "co-design.json", "2"),
    ]:
        path = HERE / file
        data = json.loads(path.read_text())
        hits = {"untreated": old, **data["hits"]}
        inner = {"untreated": original, **data["inner_um"]}
        names = ["A" + suffix, "B" + suffix, "untreated"]
        viable = allowed(inner, hits, names, 1)
        optimistic = allowed(inner, hits, names, 0)
        check(all(viable), "missing option")
        pair = [viable[w] for w in (128, 384)]
        common = [a for a in names if a in pair[0] and a in pair[1]]
        entry = dict(
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(), pair=pair, common=common
        )
        if key == "perfect":
            check(not set(optimistic[128]) & set(optimistic[384]), "not a true obstruction")
        else:
            panel = inspect_panel(SITES, viable)
            check(common, "the hard pair still disagrees")
            for field in ("conflicts", "twice_open_um", "limiting"):
                entry[field] = panel[field]
            if "levels_um" in result:
                check(result["levels_um"] == panel["levels_um"], "different positions")
            result["levels_um"] = panel["levels_um"]
        result[key] = entry
    return result


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
