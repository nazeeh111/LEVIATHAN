"""Rebuild the trigger sets and compare both numerical grids without the solver."""

from __future__ import annotations

import argparse
import json
from decimal import Decimal
from pathlib import Path

if __package__:
    from . import neighborhood, transfer
else:
    import neighborhood
    import transfer


@neighborhood.exact_decimals
def cells(pair):
    values = [format(Decimal(x) / 10**6, "f") for x in pair]
    return values[0] if values[0] == values[1] else "..".join(values)


def table(base, number="2", veto="coarse"):
    """Rebuild intervals with no vetoes, only the coarse set or both grids."""
    transfer.require(
        number in ("1", "2") and veto in ("coarse", "both", "none"), "Unknown menu"
    )
    menu = transfer.read("co-design.json" if number == "2" else "single-pair.json")
    initial = transfer.read("continuous-receipt.json")["hits"]["untreated"]
    outer = transfer.read("sites-receipt.json")["extra"]["untreated"]
    pilots = transfer.read("joint-receipt.json")["levels_um"]
    loss = {"untreated": transfer.read("menus.json")["loss"]["untreated"], **menu["inner_um"]}
    failed = {
        (r["word"], r["command"]) for r in base["coarse"] if r["inner"] >= 8 or r["added"]
    }
    triggers = sorted(w for w, k in failed if k == "B2")
    transfer.require(triggers == [4, 846], "Different trigger selection")
    if veto == "both":
        failed.update(
            (r["word"], r["command"]) for r in base["fine"] if r["inner"] >= 8 or r["added"]
        )
    elif veto == "none":
        failed.clear()
    lines = [
        f"world,read:P1,read:P2,read:P3,read:P4,read:P5,read:P6,loss:A{number},loss:B{number},loss:Unchanged"
    ]
    for w in range(1024):
        row = [str(w), *(cells(level[w]) for level in pilots)]
        allowed = set(initial.get(str(w), []))
        for j, item in enumerate(outer):
            if w in item["exposed"]:
                allowed.add(j + 625)
        for key in ("A" + number, "B" + number, "untreated"):
            lo, hi = loss[key][w]
            if (w, key) in failed or (
                key != "untreated"
                and any(i not in allowed for i in menu["hits"][key].get(str(w), []))
            ):
                lo, hi = max(8000000, lo), max(8000000, hi)
            row.append(cells((lo, hi)))
        lines.append(",".join(row))
    return "\n".join(lines) + "\n"


def check_design(base, report):
    check = transfer.require
    specs = report["design"]
    check(
        specs["options"] == dict(cases=["4", "846"], by=0, error="0.55", limit="8", missing=0),
        "Incorrect settings",
    )
    checked = neighborhood.verify(table(base), specs)
    check(
        checked == dict(status="verified", worlds=13, actions=["A2"]), "Incorrect fixed action"
    )
    check(
        report["source"] == transfer.sources()
        and report["joint"] == transfer.digest(transfer.HERE / "joint-receipt.json"),
        "Different sensor or solver",
    )
    check(
        report["methods"]
        == {
            k: transfer.digest(transfer.SOURCE / (k + ".py"))
            for k in ("ambiguity", "neighborhood", "planner", "survey_menu")
        },
        "Different procedure",
    )
    worlds = [int(w) for w in specs["worlds"]]
    origin = {96: base["jobs"], 144: transfer.refine(base["coarse"])}
    moves = [[n, w, k] for n in (96, 144) for w in worlds for k in ("untreated", "A2")]
    reuse = [m for m in moves if m[1:] in origin[m[0]]]
    fresh = [m for m in moves if m not in reuse]
    unknown = [w for w in worlds if [w, "untreated"] not in base["jobs"]]
    check(
        reuse == report["reuse"]
        and len(reuse) == 10
        and fresh == report["extra"]
        and len(fresh) == 42
        and len(unknown) == 9,
        "Field reuse changed",
    )
    # Check the individual sets as well as their union. An action can
    # cover one set without covering the other.
    _, names, states = neighborhood.parse(table(base))
    for trigger, expected in [("4", ["A2"]), ("846", ["A2", "Unchanged"])]:
        selected = set(specs["neighborhoods"][trigger])
        allowed = [
            action
            for i, action in enumerate(names)
            if all(losses[i][1] < 8 for w, _, losses in states if w in selected)
        ]
        check(allowed == expected, "Individual trigger options changed")
    return worlds, unknown


def verify(previous=None, fields=None):
    check = transfer.require
    base = transfer.read("guarded.json")
    data = transfer.read("ambiguity.json")
    worlds, extra = check_design(base, data)
    jobs = [[w, k] for w in worlds for k in ("untreated", "A2")]
    results = {}
    if fields:
        local = json.loads((fields / "plan.json").read_text())
        check(
            local == {k: v for k, v in data.items() if k not in ("coarse", "fine")},
            "Local design differs",
        )
    for grid, key in ((96, "coarse"), (144, "fine")):
        rows = data[key]
        summary = transfer.audit_rows(rows, jobs)
        reused = {(w, k) for n, w, k in data["reuse"] if n == grid}
        for row in rows:
            if (row["word"], row["command"]) in reused:
                check(row in base[key], "Different reused result")
        if fields:
            check(
                transfer.replay(
                    fields, data["source"], grid, jobs, previous=previous, reuse=reused
                )
                == rows,
                "Different trigger replay",
            )
        group = transfer.audit_rows(
            [r for r in rows if r["word"] in extra], [j for j in jobs if j[0] in extra]
        )
        results[key] = dict(all=summary, extension=group)
    return dict(
        sha256=transfer.digest(transfer.HERE / "ambiguity.json"),
        reference=transfer.digest(transfer.HERE / "guarded.json"),
        extension=extra,
        **results,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path)
    parser.add_argument("--fields", type=Path)
    args = parser.parse_args()
    if bool(args.base) != bool(args.fields):
        parser.error("Pass both field directories or neither")
    print(json.dumps(verify(args.base, args.fields), sort_keys=True, separators=(",", ":")))
