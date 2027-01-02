"""Exact single-cell deletions and witness replays for unfamiliar decision tables."""

from __future__ import annotations

import copy
import itertools
import json
import random
import subprocess
import sys
from decimal import localcontext
from pathlib import Path

import pytest

from leviathan import indispensable, placement, planner, remedy
from verification import indispensable as checker

ROOT = Path(__file__).resolve().parents[1]
TRIPLE = """world,read:Center,read:Late:1:5,loss:Left,loss:Right,loss:Hold
A,-1,0,0,0,2
B,0..1,0,0,1..2,0
C,0,0,0,0,0
D,2,4,2,0,0
"""


def solve(text, limit=2, error="0", by=0):
    table = planner.parse(text)
    result = indispensable.analyze(table, limit, error, by)
    verified = checker.verify(text, result)
    assert verified["conclusion"] == result["status"]
    if result["status"] == "insufficient":
        assert result["counts"] is None and result["cells"] == []
        assert not planner.decide(table, result["witness"]["report"], limit, error, by)[
            "actions"
        ]
    else:
        assert result["witness"] is None
        assert sum(result["counts"].values()) == len(result["cells"])
        for cell in result["cells"]:
            decision = planner.decide(table, cell["report"], limit, error, by)
            assert cell["world"] in decision["compatible"]
            assert set(cell["core"]) <= set(decision["compatible"])
            assert decision["actions"] == [cell["action"]]
    return result


def test_witness_can_need_a_different_set_of_worlds_from_the_test():
    with localcontext() as ctx:
        ctx.prec = 3
        result = solve(TRIPLE, error=".5")
    assert result["counts"] == {"Left": 3, "Right": 0, "Hold": 2}
    assert {
        "world": "C",
        "action": "Left",
        "report": {"Center": "-0.5"},
        "core": ["A", "B"],
    } in result["cells"]
    assert solve(TRIPLE, error=".499999")["cells"] == []
    assert solve(TRIPLE, error="1.5")["witness"] == {
        "core": ["A", "B", "D"],
        "report": {"Center": "0.5"},
    }
    assert solve(TRIPLE, error="1.5", by=5)["counts"] == {"Left": 3, "Right": 0, "Hold": 0}


def test_degenerate_cases_and_cap(monkeypatch):
    assert solve("world,loss:Only\na,0\nb,1")["cells"] == [
        {"world": world, "action": "Only", "report": {}, "core": []} for world in ("a", "b")
    ]
    assert solve("world,loss:A\nx,0..2")["witness"]["core"] == ["x"]
    assert solve("world,loss:A,loss:B\nx,0,0")["cells"] == []
    assert solve("world,read:M,loss:A\nx,1000000,0", error=1000000)["cells"][0]["report"] == {
        "M": "1000000"
    }
    for options in ({"by": -1}, {"error": "-0.000001"}, {"error": "0.1234567"}):
        with pytest.raises(ValueError):
            solve(TRIPLE, **options)
    monkeypatch.setattr(indispensable, "MAX_NODES", 1)
    with pytest.raises(ValueError, match="No conclusion"):
        solve(TRIPLE, error=1)


def test_every_single_permission_deletion_by_exhaustive_subsets():
    randomizer = random.Random(120902)
    for trial in range(192):
        size = randomizer.randint(1, 7)
        n = randomizer.randint(1, 5)
        actions = [f"a{j}" for j in range(n)]
        header = "world,read:X,read:Y:2:1," + ",".join("loss:" + name for name in actions)
        lines = [header]
        for i in range(size):
            values = []
            for _j in range(n + 2):
                lo = randomizer.randint(-2, 4)
                values.append(f"{lo}..{lo + randomizer.randrange(3)}")
            lines.append(f"w{i}," + ",".join(values))
        text = "\n".join(lines)
        by = trial % 2
        error = randomizer.choice(["0", "0.5", "1"])
        result = solve(text, limit=3, error=error, by=by)
        t = planner.parse(text)
        eligible = []
        for size_ in range(1, size + 1):
            for members in itertools.combinations(t.rows, size_):
                if all(
                    max(w.readings[j][0] for w in members)
                    - min(w.readings[j][1] for w in members)
                    <= 2 * planner.number(error)
                    for j in range(1 + by)
                ):
                    eligible.append(members)

        def holds(removed, actions=actions, eligible=eligible):
            return all(
                any(
                    all(
                        w.losses[j][1] < 3 * planner.UNIT and (w.name, a) != removed
                        for w in group
                    )
                    for j, a in enumerate(actions)
                )
                for group in eligible
            )

        if holds(None):
            assert result["status"] == "sufficient"
            expected = [(w.name, a) for a in actions for w in t.rows if not holds((w.name, a))]
            assert [(s["world"], s["action"]) for s in result["cells"]] == expected
        else:
            assert result["status"] == "insufficient"


def test_tampering_and_exclusive_output(tmp_path):
    src = tmp_path / "example.csv"
    dst = tmp_path / "answer.json"
    src.write_text(TRIPLE)
    command = [
        sys.executable,
        "-B",
        "-m",
        "leviathan.indispensable",
        str(src),
        "--limit",
        "2",
        "--error",
        ".5",
        "--by",
        "0",
        "--out",
        str(dst),
    ]
    subprocess.run(command, cwd=ROOT, check=True, capture_output=True)
    valid = json.loads(dst.read_text())
    assert valid == solve(TRIPLE, error=".5")
    assert subprocess.run(command, cwd=ROOT, capture_output=True).returncode != 0
    assert json.loads(dst.read_text()) == valid
    for what in ("omit", "report", "core", "name"):
        changed = copy.deepcopy(valid)
        if what == "omit":
            changed["cells"].pop()
            changed["counts"]["Hold"] -= 1
        elif what == "report":
            changed["cells"][0]["report"]["Center"] = "-0.500001"
        elif what == "core":
            changed["cells"][0]["core"].append("C")
        else:
            changed["cells"][-1]["world"] = "X"
        with pytest.raises(ValueError):
            checker.verify(TRIPLE, changed)


def test_launch_tables_and_migrating_obligations():
    def census(text, counts):
        table = planner.parse(text)
        r = indispensable.analyze(table, 8, ".55", 0)
        assert list(r["counts"].values()) == counts
        assert checker.verify(text, r)["cells"] == sum(counts)
        return {(c["world"], c["action"]) for c in r["cells"]}

    prior = census(placement.example("revised-five"), [5, 49, 25, 11, 522])
    revised = census(remedy.example("moved-five"), [4, 47, 24, 10, 505])
    assert (len(prior - revised), len(revised - prior)) == (50, 28)
    assert {int(w) for w, a in prior if a == "A1"} == {18, 26, 114, 312, 360}
    assert {int(w) for w, a in revised if a == "A1"} == {72, 348, 372, 664}
    assert ("112", "A2") not in revised
    assert solve(remedy.example("fault-five"), 8, ".55")["witness"]["core"] == ["114", "312"]
