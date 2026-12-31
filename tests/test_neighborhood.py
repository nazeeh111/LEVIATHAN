"""Check the fixed-action tool on boundary cases and exhaustively small sensors."""

from __future__ import annotations

import copy
import itertools
import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from leviathan.neighborhood import cover
from leviathan.planner import parse, plan
from verification.neighborhood import verify

ROOT = Path(__file__).resolve().parents[1]
CHAIN = """world,read:x,loss:A,loss:B
Outer,0,0,2
Middle,2,0,0
End,4,2,0
"""


def test_contact_is_inclusive_but_not_transitive():
    data = parse(CHAIN)
    result = cover(data, ["Outer"], 1, 1)
    assert result["worlds"] == ["Outer", "Middle"] and result["actions"] == ["A"]
    assert verify(CHAIN, result)["status"] == "verified"
    assert cover(data, ["Outer"], 1, "0.999999")["worlds"] == ["Outer"]
    assert cover(data, ["Middle"], 1, 1)["status"] == "no_fixed_action"
    assert plan(data, 1, 1)["status"] == "guaranteed"
    union = cover(data, ["End", "Outer", "Outer"], 1, 1)
    assert union["options"]["cases"] == ["End", "Outer"] and not union["actions"]
    for field, key, value in [("options", "missing", 1), ("neighborhoods", "Outer", ["Outer"])]:
        false = copy.deepcopy(result)
        false[field][key] = value
        with pytest.raises(ValueError):
            verify(CHAIN, false)
    bad = copy.deepcopy(result)
    bad["scores"][0]["upper"] = "1"
    with pytest.raises(ValueError):
        verify(CHAIN, bad)


def test_interval_width_veto_and_outages():
    csv = (
        "world,read:Now,read:Future:1:2,loss:Hold,loss:Stop\nFirst,-1..1,0,0,1\nNext,2,2,0..1,1"
    )
    t = parse(csv)
    assert cover(t, ["First"], 1, 0, 2, 1)["actions"] == ["Hold"]
    assert cover(t, ["First"], 1, 0, 1, 1)["status"] == "unresolved"
    assert cover(t, ["First"], 1, "0.5", 2, 1)["status"] == "unresolved"
    assert cover(t, ["First"], 1, "0.5", 2, 0)["worlds"] == ["First"]
    for names in [[], ["absent"]]:
        with pytest.raises(ValueError):
            cover(t, names, 1)
    for error, missing in [(-1, 0), (0, -1), (0, 13)]:
        with pytest.raises(ValueError):
            cover(t, ["First"], 1, error, 2, missing)


def test_exhaustive_integer_reports_and_browser_agree():
    # Integer endpoints after expansion ensure that each nonempty intersection
    # contains an integer. Enumerate all attainable reports in this small family.
    rng = random.Random(71911)
    trials = []
    expected = []
    for _ in range(75):
        low = [[rng.randint(-2, 2) for _ in range(3)] for _ in range(5)]
        spans = [[rng.randrange(3) for _ in range(3)] for _ in range(5)]
        bounds = [[rng.randrange(3) for _ in range(3)] for _ in range(5)]
        text = ["world,read:X:1:0,read:Y:1:1,read:Z:1:2,loss:A,loss:B,loss:C"]
        for i in range(5):
            entries = [f"{a}..{a + b}" for a, b in zip(low[i], spans[i], strict=True)]
            text.append(",".join([str(i), *entries, *map(str, bounds[i])]))
        csv = "\n".join(text)
        by, error, missing = rng.randrange(3), rng.randrange(2), rng.randrange(3)

        def reports(i, by=by, missing=missing, error=error, low=low, spans=spans):
            opts = [
                [None, *range(low[i][j] - error, low[i][j] + spans[i][j] + error + 1)]
                for j in range(by + 1)
            ]
            return {x for x in itertools.product(*opts) if x.count(None) <= missing}

        sets = [reports(i) for i in range(5)]
        members = {i for i, s in enumerate(sets) if s & (sets[1] | sets[4])}
        actions = {
            action for j, action in enumerate("ABC") if all(bounds[i][j] < 2 for i in members)
        }
        r = cover(parse(csv), ["1", "4"], 2, error, by, missing)
        assert set(map(int, r["worlds"])) == members
        assert set(r["actions"]) == actions
        assert verify(csv, r)["worlds"] == len(members)
        trials.append([csv, ["1", "4"], 2, error, by, missing])
        expected.append(r)
    if shutil.which("node"):
        source = """const p=require('./leviathan/web/planner.js'), fs=require('fs')
        const tests=JSON.parse(fs.readFileSync(0,'utf8'))
        console.log(JSON.stringify(tests.map(([csv,...opts])=>p.cover(p.parse(csv),...opts))))"""
        got = json.loads(
            subprocess.run(
                ["node", "-e", source],
                input=json.dumps(trials),
                text=True,
                capture_output=True,
                check=True,
                cwd=ROOT,
            ).stdout
        )
        assert got == expected
