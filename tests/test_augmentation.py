"""Cross-check one-measurement repairs against every subset of tiny tables."""

from __future__ import annotations

import copy
import itertools
import json
import random
import shutil
import subprocess
import sys
from decimal import localcontext
from pathlib import Path

import pytest

from leviathan import augment, placement, planner
from verification import augmentation

ROOT = Path(__file__).resolve().parents[1]
TIE = """world,read:Fixed,read:Fast:2,read:Late:1:3,read:Fuzzy:1,loss:A,loss:B
North,0,1,0,0..1,2,0
South,0,3.000001,4,1..2,0,2
"""
SPARES = ["Fast", "Late", "Fuzzy"]


def solve(text, candidates, **settings):
    answer = augment.analyze(planner.parse(text), candidates, **settings)
    check = augmentation.verify(text, answer)
    assert check["conclusion"] == answer["status"]
    return answer


def test_cost_contact_and_latency_have_distinct_effects():
    with localcontext() as ctx:
        ctx.prec = 4
        r = solve(TIE, SPARES, limit=1, error=0, extra_error=1, by=2)
        s = r["conservative"]
        assert s["recommended"] == "Fast"
        first, second, third = s["candidates"]
        assert first["twice_open_radius"] == "2.000001"
        assert first["worlds"] == ["North", "South"]
        assert second["status"] == "late" and third["status"] == "overlap"
        assert (
            solve(TIE, SPARES, limit=1, error=1, by=3)["conservative"]["recommended"] == "Late"
        )
        assert solve(TIE, SPARES, limit=1, error="1.000001", by=2)["status"] == "impossible"
        assert solve(TIE, SPARES, limit=1, error=2, by=3)["status"] == "impossible"
        assert (
            solve(TIE, SPARES, limit=1, missing=1)["conservative"]["candidates"][0]["status"]
            == "outage"
        )
        assert solve(TIE, ["Late"], limit=1, missing=1)["conservative"]["recommended"] == "Late"
        assert solve(TIE, ["Late"], limit=1, by=0)["conservative"]["sufficient_now"]


def test_loss_bounds_and_triple_conflicts():
    tri = """world,read:Existing,read:Proposed,loss:A,loss:B,loss:C
X,1,0,0,0,8
Y,1,1,0,8,0
Z,1,2,8,0,0
"""
    result = solve(tri, ["Proposed"], limit=8, extra_error=1)
    assert result["status"] == "impossible"
    assert result["optimistic"]["residual_by_size"] == [0, 0, 1]
    uncertain = tri.replace("Z,1,2,8", "Z,1,2,7..8")
    result = solve(uncertain, ["Proposed"], limit=8, extra_error=1)
    assert result["status"] == "unresolved" and result["optimistic"]["sufficient_now"]
    assert solve(tri, ["Proposed"], limit=8, extra_error=".999999")["status"] == "guaranteed"
    singleton = "world,read:R,loss:Only\nx,0,3\n"
    assert solve(singleton, ["R"], limit=3)["status"] == "impossible"


def test_reject_bad_designs_and_changed_evidence():
    for names in ([], ["Fast", "Fast"], ["fast"], ["Imaginary"]):
        with pytest.raises(ValueError):
            augment.analyze(planner.parse(TIE), names, 1)
    for opts in (dict(error=-1), dict(extra_error="-0.001"), dict(missing=13), dict(by=-1)):
        with pytest.raises(ValueError):
            augment.analyze(planner.parse(TIE), SPARES, 1, **opts)
    valid = solve(TIE, SPARES, limit=1, extra_error=1)
    for key, v in (
        ("twice_open_radius", "2.1"),
        ("cost", 0),
        ("worlds", []),
        ("status", "late"),
    ):
        altered = copy.deepcopy(valid)
        altered["conservative"]["candidates"][0][key] = v
        with pytest.raises(ValueError):
            augmentation.verify(TIE, altered)
    with pytest.raises(ValueError):
        augmentation.verify(TIE.replace("3.000001", "3"), valid)


