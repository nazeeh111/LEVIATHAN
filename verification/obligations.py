"""Reconstruct the compulsory reports and their matched cubic replay.

Run with --fields to recalculate every public diagnostic from the full
simulation records. Without them, validate the released comparisons.
"""

import argparse
import itertools
import json
from pathlib import Path

if __package__:
    from . import ambiguity, panel, transfer
else:
    import ambiguity
    import panel
    import transfer

NAMES = ("A1", "B1", "A2", "B2", "untreated")
RADIUS = 550000
INPUTS = {
    "menus": "menus",
    "continuous": "continuous-receipt",
    "sites": "sites-receipt",
    "single_pair": "single-pair",
    "co_design": "co-design",
    "control_check": "control-check",
    "five": "five-gauges",
    "ambiguity": "ambiguity",
    "guarded": "guarded",
}
require = transfer.require


def permitted():
    # Rebuild each older menu separately. Only their loss columns are reused.
    base = transfer.read("guarded.json")

    def losses(code):
        return panel.parse(ambiguity.table(base, code, "both"))[2]

    columns = []
    for i, (first, second) in enumerate(zip(losses("1"), losses("2"), strict=True)):
        require(first[0] == second[0] == str(i), "Missing action row")
        require(first[2][2] == second[2][2], "Different unchanged losses")
        columns.append(first[2][:2] + second[2])
    return [
        [
            frozenset(k for k, v in zip(NAMES, row, strict=True) if v[side] < 8)
            for row in columns
        ]
        for side in (0, 1)
    ]


def select():
    levels = transfer.read("five-gauges.json")["layouts"]["revised"]["levels_um"]
    liberal, strict = permitted()
    require(len(levels) == 5 and len(liberal) == 1024, "Incomplete level table")
    found = {}
    for size in (1, 2):
        for core in itertools.combinations(range(1024), size):
            opts = frozenset.intersection(*(liberal[w] for w in core))
            if len(opts) != 1:
                continue
            key = next(iter(opts))
            if any(key not in strict[w] for w in core):
                continue
            if key in found and found[key][0] < size:
                continue
            # Intersect the guaranteed report intervals, contracting for
            # outward rounding first. A tie at an endpoint remains possible.
            lo = [max(site[w][1] for w in core) - RADIUS for site in levels]
            hi = [min(site[w][0] for w in core) + RADIUS for site in levels]
            width = min(upper - lower for lower, upper in zip(lo, hi, strict=True))
            if width < 0:
                continue
            point = [(upper + lower) // 2 for lower, upper in zip(lo, hi, strict=True)]
            candidate = (size, 2 * RADIUS - width, core, point)
            if key not in found or candidate < found[key]:
                found[key] = candidate
    require(set(found) == set(NAMES), "Action no longer compulsory")
    cases = []
    for key in NAMES:
        _, span, core, point = found[key]
        compatible = [
            w
            for w in range(1024)
            if all(
                site[w][0] - RADIUS <= v <= site[w][1] + RADIUS
                for site, v in zip(levels, point, strict=True)
            )
        ]
        require(set(core) <= set(compatible), "Missing witness")
        for choices in (strict, liberal):
            require(
                frozenset.intersection(*(choices[w] for w in compatible)) == {key},
                "Action changed",
            )
        cases.append(
            dict(
                command=key,
                witness=list(core),
                span_um=span,
                report_um=point,
                worlds=compatible,
            )
        )
    return cases


def verify(fields=None):
    result = transfer.read("forced.json")
    require(result["source"] == transfer.sources(), "Different propagation model")
    require(
        result["methods"]
        == {k: transfer.digest(transfer.SOURCE / (k + ".py")) for k in ("forced", "placement")},
        "Different planning code",
    )
    require(
        result["inputs"]
        == {k: transfer.digest(transfer.HERE / (name + ".json")) for k, name in INPUTS.items()},
        "Trial inputs changed",
    )
    cases = select()
    require(cases == result["cases"], "Different compulsory report")
    demanded = {(w, row["command"]) for row in cases for w in row["worlds"]}
    jobs = sorted(
        demanded | {(w, transfer.HOLD) for w, _ in demanded},
        key=lambda r: (r[0], r[1] != transfer.HOLD, r[1]),
    )
    require(len(demanded) == 16 and len(jobs) == 27, "Unexpected case count")
    expected = [[n, w, k] for n in (96, 144) for w, k in jobs]
    require(result["jobs"] == expected, "Changed trial order")
    previous = [transfer.read(name) for name in ("guarded.json", "ambiguity.json")]
    seen = []
    scores = {}
    for n, label in [(96, "coarse"), (144, "fine")]:
        rows = result[label]
        transfer.audit_rows(rows, [list(j) for j in jobs])
        if fields is not None:
            compare = transfer.replay(fields, result["source"], n, jobs)
            require(rows == compare, "Mismatch with full field values")
        lookup = {(r["word"], r["command"]): r for r in rows}
        old = {(r["word"], r["command"]): r for study in previous for r in study[label]}
        for w, k in jobs:
            if (w, k) in old:
                require(lookup[w, k] == old[w, k], "Overlapping trial changed")
                seen.append([n, w, k])
        marks = []
        for item in cases:
            key = item["command"]
            for w in item["worlds"]:
                r = lookup[w, key]
                marks.append(
                    dict(
                        word=w,
                        command=key,
                        prior=(w, key) in old,
                        passed=r["inner"] < 8 and not r["added"],
                        existing=len(set(r["high"]) - set(r["added"])),
                        new=len(r["added"]),
                        inner=r["inner"],
                        maximum=r["wide_max"],
                    )
                )
        scores[label] = dict(
            tested=len(marks),
            passed=sum(r["passed"] for r in marks),
            max_drift=max(abs(r["drift"]) for r in rows),
            discrepancy=max(r["discrepancy"] for r in rows),
            cases=marks,
        )
    require(result["prior"] == seen and len(seen) == 14, "Changed overlap")
    agreement = sum(
        a["passed"] == b["passed"]
        for a, b in zip(scores["coarse"]["cases"], scores["fine"]["cases"], strict=True)
    )
    return dict(
        sha256=transfer.digest(transfer.HERE / "forced.json"),
        overlap=len(seen),
        fields=len(expected),
        agreement=agreement,
        **scores,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fields", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.fields), sort_keys=True, separators=(",", ":")))
