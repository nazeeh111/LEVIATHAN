"""Check eligibility, matched exceedances and refinement without importing the solver.

By default read the public summary. With --fields DIR validate each private
simulation result and recompute the comparison from all 628 values.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent if (HERE.parent / "guard_study.py").exists() else HERE.parent / "leviathan"
ANCHORS = {5, 8, 16, 128, 296, 384, 515}
HOLD = "untreated"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf8"))


def sources():
    files = {
        k: HERE / k
        for k in (
            "launch.json",
            "modes.json",
            "single-pair.json",
            "co-design.json",
            "sites-receipt.json",
            "continuous-receipt.json",
            "menus.json",
            "policy.json",
            "startup.json",
            "adjustment.json",
        )
    }
    files["programs"] = HERE / "decision.json"
    files["experiment"] = SOURCE / "guard_study.py"
    for key in ("launch", "retime", "twins", "euler"):
        files[key] = SOURCE / (key + ".py")
    return {key: digest(file) for key, file in files.items()}


def schedule():
    loss = read("menus.json")["loss"][HOLD]
    pressure = [w for w in range(1024) if loss[w][1] >= 8000000]
    visited = ANCHORS.union({152, 176, 271, 399, 778}, pressure)
    for key, field in (("policy", "runs"), ("startup", "runs"), ("adjustment", "fields")):
        visited.update(record["word"] for record in read(key + ".json")[field])
    available = set(range(1024)) - visited
    outside = sorted(
        available,
        key=lambda i: hashlib.sha256(
            ("leviathan/outside/1:" + str(i)).encode("ascii")
        ).hexdigest(),
    )[:16]
    base = read("continuous-receipt.json")["hits"][HOLD]
    added = read("sites-receipt.json")["extra"][HOLD]
    studies = [read("single-pair.json"), read("co-design.json")]
    jobs = []
    for w in sorted(set(pressure).union(ANCHORS, outside)):
        jobs.append([w, HOLD])
        before = set(base.get(str(w), []))
        before.update(j for j, site in enumerate(added, 625) if w in site["exposed"])
        for j, s in enumerate(studies, 1):
            if j == 1 and w not in ANCHORS:
                continue
            for command in ("A" + str(j), "B" + str(j)):
                if (
                    s["inner_um"][command][w][1] < 8000000
                    and not set(s["hits"][command].get(str(w), [])) - before
                ):
                    jobs.append([w, command])
    return dict(source=sources(), jobs=jobs, pressure=pressure, outside=outside)


def refine(rows):
    keys = {(r["word"], r["command"]) for r in rows if r["word"] in ANCHORS}
    others = [r for r in rows if r["command"] != HOLD and r["word"] not in ANCHORS]
    # 'others' is already in ascending tie order. Python sort is stable.
    for group in (
        sorted(others, key=lambda r: r["inner"], reverse=True),
        sorted([r for r in others if r["added"]], key=lambda r: r["worst"][2], reverse=True),
    ):
        for r in group[:3]:
            keys.add((r["word"], r["command"]))
            keys.add((r["word"], HOLD))
    return [[r["word"], r["command"]] for r in rows if (r["word"], r["command"]) in keys]


def replay(path, source, n, jobs, *, previous=None, reuse=()):
    original = {}
    results = []
    for w, k in jobs:
        directory = previous if (w, k) in reuse else path
        file = directory / f"{n}-{w}-{k}.json"
        require(file.is_file() and not file.is_symlink(), "Missing simulation field")
        packet = json.loads(file.read_text())
        row = packet["value"]
        require((row["grid"], row["word"], row["command"]) == (n, w, k), "Wrong field")
        encoded = json.dumps(
            [source, row], sort_keys=True, allow_nan=False, separators=(",", ":")
        ).encode()
        require(
            packet["source"] == source
            and packet["sha256"] == hashlib.sha256(encoded).hexdigest(),
            "Field fingerprint mismatch",
        )
        values = row["height"]
        require(
            len(values) == 628 and all(math.isfinite(v) and v >= 0 for v in values),
            "Invalid site array",
        )
        if k == HOLD:
            original[w] = values
        old = original[w]
        peak = values.index(max(values))
        high = [i for i, v in enumerate(values) if v >= 8]
        added = [j for j in high if old[j] < 8]
        top = max(added, key=values.__getitem__) if added else None
        results.append(
            dict(
                word=w,
                command=k,
                inner=row["inner"],
                drift=row["drift"],
                discrepancy=row["discrepancy"],
                wide_max=values[peak],
                peak=peak,
                high=high,
                added=added,
                worst=None if top is None else [top, old[top], values[top]],
            )
        )
    return results


def audit_rows(rows, jobs):
    require(
        [[r["word"], r["command"]] for r in rows] == jobs, "Incorrect trial selection or order"
    )
    before = {}
    for r in rows:
        w = r["word"]
        if r["command"] == HOLD:
            before[w] = r
        require(w in before, "Untreated result missing")
        original = before[w]
        high = set(r["high"])
        require(
            r["high"] == sorted(high) and all(type(i) is int and 0 <= i < 628 for i in high),
            "Invalid exposed indices",
        )
        require(r["added"] == sorted(high - set(original["high"])), "Exposures are not matched")
        require(
            all(math.isfinite(r[k]) for k in ("wide_max", "inner", "discrepancy", "drift"))
            and min(r["inner"], r["wide_max"], r["discrepancy"]) >= 0
            and r["discrepancy"] <= 1e-10,
            "Invalid field diagnostics",
        )
        require(
            type(r["peak"]) is int
            and 0 <= r["peak"] < 628
            and (r["wide_max"] >= 8) == bool(high)
            and (not high or r["peak"] in high),
            "Inconsistent maximum",
        )
        require(387 not in high or r["inner"] + 1e-10 >= 8, "Inner observation omitted")
        worst = r["worst"]
        if not r["added"]:
            require(worst is None, "Unexpected peak change")
        else:
            require(
                worst
                and len(worst) == 3
                and type(worst[0]) is int
                and worst[0] in r["added"]
                and worst[1] <= original["wide_max"]
                and (worst[0] != original["peak"] or worst[1] == original["wide_max"])
                and 0 <= worst[1] < 8 <= worst[2] <= r["wide_max"],
                "Invalid paired heights",
            )
            if r["peak"] in r["added"]:
                require(
                    worst[0] == r["peak"] and worst[2] == r["wide_max"], "Wrong new maximum"
                )
    result = {}
    for kind in (HOLD, "1", "2"):
        selected = [r for r in rows if r["command"].endswith(kind)]
        result[kind] = dict(
            count=len(selected),
            inner=sum(r["inner"] >= 8 for r in selected),
            added=sum(bool(r["added"]) for r in selected),
            both=sum(bool(r["added"]) and r["inner"] >= 8 for r in selected),
            any_high=sum(bool(r["high"]) for r in selected),
            passed=sum(not r["added"] and r["inner"] < 8 for r in selected),
        )
    return result


def details(rows, grid, fields=None):
    """Check every newly exposed site, including non-maximal changes."""
    data = read("added-waves.json")
    require(all(r["grid"] in (96, 144) for r in data), "Unexpected resolution")
    entries = [r for r in data if r["grid"] == grid]
    expected = [(r["word"], r["command"], j) for r in rows for j in r["added"]]
    require(
        [(r["word"], r["command"], r["site"]) for r in entries] == expected,
        "Different exposed sites",
    )
    index = {(r["word"], r["command"]): r for r in rows}
    for entry in entries:
        w, k, j = entry["word"], entry["command"], entry["site"]
        a, b = entry["before"], entry["after"]
        prior, current = index[w, HOLD], index[w, k]
        require(
            0 <= a < 8 <= b <= current["worst"][2] and a <= prior["wide_max"],
            "Inconsistent new site",
        )
        if prior["peak"] == j:
            require(prior["wide_max"] == a, "Untreated peak does not match")
        if current["worst"][0] == j:
            require([j, a, b] == current["worst"], "Worst pair does not match")
        if fields:
            for command, value in [(HOLD, a), (k, b)]:
                path = fields / f"{grid}-{w}-{command}.json"
                require(path.is_file() and not path.is_symlink(), "Missing source field")
                require(
                    json.loads(path.read_text())["value"]["height"][j] == value,
                    "Incorrect paired measurement",
                )


def verify(fields=None):
    artifact = HERE / "guarded.json"
    data = read(artifact.name)
    plan = schedule()
    require(all(data[k] == v for k, v in plan.items()), "Design changed")
    if fields:
        require(json.loads((fields / "plan.json").read_text()) == plan, "Local plan changed")
    checks = {}
    vetoes = set()
    for key, n in (("coarse", 96), ("fine", 144)):
        rows = data[key]
        jobs = plan["jobs"] if key == "coarse" else refine(data["coarse"])
        checks[key] = audit_rows(rows, jobs)
        details(rows, n, fields)
        if fields:
            require(
                replay(fields, plan["source"], n, jobs) == rows,
                "The summary differs from the numerical fields",
            )
        vetoes.update((r["word"], r["command"]) for r in rows if r["inner"] >= 8 or r["added"])
    return dict(sha256=digest(artifact), vetoes=[list(t) for t in sorted(vetoes)], **checks)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fields", type=Path)
    print(json.dumps(verify(p.parse_args().fields), sort_keys=True, separators=(",", ":")))