def universe():
    rng = random.Random(522812)
    for _ in range(128):
        n = rng.randint(1, 6)
        header = "world,read:X,read:Y,read:Spare:1:1,read:Other:3,loss:A,loss:B,loss:C"
        data = [header]
        for i in range(n):
            cells = []
            for _j in range(7):
                v = rng.randrange(5)
                cells.append(str(v) if rng.randrange(2) else f"{v}..{v + rng.randrange(3)}")
            data.append(f"case{i}," + ",".join(cells))
        yield (
            "\n".join(data) + "\n",
            dict(
                limit=3,
                error=rng.randrange(2),
                extra_error=rng.randrange(2),
                by=rng.randrange(2),
                missing=rng.randrange(3),
            ),
        )


def brute(t, settings, side, extra=None):
    sensors = [0, 1]
    if extra is not None:
        if t.sensors[extra].ready > settings["by"]:
            return False
        sensors.append(extra)
    # No grouping by action pattern or pruning of conflict supersets.
    for size in range(1, len(t.rows) + 1):
        for rows in itertools.combinations(t.rows, size):
            possible = any(all(r.losses[j][side] < 3_000_000 for r in rows) for j in range(3))
            if possible:
                continue
            unavailable = 0
            for j in sensors:
                radius = settings["extra_error" if j == extra else "error"] * planner.UNIT
                left = max(r.readings[j][0] - radius for r in rows)
                right = min(r.readings[j][1] + radius for r in rows)
                unavailable += left > right
            if unavailable <= settings["missing"]:
                return False
    return True


def test_exhaustive_small_repairs():
    for text, settings in universe():
        t = planner.parse(text)
        result = solve(text, ["Other", "Spare"], **settings)
        for side, label in [(1, "conservative"), (0, "optimistic")]:
            part = result[label]
            if part is None:
                continue
            assert part["sufficient_now"] == brute(t, settings, side)
            if not part["sufficient_now"]:
                for j, entry in enumerate(part["candidates"], 2):
                    assert (entry["status"] == "works") == brute(t, settings, side, j)


@pytest.mark.skipif(not shutil.which("node"), reason="Browser arithmetic requires Node")
def test_portable_repairs():
    cases = [*universe(), (TIE, dict(limit="1", error="1", extra_error="0", missing=1, by=3))]
    jobs = [
        (text, settings, SPARES if text == TIE else ["Spare", "Other"])
        for text, settings in cases
    ]
    js = """const p=require('./leviathan/web/planner.js'),a=require('./leviathan/web/augmentation.js')
    const tests=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
    console.log(JSON.stringify(tests.map(([src,settings,names])=>a.analyze(p.parse(src),names,settings))))"""
    results = json.loads(
        subprocess.run(
            ["node", "-e", js],
            cwd=ROOT,
            text=True,
            input=json.dumps(jobs),
            capture_output=True,
            check=True,
        ).stdout
    )
    for answer, (text, settings, names) in zip(results, jobs, strict=True):
        assert answer == augment.analyze(planner.parse(text), names, **settings)


def test_gauge_cli_and_no_overwrite(tmp_path):
    source = tmp_path / "locations.csv"
    out = tmp_path / "comparison.json"
    call = [sys.executable, "-B", "-m", "leviathan"]
    subprocess.run([*call, "example", source, "--scenario", "add-sixth"], cwd=ROOT, check=True)
    assert source.read_text() == placement.example("add-sixth")
    subprocess.run(
        [
            *call,
            "augment",
            source,
            "--candidate",
            "G6",
            "--limit",
            "8",
            "--by",
            "0",
            "--error",
            ".55",
            "--extra-error",
            "1.46",
            "--out",
            out,
        ],
        cwd=ROOT,
        check=True,
    )
    original = out.read_bytes()
    r = json.loads(original)
    assert r["status"] == "guaranteed"
    c = r["conservative"]
    assert c["residual_by_size"] == [0, 0, 7, 0, 0]
    assert c["recommended"] == "G6" and c["candidates"][0]["twice_open_radius"] == "2.921531"
    assert augmentation.verify(source.read_text(), r)["recommended"] == "G6"
    small = tmp_path / "small.csv"
    small.write_text(TIE)
    fail = subprocess.run(
        [*call, "augment", small, "--candidate", "Fast", "--limit", "1", "--out", out],
        cwd=ROOT,
        capture_output=True,
    )
    assert fail.returncode and out.read_bytes() == original
